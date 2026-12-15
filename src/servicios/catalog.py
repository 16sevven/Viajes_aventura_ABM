from complementos.validation import (
    MAX_COUNTRY_LENGTH, MAX_DESTINATION_LENGTH, MAX_DESCRIPTION_LENGTH, catalog_name_key, validate_text,
)
from dominio.country import Country
from dominio.destination import Destination
from dominio.rules import positive_integer, validate_amount
from persistencia.connection import session
from persistencia.country_dao import CountryDAO
from persistencia.destination_dao import DestinationDAO
from persistencia.transport_dao import TransportDAO
from persistencia.trip_status_dao import TripStatusDAO
from servicios.authentication import require_admin


def require_unique_destination(db, country_id, name, exclude=None):
    if db.one('SELECT country_id FROM countries WHERE country_id=?' + db.lock_rows, (country_id,)) is None:
        raise ValueError('El país no existe.')
    key = catalog_name_key(name)
    rows = db.all('SELECT destination_id,name FROM destinations WHERE country_id=?' + db.lock_rows, (country_id,))
    if any(row['destination_id'] != exclude and catalog_name_key(row['name']) == key for row in rows):
        raise ValueError('Ya existe ese destino en el país seleccionado.')


class CatalogService:
    def list_countries(self):
        with session() as db:
            countries = CountryDAO.list_models(db)
            return [{'country_id': country.country_id, 'name': country.name} for country in sorted(countries, key=lambda item: item.country_id)]

    def add_country(self, admin, name):
        require_admin(admin)
        country = Country(0, validate_text(name, 'País', MAX_COUNTRY_LENGTH, kind='name'))
        with session(write=True) as db:
            return CountryDAO.create_model(country, db)

    def list_destinations(self, active_only=False):
        with session() as db:
            records = DestinationDAO.list_with_country(db, active_only)
            result = []
            for record in records:
                destination = DestinationDAO.as_model(record)
                public_record = {key: value for key, value in record.items() if key != 'country_id'}
                result.append({**public_record, 'name': destination.name, 'base_cost': str(destination.base_cost), 'is_active': int(destination.is_active)})
            return result

    def add_destination(self, admin, name, country_id, base_cost, description=''):
        require_admin(admin)
        country_id = positive_integer(country_id, 'País')
        destination = Destination(
            0,
            validate_text(name, 'Destino', MAX_DESTINATION_LENGTH, kind='name'),
            country_id,
            validate_text(description or '', 'Descripción', MAX_DESCRIPTION_LENGTH, allow_empty=True, kind='description'),
            validate_amount(base_cost, 'Costo base'),
            True,
        )
        with session(write=True) as db:
            require_unique_destination(db, country_id, destination.name)
            return DestinationDAO.create_model(destination, db)

    def update_destination(self, admin, destination_id, name, country_id, base_cost, description=''):
        require_admin(admin)
        destination_id = positive_integer(destination_id, 'Destino')
        country_id = positive_integer(country_id, 'País')
        with session(write=True) as db:
            destination = DestinationDAO.get_model(destination_id, db)
            if destination is None:
                raise ValueError('Destino inexistente.')
            destination.name = validate_text(name, 'Destino', MAX_DESTINATION_LENGTH, kind='name')
            require_unique_destination(db, country_id, destination.name, exclude=destination_id)
            destination.country_id = country_id
            destination.base_cost = validate_amount(base_cost, 'Costo')
            destination.description = validate_text(description or '', 'Descripción', MAX_DESCRIPTION_LENGTH, allow_empty=True, kind='description')
            if not DestinationDAO.update_model(destination, db):
                raise ValueError('Destino inexistente.')

    def deactivate_destination(self, admin, destination_id):
        require_admin(admin)
        with session(write=True) as db:
            destination = DestinationDAO.get_model(positive_integer(destination_id, 'Destino'), db)
            if destination is None:
                raise ValueError('Destino inexistente.')
            destination.retire()
            if not DestinationDAO.update_model(destination, db):
                raise ValueError('Destino inexistente.')

    def list_transports(self):
        with session() as db:
            return [{'transport_type_id': item.transport_type_id, 'name': item.name, 'description': item.description}
                    for item in TransportDAO.list_models(db)]

    def list_statuses(self):
        with session() as db:
            return [{'trip_status_id': item.trip_status_id, 'name': item.name, 'description': item.description}
                    for item in TripStatusDAO.list_models(db)]
