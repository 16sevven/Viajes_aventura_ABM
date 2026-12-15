from dominio import Destination
from persistencia.base_dao import BaseDAO


class DestinationDAO(BaseDAO):
    model_class = Destination
    table = 'destinations'
    primary_key = 'destination_id'
    columns = ('name', 'country_id', 'description', 'base_cost', 'is_active')

    @classmethod
    def list_with_country(cls, db, active_only=False):
        statement = '''SELECT d.destination_id,d.name,d.country_id,c.name AS country,d.description,
            d.base_cost,d.is_active FROM destinations d
            JOIN countries c ON c.country_id=d.country_id'''
        if active_only:
            statement += ' WHERE d.is_active=1'
        return db.all(statement + ' ORDER BY d.destination_id')
