from datetime import date, timedelta
from decimal import Decimal

from persistencia.connection import session
from persistencia.progress_history_dao import ProgressHistoryDAO
from servicios.authentication import hash_password


COUNTRIES = ('Chile', 'Perú', 'Argentina', 'Brasil', 'España', 'México', 'Colombia', 'Uruguay', 'Bolivia', 'Ecuador')
DESTINATIONS = (
    ('Santiago', 'Chile', '120000'),
    ('Cusco', 'Perú', '180000'),
    ('Buenos Aires', 'Argentina', '150000'),
    ('Río de Janeiro', 'Brasil', '210000'),
    ('Barcelona', 'España', '340000'),
    ('Ciudad de México', 'México', '240000'),
    ('Cartagena', 'Colombia', '190000'),
    ('Montevideo', 'Uruguay', '140000'),
    ('La Paz', 'Bolivia', '130000'),
    ('Quito', 'Ecuador', '170000'),
)
TRANSPORTS = (
    ('Plane', 'Avión'),
    ('Bus', 'Autobús'),
    ('Train', 'Tren'),
    ('Car', 'Automóvil'),
    ('Boat', 'Barco'),
    ('Private Transfer', 'Traslado privado'),
    ('Ferry', 'Transporte marítimo'),
    ('Minibus', 'Minibús'),
    ('Metro', 'Metro'),
    ('Bicycle', 'Bicicleta'),
)
STATUSES = (
    ('Planned', 'Viaje o etapa por iniciar'),
    ('In Progress', 'Viaje o etapa en desarrollo'),
    ('Completed', 'Viaje o etapa terminada'),
    ('Cancelled', 'Viaje o etapa cancelada'),
)
DEMO_PASSWORD = 'DemoCliente2026!'

CUSTOMERS = (
    ('Camila', 'Rojas', 'camila.rojas@viajes.cl'),
    ('Matías', 'Fuentes', 'matias.fuentes@viajes.cl'),
    ('Valeria', 'Torres', 'valeria.torres@viajes.cl'),
    ('Diego', 'Herrera', 'diego.herrera@viajes.cl'),
    ('Antonia', 'Salazar', 'antonia.salazar@viajes.cl'),
    ('Gabriel', 'Navarro', 'gabriel.navarro@viajes.cl'),
    ('Isidora', 'Molina', 'isidora.molina@viajes.cl'),
    ('Joaquín', 'Paredes', 'joaquin.paredes@viajes.cl'),
    ('Fernanda', 'Cáceres', 'fernanda.caceres@viajes.cl'),
    ('Tomás', 'Araya', 'tomas.araya@viajes.cl'),
)

CUSTOMER_RUTS = (
    '23.764.101-9',
    '23.764.102-7',
    '23.764.103-5',
    '23.764.104-3',
    '23.764.105-1',
    '23.764.106-K',
    '23.764.107-8',
    '23.764.108-6',
    '23.764.109-4',
    '23.764.110-8',
)

PACKAGE_NAMES = (
    'Santiago y Cusco: Patrimonio Andino',
    'Cusco y Buenos Aires: Cultura Sudamericana',
    'Buenos Aires y Río de Janeiro',
    'Río de Janeiro y Barcelona: Grandes Ciudades',
    'Barcelona y Ciudad de México: Arte y Cultura',
    'Ciudad de México y Cartagena: Historia y Mar',
    'Cartagena y Montevideo: Costa y Tradición',
    'Montevideo y La Paz: Encuentro de Culturas',
    'La Paz y Quito: Capitales Andinas',
    'Quito y Santiago: Ciudades de los Andes',
)

DESTINATION_DESCRIPTIONS = (
    'Capital chilena, con barrios históricos, museos y vistas a la cordillera.',
    'Ciudad andina conocida por su patrimonio inca y su cercanía al Valle Sagrado.',
    'Capital argentina destacada por su arquitectura, gastronomía y vida cultural.',
    'Ciudad costera brasileña reconocida por sus playas y paisajes.',
    'Ciudad mediterránea con arquitectura modernista y barrios históricos.',
    'Capital mexicana con centros culturales, museos y gastronomía tradicional.',
    'Ciudad amurallada del Caribe colombiano con plazas y arquitectura colonial.',
    'Capital uruguaya con rambla costera, mercados y patrimonio histórico.',
    'Ciudad boliviana situada en el altiplano, con mercados y miradores.',
    'Capital ecuatoriana conocida por su centro histórico y paisajes andinos.',
)

