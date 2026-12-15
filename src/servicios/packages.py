from datetime import date
from decimal import Decimal

from complementos.validation import MAX_AMOUNT, MAX_PACKAGE_LENGTH, MAX_SLOTS, MAX_STOPS, validate_integer, validate_text
from dominio.destination import Destination
from dominio.package import Package
from dominio.package_departure import PackageDeparture
from dominio.package_destination import PackageDestination
from dominio.rules import positive_integer, validate_amount, validate_date_range
from persistencia.connection import session
from persistencia.departure_dao import DepartureDAO
from persistencia.destination_dao import DestinationDAO
from persistencia.package_dao import PackageDAO
from persistencia.package_destination_dao import PackageDestinationDAO
from persistencia.reservation_dao import ReservationDAO
from persistencia.transport_dao import TransportDAO
from persistencia.trip_status_dao import TripStatusDAO
from servicios.authentication import require_admin
from servicios.reservations import cancel_confirmed_booking


class PackageService:
    def list_packages(self, active_only=False):
        with session() as db:
            records = PackageDAO.list_summary(db, active_only)
            result = []
            for item in records:
                package = PackageDAO.as_model(item)
                result.append({**item, 'name': package.name, 'base_price': str(package.base_price), 'is_active': int(package.is_active)})
            return result

    def get_itinerary(self, package_id):
        with session() as db:
            rows = PackageDestinationDAO.get_itinerary(db, positive_integer(package_id, 'Paquete'))
            result = []
            for row in rows:
                stop = PackageDestinationDAO.as_model(row)
                public_record = {key: value for key, value in row.items() if key != 'package_id'}
                result.append({**public_record, 'visit_order': stop.visit_order})
            return result

    def list_departures(self, available_only=False):
        with session() as db:
            rows = DepartureDAO.list_with_packages(db, available_only)
            result = []
            for row in rows:
                departure = DepartureDAO.as_model(row)
                public_record = {key: value for key, value in row.items() if key != 'trip_status_id'}
                result.append({**public_record, 'available_slots': departure.available_slots})
            return result

    def _validate_stops(self, db, stops):
        if not isinstance(stops, (list, tuple)) or not 2 <= len(stops) <= MAX_STOPS:
            raise ValueError(f'El paquete necesita entre 2 y {MAX_STOPS} destinos.')
        seen = set()
        total = Decimal('0')
        for pair in stops:
            if not isinstance(pair, (list, tuple)) or len(pair) != 2:
                raise ValueError('Cada destino necesita un ID y un transporte.')
            did = positive_integer(pair[0], 'ID destino')
            tid = positive_integer(pair[1], 'ID transporte')
            if did in seen:
                raise ValueError('No se puede repetir el mismo destino en un paquete.')
            seen.add(did)
            destination = DestinationDAO.get_model(did, db)
            if not isinstance(destination, Destination) or not destination.is_active:
                raise ValueError(f'El destino {did} no existe o está inactivo.')
            if TransportDAO.get_model(tid, db) is None:
                raise ValueError(f'El transporte {tid} no existe.')
            total += destination.base_cost
        return total

    def validate_stops(self, stops):
        with session() as db:
            return self._validate_stops(db, stops)

    def create_package(self, admin, name, base_price, stops, start_date, end_date, slots, price=None):
        require_admin(admin)
        name = validate_text(name, 'Nombre del paquete', MAX_PACKAGE_LENGTH, kind='name')
        base = validate_amount(base_price, 'Precio base')
        first, last = validate_date_range(start_date, end_date)
        slots = validate_integer(slots, 'Cupos', 1, MAX_SLOTS)
        package = Package(0, name, base, True)
        with session(write=True) as db:
            cost = self._validate_stops(db, stops)
            destinations = [positive_integer(pair[0], 'Destino') for pair in stops]
            if not package.validate_itinerary(destinations):
                raise ValueError('El recorrido requiere dos destinos diferentes como mínimo.')
            effective_price = validate_amount(price, 'Precio de salida') if price is not None else base + cost
            if effective_price > MAX_AMOUNT:
                raise ValueError('El precio de salida supera el máximo permitido.')
            package.package_id = PackageDAO.create_model(package, db)
            for order, (destination_id, transport_type_id) in enumerate(stops, start=1):
                stop = PackageDestination(package.package_id, int(destination_id), int(transport_type_id), order)
                PackageDestinationDAO.create_model(stop, db)
            state = db.one("SELECT * FROM trip_status WHERE name='Planned'")
            if state is None:
                raise RuntimeError('No está configurado el estado inicial del viaje.')
            trip_status = TripStatusDAO.as_model(state)
            departure = PackageDeparture(0, package.package_id, trip_status.trip_status_id, first, last, slots, effective_price)
            return package.package_id, DepartureDAO.create_model(departure, db)

    def create_departure(self, admin, package_id, start_date, end_date, slots, price=None):
        require_admin(admin)
        package_id = positive_integer(package_id, 'Paquete')
        first, last = validate_date_range(start_date, end_date)
        slots = validate_integer(slots, 'Cupos', 1, MAX_SLOTS)
        with session(write=True) as db:
            package = PackageDAO.as_model(db.one('SELECT * FROM packages WHERE package_id=?' + db.lock_rows, (package_id,)))
            if package is None or not package.is_active:
                raise ValueError('Paquete inexistente o inactivo.')
            if db.one('''SELECT departure_id FROM package_departures
                WHERE package_id=? AND start_date=? AND end_date=? LIMIT 1''' + db.lock_rows,
                (package_id, first.isoformat(), last.isoformat())):
                raise ValueError('Ya existe una salida de este paquete con esas fechas.')
            stops = PackageDestinationDAO.get_itinerary(db, package_id)
            cost = self._validate_stops(db, [(stop['destination_id'], stop['transport_type_id']) for stop in stops])
            if not package.validate_itinerary([stop['destination_id'] for stop in stops]):
                raise ValueError('El recorrido requiere dos destinos diferentes como mínimo.')
            effective = validate_amount(price, 'Precio') if price is not None else package.base_price + cost
            if effective > MAX_AMOUNT:
                raise ValueError('El precio de salida supera el máximo permitido.')
            state = db.one("SELECT * FROM trip_status WHERE name='Planned'")
            if state is None:
                raise RuntimeError('No está configurado el estado inicial del viaje.')
            trip_status = TripStatusDAO.as_model(state)
            departure = PackageDeparture(0, package_id, trip_status.trip_status_id, first, last, slots, effective)
            return DepartureDAO.create_model(departure, db)

    def deactivate_package(self, admin, package_id):
        require_admin(admin)
        with session(write=True) as db:
            package = PackageDAO.get_model(positive_integer(package_id, 'Paquete'), db)
            if package is None:
                raise ValueError('No se encontró el paquete.')
            package.is_active = False
            if not PackageDAO.update_model(package, db):
                raise ValueError('No se encontró el paquete.')

    def update_departure_status(self, admin, departure_id, status_name):
        actor = require_admin(admin)
        if status_name not in ('Planned', 'In Progress', 'Completed', 'Cancelled'):
            raise ValueError('Estado no válido.')
        with session(write=True) as db:
            detail = DepartureDAO.get_booking_details(db, positive_integer(departure_id, 'Salida'))
            if detail is None:
                raise ValueError('Salida inexistente.')
            departure = DepartureDAO.as_model(detail)
            current = detail['trip_status']
            if current == status_name:
                return
            transitions = {'Planned': ('In Progress', 'Cancelled'), 'In Progress': ('Completed', 'Cancelled')}
            if status_name not in transitions.get(current, ()):
                raise ValueError('El cambio de estado no está permitido para esta salida.')
            if status_name == 'In Progress' and departure.start_date > date.today():
                raise ValueError('No se puede iniciar la salida antes de su fecha.')
            if status_name == 'Completed' and db.one('''SELECT p.progress_id
                FROM reservations r
                JOIN reservation_passengers rp ON rp.reservation_id=r.reservation_id
                JOIN passenger_progress p ON p.reservation_passenger_id=rp.reservation_passenger_id
                JOIN trip_status st ON st.trip_status_id=p.trip_status_id
                WHERE r.departure_id=? AND r.status='confirmed' AND st.name IN ('Planned','In Progress')
                LIMIT 1''' + db.lock_rows, (departure.departure_id,)):
                raise ValueError('Hay etapas pendientes en las reservas de esta salida.')
            if status_name == 'Cancelled':
                reservations = db.all('''SELECT * FROM reservations
                    WHERE departure_id=? AND status='confirmed' ''' + db.lock_rows, (departure.departure_id,))
                for record in reservations:
                    cancel_confirmed_booking(db, ReservationDAO.as_model(record), actor['user_id'])
            row = db.one('SELECT * FROM trip_status WHERE name=?', (status_name,))
            if row is None:
                raise ValueError('Estado inexistente.')
            status = TripStatusDAO.as_model(row)
            departure.trip_status_id = status.trip_status_id
            updated, _ = db.execute('UPDATE package_departures SET trip_status_id=? WHERE departure_id=?',
                                    (departure.trip_status_id, departure.departure_id))
            if updated != 1:
                raise ValueError('Salida inexistente.')
