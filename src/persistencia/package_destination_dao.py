from dominio import PackageDestination
from persistencia.base_dao import BaseDAO


class PackageDestinationDAO(BaseDAO):
    model_class = PackageDestination
    table = 'package_destinations'
    primary_key = 'package_id'
    columns = ('package_id', 'destination_id', 'transport_type_id', 'visit_order')

    @classmethod
    def get_itinerary(cls, db, package_id):
        return db.all('''SELECT pd.package_id,pd.visit_order,d.destination_id,d.name AS destination,
            d.base_cost,d.is_active,t.transport_type_id,t.name AS transport
            FROM package_destinations pd
            JOIN destinations d ON d.destination_id=pd.destination_id
            JOIN transport_type t ON t.transport_type_id=pd.transport_type_id
            WHERE pd.package_id=? ORDER BY pd.visit_order''', (package_id,))

    @classmethod
    def get_booking_snapshot(cls, db, package_id):
        return db.all('''SELECT pd.visit_order,d.name AS destination_name,d.base_cost,d.is_active,
            t.name AS transport_name FROM package_destinations pd
            JOIN destinations d ON d.destination_id=pd.destination_id
            JOIN transport_type t ON t.transport_type_id=pd.transport_type_id
            WHERE pd.package_id=? ORDER BY pd.visit_order''' + db.lock_rows, (package_id,))

    @classmethod
    def get_by_id(cls, record_id, db=None):
        from persistencia.connection import session
        if not isinstance(record_id, tuple) or len(record_id) != 2:
            raise ValueError('Se requieren ID de paquete e ID de destino.')
        if db is None:
            with session() as database:
                return cls.get_by_id(record_id, database)
        return db.one('''SELECT * FROM package_destinations
            WHERE package_id=? AND destination_id=?''', record_id)

    @classmethod
    def update(cls, record_id, values, db=None):
        raise PermissionError('La modificación del recorrido debe gestionarse desde paquetes.')
