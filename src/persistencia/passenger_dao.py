from dominio import ReservationPassenger
from persistencia.base_dao import BaseDAO


class PassengerDAO(BaseDAO):
    model_class = ReservationPassenger
    table = 'reservation_passengers'
    primary_key = 'reservation_passenger_id'
    columns = ('reservation_id', 'first_name', 'last_name', 'document_number', 'document_type')

    @classmethod
    def confirmed_documents(cls, db, departure_id):
        return db.all('''SELECT p.document_type, p.document_number FROM reservation_passengers p
            JOIN reservations r ON r.reservation_id=p.reservation_id
            WHERE r.departure_id=? AND r.status='confirmed' ''' + db.lock_rows, (departure_id,))

    @classmethod
    def list_for_reservation(cls, db, reservation_id):
        return db.all('''SELECT * FROM reservation_passengers
            WHERE reservation_id=? ORDER BY reservation_passenger_id''', (reservation_id,))

    @classmethod
    def list_for_report(cls, db, package_id=None, start_date=None, end_date=None):
        statement = '''SELECT rp.reservation_passenger_id, rp.reservation_id,
            rp.first_name, rp.last_name, rp.document_number, rp.document_type,
            p.package_id, p.name AS package_name,
            d.departure_id, d.start_date, r.status AS reservation_status,
            COUNT(pr.progress_id) AS total_stages,
            SUM(CASE WHEN ts.name='Completed' THEN 1 ELSE 0 END) AS completed_stages,
            SUM(CASE WHEN ts.name='In Progress' THEN 1 ELSE 0 END) AS active_stages,
            SUM(CASE WHEN ts.name='Cancelled' THEN 1 ELSE 0 END) AS cancelled_stages
            FROM reservation_passengers rp
            JOIN reservations r ON r.reservation_id=rp.reservation_id
            JOIN package_departures d ON d.departure_id=r.departure_id
            JOIN packages p ON p.package_id=d.package_id
            LEFT JOIN passenger_progress pr ON pr.reservation_passenger_id=rp.reservation_passenger_id
            LEFT JOIN trip_status ts ON ts.trip_status_id=pr.trip_status_id
            WHERE 1=1
        '''
        params = []
        if package_id is not None:
            statement += ' AND p.package_id=?'
            params.append(package_id)
        if start_date is not None:
            statement += ' AND d.start_date>=?'
            params.append(start_date)
        if end_date is not None:
            statement += ' AND d.start_date<=?'
            params.append(end_date)
        statement += '''
            GROUP BY rp.reservation_passenger_id, rp.reservation_id,
                rp.first_name, rp.last_name, rp.document_number, rp.document_type,
                p.package_id, p.name, d.departure_id, d.start_date, r.status
            ORDER BY rp.reservation_passenger_id ASC
        '''
        return db.all(statement, tuple(params))
