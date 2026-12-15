from dominio import TripStatus
from persistencia.base_dao import BaseDAO


class TripStatusDAO(BaseDAO):
    model_class = TripStatus
    table = 'trip_status'
    primary_key = 'trip_status_id'
    columns = ('name', 'description')