REPORT_PASSENGERS = (
    ('Valentina', 'Sepúlveda', '24.112.201-8'),
    ('Joaquín', 'Morales', '24.112.202-6'),
    ('Isidora', 'Carrasco', '24.112.203-4'),
    ('Tomás', 'Molina', '24.112.204-2'),
)


REPORT_COMPANIONS = (
    ('Daniela', 'Sepúlveda', '23.764.233-3'),
    ('Felipe', 'Sepúlveda', '23.764.234-1'),
)
ACTIVE_COMPANIONS = (
    ('Amanda', 'Carrasco', '23.764.235-K'),
)

ADDITIONAL_COMPANIONS = {
    0: (
        ('Martina', 'Rojas', '23.764.221-K'),
        ('Benjamín', 'Rojas', '23.764.222-8'),
    ),
    1: (
        ('Catalina', 'Fuentes', '23.764.223-6'),
        ('Francisco', 'Fuentes', '23.764.224-4'),
    ),
    3: (
        ('Josefa', 'Herrera', '23.764.225-2'),
    ),
    5: (
        ('Vicente', 'Navarro', '23.764.226-0'),
        ('Florencia', 'Navarro', '23.764.227-9'),
    ),
    7: (
        ('Emilia', 'Paredes', '23.764.228-7'),
        ('Agustín', 'Paredes', '23.764.229-5'),
    ),
    9: (
        ('Sofía', 'Araya', '23.764.230-9'),
        ('Nicolás', 'Araya', '23.764.231-7'),
        ('Constanza', 'Araya', '23.764.232-5'),
    ),
}


def _seed_reservation_companions(db, reservation_id, customer_document, companions, inherit_history=False):
    reservation = db.one('''SELECT r.reservation_id,r.status,r.number_of_people,r.total_amount,
        r.departure_id,d.price,d.available_slots FROM reservations r
        JOIN package_departures d ON d.departure_id=r.departure_id
        WHERE r.reservation_id=?''', (reservation_id,))
    if reservation is None or reservation['status'] != 'confirmed':
        return False
    owner = db.one('''SELECT reservation_passenger_id FROM reservation_passengers
        WHERE reservation_id=? AND document_number=?''', (reservation_id, customer_document))
    if owner is None:
        return False
    itinerary = db.all('''SELECT itinerary_id FROM reservation_itinerary
        WHERE reservation_id=? ORDER BY visit_order''', (reservation_id,))
    if not itinerary:
        return False
    planned_id = db.value("SELECT trip_status_id FROM trip_status WHERE name='Planned'")
    added = False
    for first, last, document in companions:
        previous = db.one('''SELECT reservation_passenger_id FROM reservation_passengers
            WHERE reservation_id=? AND document_number=?''', (reservation_id, document))
        if previous is not None:
            continue
        affected, _ = db.execute('''UPDATE package_departures
            SET available_slots=available_slots-1
            WHERE departure_id=? AND available_slots>=1''', (reservation['departure_id'],))
        if affected != 1:
            raise RuntimeError('No hay cupos para completar la semilla de acompañantes.')
        _, passenger_id = db.execute('''INSERT INTO reservation_passengers
            (reservation_id,first_name,last_name,document_number,document_type) VALUES (?,?,?,?,'rut')''',
            (reservation_id, first, last, document))
        for stage in itinerary:
            reference = None
            if inherit_history:
                reference = db.one('''SELECT p.progress_id,p.trip_status_id,p.started_at,
                    p.completed_at,p.responsible_user_id
                    FROM passenger_progress p
                    JOIN reservation_passengers rp ON rp.reservation_passenger_id=p.reservation_passenger_id
                    WHERE rp.reservation_id=? AND rp.document_number=? AND p.itinerary_id=?''',
                    (reservation_id, customer_document, stage['itinerary_id']))
                if reference is None:
                    raise RuntimeError('Falta el seguimiento de referencia del ejemplo histórico.')
            if reference:
                _, progress_id = db.execute('''INSERT INTO passenger_progress
                    (reservation_passenger_id,itinerary_id,trip_status_id,started_at,completed_at,responsible_user_id)
                    VALUES (?,?,?,?,?,?)''',
                    (passenger_id, stage['itinerary_id'], reference['trip_status_id'],
                     reference['started_at'], reference['completed_at'], reference['responsible_user_id']))
                events = db.all('''SELECT previous_status_id,new_status_id,changed_at,
                    responsible_user_id,notes FROM passenger_progress_history
                    WHERE progress_id=? ORDER BY changed_at,history_id''', (reference['progress_id'],))
                if not events:
                    raise RuntimeError('Falta el historial de referencia del ejemplo histórico.')
                for event in events:
                    ProgressHistoryDAO.record(db, progress_id, event['previous_status_id'],
                                              event['new_status_id'], event['responsible_user_id'],
                                              event['notes'], event['changed_at'])
            else:
                _, progress_id = db.execute('''INSERT INTO passenger_progress
                    (reservation_passenger_id,itinerary_id,trip_status_id) VALUES (?,?,?)''',
                    (passenger_id, stage['itinerary_id'], planned_id))
                ProgressHistoryDAO.record(db, progress_id, None, planned_id,
                                          notes='Seguimiento registrado al confirmar la reserva')
        db.execute('''UPDATE reservations
            SET number_of_people=number_of_people+1,total_amount=total_amount+?
            WHERE reservation_id=?''', (str(reservation['price']), reservation_id))
        added = True
    return added


