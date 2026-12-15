from complementos.validation import MAX_PERSON_NAME_LENGTH, read_email, read_password_confirmation, read_text
from menus.common import show_header
from persistencia.connection import session
from servicios.authentication import email_registered, register_user


def prepare_initial_admin():
    with session() as db:
        admins = db.value("SELECT COUNT(*) FROM users WHERE role='admin'")
    if admins:
        return
    show_header('CONFIGURACIÓN DEL ADMINISTRADOR INICIAL')
    print('Cree una cuenta de administrador con su propia contraseña.')
    first = read_text('Nombre: ', 'Nombre', MAX_PERSON_NAME_LENGTH, kind='person')
    last = read_text('Apellido: ', 'Apellido', MAX_PERSON_NAME_LENGTH, kind='person')
    email = read_email('Correo electrónico: ', is_registered=email_registered)
    password = read_password_confirmation()
    register_user(first, last, email, password, role='admin', bootstrap=True)
    print('Administrador inicial creado correctamente.')
