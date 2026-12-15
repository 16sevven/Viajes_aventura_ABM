from dominio import Reservation
from persistencia.base_dao import BaseDAO


class ReservationDAO(BaseDAO):
    model_class = Reservation
    table = 'reservations'
    primary_key = 'reservation_id'
    columns = ('user_id', 'departure_id', 'reservation_date', 'number_of_people', 'total_amount', 'status')

    @classmethod
    def list_detailed(cls, db, user_id=None):
        statement = '''SELECT r.reservation_id,r.user_id,u.email,r.departure_id,
            p.name AS package_name,d.start_date,d.end_date,r.reservation_date,
            r.number_of_people,r.total_amount,r.status
            FROM reservations r JOIN users u ON r.user_id=u.user_id
            JOIN package_departures d ON r.departure_id=d.departure_id
            JOIN packages p ON d.package_id=p.package_id'''
        if user_id is not None:
            statement += ' WHERE r.user_id=?'
        statement += ' ORDER BY r.reservation_id ASC'
        return db.all(statement, () if user_id is None else (user_id,))

    @classmethod
    def cancel_confirmed(cls, db, reservation_id):
        affected, _ = db.execute('''UPDATE reservations SET status='cancelled'
            WHERE reservation_id=? AND status='confirmed' ''', (reservation_id,))
        return affected == 1