def _ensure_named_record(db, table, name, description=None):
    record = db.one(f'SELECT * FROM {table} WHERE name=?', (name,))
    if record:
        return
    if description is None:
        db.execute(f'INSERT INTO {table} (name) VALUES (?)', (name,))
    else:
        db.execute(f'INSERT INTO {table} (name,description) VALUES (?,?)', (name, description))


def seed_reference_data():
    with session(write=True) as db:
        for name in COUNTRIES:
            _ensure_named_record(db, 'countries', name)
        for name, description in TRANSPORTS:
            _ensure_named_record(db, 'transport_type', name, description)
        for name, description in STATUSES:
            _ensure_named_record(db, 'trip_status', name, description)


def _has_reporting_case(db, customer_id, document):
    return db.one('''SELECT rp.reservation_passenger_id
        FROM reservation_passengers rp
        JOIN reservations r ON r.reservation_id=rp.reservation_id
        WHERE r.user_id=? AND rp.document_number=?''', (customer_id, document)) is not None


def _add_reporting_departure(db, package_id, status_name, start, end, price):
    status_id = db.value('SELECT trip_status_id FROM trip_status WHERE name=?', (status_name,))
    _, departure_id = db.execute('''INSERT INTO package_departures
        (package_id,trip_status_id,start_date,end_date,available_slots,price)
        VALUES (?,?,?,?,?,?)''',
        (package_id, status_id, start.isoformat(), end.isoformat(), 30, str(price)))
    return departure_id


