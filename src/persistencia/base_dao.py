from dominio.mapping import entity_to_record, record_to_entity
from persistencia.connection import session


class BaseDAO:
    table = ''
    primary_key = ''
    columns = ()
    model_class = None

    @classmethod
    def as_model(cls, record):
        if cls.model_class is None:
            raise TypeError('El DAO debe declarar su clase de dominio.')
        return record_to_entity(cls.model_class, record)

    @classmethod
    def get_model(cls, record_id, db=None):
        return cls.as_model(cls.get_by_id(record_id, db))

    @classmethod
    def list_models(cls, db=None):
        return [cls.as_model(record) for record in cls.list_all(db)]

    @classmethod
    def create_model(cls, entity, db=None):
        if not isinstance(entity, cls.model_class):
            raise TypeError('Se requiere una instancia del dominio correspondiente.')
        return cls.create(entity_to_record(entity, cls.columns), db)

    @classmethod
    def update_model(cls, entity, db=None):
        if not isinstance(entity, cls.model_class):
            raise TypeError('Se requiere una instancia del dominio correspondiente.')
        return cls.update(getattr(entity, cls.primary_key), entity_to_record(entity, cls.columns), db)

    @classmethod
    def _database(cls, db=None):
        return db

    @classmethod
    def get_by_id(cls, record_id, db=None):
        if db is None:
            with session() as database:
                return cls.get_by_id(record_id, database)
        return db.one(f'SELECT * FROM {cls.table} WHERE {cls.primary_key}=?', (record_id,))

    @classmethod
    def list_all(cls, db=None):
        if db is None:
            with session() as database:
                return cls.list_all(database)
        return db.all(f'SELECT * FROM {cls.table} ORDER BY {cls.primary_key}')

    @classmethod
    def count(cls, db=None):
        if db is None:
            with session() as database:
                return cls.count(database)
        return db.value(f'SELECT COUNT(*) FROM {cls.table}')

    @classmethod
    def create(cls, values, db=None):
        if not values or set(values) - set(cls.columns):
            raise ValueError('Columnas de inserción no permitidas.')
        if db is None:
            with session(write=True) as database:
                return cls.create(values, database)
        fields = tuple(values)
        placeholders = ','.join('?' for _ in fields)
        names = ','.join(fields)
        _, record_id = db.execute(
            f'INSERT INTO {cls.table} ({names}) VALUES ({placeholders})',
            tuple(values[field] for field in fields)
        )
        return record_id

    @classmethod
    def update(cls, record_id, values, db=None):
        if not values or set(values) - set(cls.columns) or cls.primary_key in values:
            raise ValueError('Columnas de actualización no permitidas.')
        if db is None:
            with session(write=True) as database:
                return cls.update(record_id, values, database)
        assignments = ','.join(f'{field}=?' for field in values)
        changed, _ = db.execute(
            f'UPDATE {cls.table} SET {assignments} WHERE {cls.primary_key}=?',
            tuple(values.values()) + (record_id,)
        )
        return changed
