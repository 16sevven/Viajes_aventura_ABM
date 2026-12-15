from dominio import PassengerProgress
from persistencia.base_dao import BaseDAO


class ProgressDAO(BaseDAO):
    model_class = PassengerProgress
    table = 'passenger_progress'
    primary_key = 'progress_id'
    columns = ('reservation_passenger_id', 'itinerary_id', 'trip_status_id', 'started_at', 'completed_at', 'responsible_user_id')

    @classmethod
    def list_for_reservation(cls, db, reservation_id, for_update=False):
        return db.all('''SELECT pr.progress_id,pr.reservation_passenger_id,pr.itinerary_id,
            ts.name AS trip_status,pr.trip_status_id,pr.started_at,pr.completed_at,pr.responsible_user_id,
            ri.destination_name,ri.visit_order,rp.first_name,rp.last_name
            FROM passenger_progress pr
            JOIN reservation_passengers rp ON rp.reservation_passenger_id=pr.reservation_passenger_id
            JOIN reservation_itinerary ri ON ri.itinerary_id=pr.itinerary_id
            JOIN trip_status ts ON ts.trip_status_id=pr.trip_status_id
            WHERE rp.reservation_id=? ORDER BY rp.reservation_passenger_id,ri.visit_order'''
            + (db.lock_rows if for_update else ''),
            (reservation_id,))

    @classmethod
    def get_tracking_details(cls, db, progress_id, for_update=False):
        return db.one('''SELECT pr.*,ri.visit_order,ts.name AS trip_status,r.departure_id,
            rp.reservation_id AS passenger_reservation,
            ri.reservation_id AS itinerary_reservation,
            r.status AS reservation_status
            FROM passenger_progress pr
            JOIN reservation_passengers rp ON rp.reservation_passenger_id=pr.reservation_passenger_id
            JOIN reservation_itinerary ri ON ri.itinerary_id=pr.itinerary_id
            JOIN reservations r ON r.reservation_id=rp.reservation_id
            JOIN trip_status ts ON ts.trip_status_id=pr.trip_status_id
            WHERE pr.progress_id=?''' + (db.lock_rows if for_update else ''), (progress_id,))