def _seed_reporting_case(db, customer_id, departure_id, passengers, stages, booked_on, reservation_status, admin_id):
    if _has_reporting_case(db, customer_id, passengers[0][2]):
        return
    departure = db.one('''SELECT d.price,d.package_id
        FROM package_departures d WHERE d.departure_id=?''', (departure_id,))
    if departure is None:
        raise RuntimeError('No se encontró la salida del ejemplo de consultas.')
    itinerary = db.all('''SELECT pd.visit_order, de.name AS destination_name,
        t.name AS transport_name, de.base_cost
        FROM package_destinations pd
        JOIN destinations de ON de.destination_id=pd.destination_id
        JOIN transport_type t ON t.transport_type_id=pd.transport_type_id
        WHERE pd.package_id=? ORDER BY pd.visit_order''', (departure['package_id'],))
    if len(itinerary) != len(stages):
        raise RuntimeError('El itinerario del ejemplo no coincide con sus etapas.')
    quantity = len(passengers)
    if reservation_status == 'confirmed':
        affected, _ = db.execute('''UPDATE package_departures
            SET available_slots=available_slots-? WHERE departure_id=? AND available_slots>=?''',
            (quantity, departure_id, quantity))
        if affected != 1:
            raise RuntimeError('No hay cupos para los pasajeros de ejemplo.')
    total = Decimal(str(departure['price'])) * quantity
    _, reservation_id = db.execute('''INSERT INTO reservations
        (user_id,departure_id,reservation_date,number_of_people,total_amount,status)
        VALUES (?,?,?,?,?,?)''',
        (customer_id, departure_id, booked_on.isoformat(), quantity, str(total), reservation_status))
    passenger_ids = []
    for first, last, document in passengers:
        _, passenger_id = db.execute('''INSERT INTO reservation_passengers
            (reservation_id,first_name,last_name,document_number,document_type) VALUES (?,?,?,?,'rut')''',
            (reservation_id, first, last, document))
        passenger_ids.append(passenger_id)
    for stop, progress in zip(itinerary, stages):
        _, itinerary_id = db.execute('''INSERT INTO reservation_itinerary
            (reservation_id,visit_order,destination_name,transport_name,agreed_cost)
            VALUES (?,?,?,?,?)''',
            (reservation_id, stop['visit_order'], stop['destination_name'], stop['transport_name'], str(stop['base_cost'])))
        state, started, completed = progress
        status_id = db.value('SELECT trip_status_id FROM trip_status WHERE name=?', (state,))
        for passenger_id in passenger_ids:
            _, progress_id = db.execute('''INSERT INTO passenger_progress
                (reservation_passenger_id,itinerary_id,trip_status_id,started_at,completed_at,responsible_user_id)
                VALUES (?,?,?,?,?,?)''',
                (passenger_id, itinerary_id, status_id,
                 started.isoformat() if started else None,
                 completed.isoformat() if completed else None,
                 admin_id if started or completed else None))
            planned_id = db.value("SELECT trip_status_id FROM trip_status WHERE name='Planned'")
            ProgressHistoryDAO.record(
                db, progress_id, None, planned_id,
                notes='Seguimiento registrado al confirmar la reserva',
                changed_at=booked_on.isoformat() + ' 12:00:00.000000'
            )
            if state in ('In Progress', 'Completed'):
                active_id = db.value("SELECT trip_status_id FROM trip_status WHERE name='In Progress'")
                ProgressHistoryDAO.record(
                    db, progress_id, planned_id, active_id, admin_id,
                    'Inicio de la etapa del recorrido',
                    started.isoformat() + ' 09:00:00.000000'
                )
            if state == 'Completed':
                ProgressHistoryDAO.record(
                    db, progress_id, active_id, status_id, admin_id,
                    'Etapa del recorrido completada',
                    completed.isoformat() + ' 18:00:00.000000'
                )


def _seed_reporting_examples(db, customer_ids):
    package_id = db.value('SELECT package_id FROM packages WHERE name=?', (PACKAGE_NAMES[0],))
    future = db.one('''SELECT departure_id,price FROM package_departures
        WHERE package_id=? ORDER BY departure_id LIMIT 1''', (package_id,))
    admin_id = db.value("SELECT user_id FROM users WHERE role='admin' ORDER BY user_id LIMIT 1")
    today = date.today()
    finished_start = today - timedelta(days=60)
    finished_end = finished_start + timedelta(days=5)
    completed_passengers = REPORT_PASSENGERS[:2]
    if not _has_reporting_case(db, customer_ids[1], completed_passengers[0][2]):
        departure_id = _add_reporting_departure(
            db, package_id, 'Completed', finished_start, finished_end, future['price'])
        _seed_reporting_case(
            db, customer_ids[1], departure_id, completed_passengers,
            [('Completed', finished_start, finished_start + timedelta(days=2)),
             ('Completed', finished_start + timedelta(days=2), finished_end)],
            finished_start - timedelta(days=14), 'confirmed', admin_id)
    active_start = today - timedelta(days=2)
    active_end = today + timedelta(days=3)
    active_passengers = [REPORT_PASSENGERS[2]]
    if not _has_reporting_case(db, customer_ids[2], active_passengers[0][2]):
        departure_id = _add_reporting_departure(
            db, package_id, 'In Progress', active_start, active_end, future['price'])
        _seed_reporting_case(
            db, customer_ids[2], departure_id, active_passengers,
            [('Completed', active_start, active_start + timedelta(days=1)),
             ('In Progress', active_start + timedelta(days=1), None)],
            active_start - timedelta(days=14), 'confirmed', admin_id)
    cancelled_passengers = [REPORT_PASSENGERS[3]]
    if not _has_reporting_case(db, customer_ids[3], cancelled_passengers[0][2]):
        _seed_reporting_case(
            db, customer_ids[3], future['departure_id'], cancelled_passengers,
            [('Planned', None, None), ('Planned', None, None)],
            today, 'cancelled', admin_id)
    _seed_additional_status_cases(db, customer_ids, admin_id, today)



