from dominio import Country
from persistencia.base_dao import BaseDAO


class CountryDAO(BaseDAO):
    model_class = Country
    table = 'countries'
    primary_key = 'country_id'
    columns = ('name',)

    @classmethod
    def find_by_name(cls, name, db):
        return db.one('SELECT * FROM countries WHERE name=?', (name,))
