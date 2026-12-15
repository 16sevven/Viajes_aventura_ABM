from dominio import User
from persistencia.base_dao import BaseDAO


class UserDAO(BaseDAO):
    model_class = User
    table = 'users'
    primary_key = 'user_id'
    columns = ('first_name', 'last_name', 'email', 'password_hash', 'role')

    @classmethod
    def get_by_email(cls, email, db=None):
        from persistencia.connection import session
        if db is None:
            with session() as database:
                return cls.get_by_email(email, database)
        return db.one('SELECT * FROM users WHERE email=?', (email,))