ADDITIONAL_STATUS_CASES = (
    (3, 'Completed', -120, (
        ('Paula', 'Herrera', '23.765.301-7'),
        ('Sebastián', 'Herrera', '23.765.302-5'),
    )),
    (4, 'In Progress', -3, (
        ('Emilia', 'Salazar', '23.765.303-3'),
        ('Camilo', 'Salazar', '23.765.304-1'),
    )),
    (5, 'Completed', -85, (
        ('Rosario', 'Navarro', '23.765.305-K'),
        ('Esteban', 'Navarro', '23.765.306-8'),
    )),
    (6, 'In Progress', -2, (
        ('Francisca', 'Molina', '23.765.307-6'),
        ('Alonso', 'Molina', '23.765.308-4'),
    )),
    (7, 'Completed', -38, (
        ('María', 'Paredes', '23.765.309-2'),
        ('Felipe', 'Paredes', '23.765.310-6'),
    )),
    (8, 'In Progress', -4, (
        ('Lorena', 'Cáceres', '23.765.311-4'),
        ('Ignacio', 'Cáceres', '23.765.312-2'),
    )),
)


def _seed_additional_status_cases(db, customer_ids, admin_id, today):
    for index, state, offset, passengers in ADDITIONAL_STATUS_CASES:
        customer_id = customer_ids[index]
        if _has_reporting_case(db, customer_id, passengers[0][2]):
            continue
        package_id = db.value('SELECT package_id FROM packages WHERE name=?', (PACKAGE_NAMES[index],))
        departure = db.one('''SELECT price FROM package_departures
            WHERE package_id=? ORDER BY departure_id LIMIT 1''', (package_id,))
        if departure is None:
            raise RuntimeError('Falta la salida asociada a un ejemplo de seguimiento.')
        start = today + timedelta(days=offset)
        end = start + timedelta(days=5)
        if state == 'Completed':
            stages = [
                ('Completed', start, start + timedelta(days=2)),
                ('Completed', start + timedelta(days=2), end),
            ]
        else:
            stages = [
                ('Completed', start, start + timedelta(days=1)),
                ('In Progress', start + timedelta(days=1), None),
            ]
        departure_id = _add_reporting_departure(db, package_id, state, start, end, departure['price'])
        _seed_reporting_case(
            db, customer_id, departure_id, passengers, stages,
            start - timedelta(days=14), 'confirmed', admin_id
        )

