import hashlib
import hmac
import re
import secrets
from dataclasses import asdict

from complementos.validation import MAX_PERSON_NAME_LENGTH, validate_email, validate_password, validate_text
from dominio.user import User
from persistencia.connection import session
from persistencia.user_dao import UserDAO


EMAIL_PATTERN = re.compile(r'^[^\s@]+@[^\s@]+\.[^\s@]+$')
ACTIVE_SESSIONS = {}
VALID_ROLES = ('admin', 'customer')


def hash_password(password):
    password = validate_password(password)
    salt = secrets.token_bytes(16)
    work = hashlib.scrypt(password.encode('utf8'), salt=salt, n=16384, r=8, p=1, dklen=32)
    return f'scrypt$16384$8$1${salt.hex()}${work.hex()}'


def register_user(first_name, last_name, email, password, role='customer', bootstrap=False):
    first_name = validate_text(first_name, 'Nombre', MAX_PERSON_NAME_LENGTH, kind='person')
    last_name = validate_text(last_name, 'Apellido', MAX_PERSON_NAME_LENGTH, kind='person')
    email = validate_email(email)
    if role not in VALID_ROLES:
        raise ValueError('Rol no válido.')
    if role == 'admin' and not bootstrap:
        raise PermissionError('El sistema no permite administrar roles ni crear administradores adicionales.')
    new_user = User(0, first_name, last_name, email, hash_password(password), role)
    with session(write=True) as db:
        if new_user.role == 'admin' and db.value("SELECT COUNT(*) FROM users WHERE role='admin'") != 0:
            raise PermissionError('Solo se puede crear el administrador inicial del sistema.')
        if UserDAO.get_by_email(new_user.email, db):
            raise ValueError('El correo ya está registrado.')
        return UserDAO.create_model(new_user, db)


def email_registered(email):
    email = validate_email(email)
    with session() as db:
        return UserDAO.get_by_email(email, db) is not None


def authenticate(email, password):
    if not isinstance(email, str) or not isinstance(password, str):
        return None
    with session() as db:
        user = UserDAO.as_model(UserDAO.get_by_email(email.strip().lower(), db))
    if user is None or user.role not in VALID_ROLES:
        return None
    try:
        algo, n, r, p, salt, stored = user.password_hash.split('$')
        if algo != 'scrypt' or (n, r, p) != ('16384', '8', '1'):
            return None
        computed = hashlib.scrypt(password.encode('utf8'), salt=bytes.fromhex(salt), n=16384, r=8, p=1, dklen=32)
        match = hmac.compare_digest(computed, bytes.fromhex(stored))
    except (ValueError, TypeError, AttributeError):
        return None
    if not match:
        return None
    token = secrets.token_urlsafe(32)
    ACTIVE_SESSIONS[token] = user.user_id
    result = asdict(user)
    result.pop('password_hash', None)
    result['session_token'] = token
    return result


def require_session(user_session):
    if not isinstance(user_session, dict):
        raise PermissionError('Debe iniciar sesión.')
    user_id = user_session.get('user_id')
    token = user_session.get('session_token')
    if type(user_id) is not int or user_id <= 0 or not isinstance(token, str):
        raise PermissionError('Sesión inválida.')
    if ACTIVE_SESSIONS.get(token) != user_id:
        raise PermissionError('La sesión no es válida o fue cerrada.')
    with session() as db:
        actual = UserDAO.get_model(user_id, db)
    if (actual is None or actual.email != user_session.get('email')
            or actual.role != user_session.get('role') or actual.role not in VALID_ROLES):
        ACTIVE_SESSIONS.pop(token, None)
        raise PermissionError('Sesión inválida o permisos modificados.')
    public = asdict(actual)
    public.pop('password_hash', None)
    return public


def require_admin(user_session):
    user = require_session(user_session)
    if user['role'] != 'admin':
        raise PermissionError('Acción exclusiva del administrador.')
    return user


def require_customer(user_session):
    user = require_session(user_session)
    if user['role'] != 'customer':
        raise PermissionError('Acción exclusiva del cliente.')
    return user


def close_session(user_session):
    if isinstance(user_session, dict):
        token = user_session.get('session_token')
        if isinstance(token, str):
            ACTIVE_SESSIONS.pop(token, None)
