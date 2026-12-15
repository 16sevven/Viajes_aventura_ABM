from dominio import TransportType
from persistencia.base_dao import BaseDAO


class TransportDAO(BaseDAO):
    model_class = TransportType
    table = 'transport_type'
    primary_key = 'transport_type_id'
    columns = ('name', 'description')