def seed_demo_data():
    first_day = max(date.today() + timedelta(days=40), date(2027, 1, 15))
    with session(write=True) as db:
        admin = db.one("SELECT email FROM users WHERE role='admin' ORDER BY user_id LIMIT 1" + db.lock_rows)
        if admin is None:
            raise RuntimeError('Primero debe crearse el administrador inicial.')
        # Los ejemplos solo se insertan al inicializar la base; luego son registros editables.
        if (db.one('SELECT 1 FROM destinations LIMIT 1' + db.lock_rows)
                or db.one('SELECT 1 FROM packages LIMIT 1' + db.lock_rows)
                or db.one("SELECT 1 FROM users WHERE role='customer' LIMIT 1" + db.lock_rows)):
            return
        for index, (name, country, cost) in enumerate(DESTINATIONS):
            country_id = db.value('SELECT country_id FROM countries WHERE name=?', (country,))
            db.execute('''INSERT INTO destinations
                (name,country_id,description,base_cost,is_active) VALUES (?,?,?,?,1)''',
                (name, country_id, DESTINATION_DESCRIPTIONS[index], cost))
        customer_ids = []
        for index, (first, last, email) in enumerate(CUSTOMERS, start=1):
            if admin['email'].casefold() == email.casefold():
                email = f'demo-cliente{index:02d}@example.com'
            _, customer_id = db.execute('''INSERT INTO users
                (first_name,last_name,email,password_hash,role) VALUES (?,?,?,?,?)''',
                (first, last, email, hash_password(DEMO_PASSWORD), 'customer'))
            customer_ids.append(customer_id)
        status_id = db.value("SELECT trip_status_id FROM trip_status WHERE name='Planned'")
        destinations = [db.one('''SELECT destination_id,base_cost FROM destinations
            WHERE name=? AND country_id=(SELECT country_id FROM countries WHERE name=?)''',
            (name, country)) for name, country, _ in DESTINATIONS]
        transports = [db.value('SELECT transport_type_id FROM transport_type WHERE name=?', (name,))
                      for name, _ in TRANSPORTS]
        for index, (first, last, _) in enumerate(CUSTOMERS):
            package_name = PACKAGE_NAMES[index]
            _, package_id = db.execute('''INSERT INTO packages (name,base_price,is_active)
                VALUES (?,?,1)''', (package_name, '15000'))
            positions = (index, (index + 1) % 10)
            for order, position in enumerate(positions, start=1):
                db.execute('''INSERT INTO package_destinations
                    (package_id,destination_id,transport_type_id,visit_order)
                    VALUES (?,?,?,?)''',
                    (package_id, destinations[position]['destination_id'], transports[position], order))
            start_day = first_day + timedelta(days=index * 10)
            end_day = start_day + timedelta(days=5)
            total_cost = Decimal('15000') + sum(Decimal(str(destinations[position]['base_cost']))
                                                for position in positions)
            _, departure_id = db.execute('''INSERT INTO package_departures
                (package_id,trip_status_id,start_date,end_date,available_slots,price)
                VALUES (?,?,?,?,?,?)''',
                (package_id, status_id, start_day.isoformat(), end_day.isoformat(), 29, str(total_cost)))
            _, reservation_id = db.execute('''INSERT INTO reservations
                (user_id,departure_id,reservation_date,number_of_people,total_amount,status)
                VALUES (?,?,?,?,?,?)''',
                (customer_ids[index], departure_id, date.today().isoformat(), 1, str(total_cost), 'confirmed'))
            _, passenger_id = db.execute('''INSERT INTO reservation_passengers
                (reservation_id,first_name,last_name,document_number,document_type) VALUES (?,?,?,?,'rut')''',
                (reservation_id, first, last, CUSTOMER_RUTS[index]))
            for order, position in enumerate(positions, start=1):
                _, itinerary_id = db.execute('''INSERT INTO reservation_itinerary
                    (reservation_id,visit_order,destination_name,transport_name,agreed_cost)
                    VALUES (?,?,?,?,?)''',
                    (reservation_id, order, DESTINATIONS[position][0], TRANSPORTS[position][0],
                     DESTINATIONS[position][2]))
                _, progress_id = db.execute('''INSERT INTO passenger_progress
                    (reservation_passenger_id,itinerary_id,trip_status_id) VALUES (?,?,?)''',
                    (passenger_id, itinerary_id, status_id))
                ProgressHistoryDAO.record(db, progress_id, None, status_id,
                                          notes='Seguimiento registrado al confirmar la reserva')
        for index, companions in ADDITIONAL_COMPANIONS.items():
            package_id = db.value('SELECT package_id FROM packages WHERE name=?', (PACKAGE_NAMES[index],))
            customer_id = customer_ids[index]
            matching = db.one('''SELECT r.reservation_id FROM reservations r
                JOIN package_departures d ON d.departure_id=r.departure_id
                WHERE r.user_id=? AND d.package_id=? AND r.status='confirmed'
                ORDER BY r.reservation_id LIMIT 1''', (customer_id, package_id))
            if matching:
                _seed_reservation_companions(
                    db, matching['reservation_id'], CUSTOMER_RUTS[index], companions)
        _seed_reporting_examples(db, customer_ids)
        for customer_index, document, companions in (
            (1, REPORT_PASSENGERS[0][2], REPORT_COMPANIONS),
            (2, REPORT_PASSENGERS[2][2], ACTIVE_COMPANIONS),
        ):
            example = db.one('''SELECT r.reservation_id FROM reservations r
                JOIN reservation_passengers rp ON rp.reservation_id=r.reservation_id
                WHERE r.user_id=? AND rp.document_number=? AND r.status='confirmed'
                ORDER BY r.reservation_id LIMIT 1''', (customer_ids[customer_index], document))
            if example:
                _seed_reservation_companions(
                    db, example['reservation_id'], document, companions, inherit_history=True)
    print('Datos de demostración cargados correctamente.')
