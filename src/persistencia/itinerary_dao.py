from dominio import ReservationItinerary
from persistencia.base_dao import BaseDAO


class ItineraryDAO(BaseDAO):
    model_class = ReservationItinerary
    table = 'reservation_itinerary'
    primary_key = 'itinerary_id'
    columns = ('reservation_id', 'visit_order', 'destination_name', 'transport_name', 'agreed_cost')

    @classmethod
    def list_for_reservation(cls, db, reservation_id):
        return db.all('''SELECT * FROM reservation_itinerary
            WHERE reservation_id=? ORDER BY visit_order''', (reservation_id,))
