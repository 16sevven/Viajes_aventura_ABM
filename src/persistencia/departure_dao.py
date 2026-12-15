from datetime import date

from dominio import PackageDeparture
from persistencia.base_dao import BaseDAO


class DepartureDAO(BaseDAO):
    model_class = PackageDeparture
    table = 'package_departures'
    primary_key = 'departure_id'
    columns = ('package_id', 'trip_status_id', 'start_date', 'end_date', 'available_slots', 'price')

    @classmethod
    def list_with_packages(cls, db, available_only=False):
        statement = '''SELECT dep.departure_id,dep.package_id,dep.trip_status_id,p.name AS package_name,
            dep.start_date,dep.end_date,dep.price,dep.available_slots,
            ts.name AS trip_status,p.is_active FROM package_departures dep
            JOIN packages p ON p.package_id=dep.package_id
            JOIN trip_status ts ON ts.trip_status_id=dep.trip_status_id'''
        parameters = ()
        if available_only:
            statement += """ WHERE p.is_active=1 AND dep.available_slots>0 AND ts.name='Planned' AND dep.start_date>=?
                AND NOT EXISTS (SELECT 1 FROM package_destinations pd
                    JOIN destinations d ON d.destination_id=pd.destination_id
                    WHERE pd.package_id=p.package_id AND d.is_active=0)"""
            parameters = (date.today().isoformat(),)
        return db.all(statement + ' ORDER BY dep.departure_id ASC', parameters)

    @classmethod
    def get_booking_details(cls, db, departure_id):
        return db.one('''SELECT dep.*,p.is_active,t.name AS trip_status
            FROM package_departures dep
            JOIN packages p ON p.package_id=dep.package_id
            JOIN trip_status t ON t.trip_status_id=dep.trip_status_id
            WHERE dep.departure_id=?''' + db.lock_rows, (departure_id,))

    @classmethod
    def claim_slots(cls, db, departure_id, amount):
        affected, _ = db.execute('''UPDATE package_departures SET available_slots=available_slots-?
            WHERE departure_id=? AND available_slots>=?''', (amount,departure_id,amount))
        return affected == 1

    @classmethod
    def restore_slots(cls, db, departure_id, amount):
        db.execute('''UPDATE package_departures SET available_slots=available_slots+?
            WHERE departure_id=?''', (amount,departure_id))

    @classmethod
    def get_status(cls, db, departure_id):
        return db.one('''SELECT ts.name AS state FROM package_departures pd
            JOIN trip_status ts ON ts.trip_status_id=pd.trip_status_id
            WHERE pd.departure_id=?''', (departure_id,))
