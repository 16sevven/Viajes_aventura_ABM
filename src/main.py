from complementos.plugins import pause_and_clean
from complementos.validation import FormCancelled, read_choice, read_confirmation, read_email, read_password, read_password_confirmation, read_text
from menus.common import show_header, show_options
from menus.menu_admin import admin_menu
from menus.menu_customer import customer_menu
from persistencia.connection import DatabaseError
from persistencia.create_database import create_tables
from persistencia.seed_admin import prepare_initial_admin
from persistencia.seed_database import seed_demo_data, seed_reference_data
from servicios.authentication import authenticate, close_session, email_registered, register_user


def register_customer():
    show_header('CREAR CUENTA DE CLIENTE')
    first = read_text('Nombre: ', 'Nombre', 80, kind='person')
    last = read_text('Apellido: ', 'Apellido', 80, kind='person')
    email = read_email('Correo: ', is_registered=email_registered)
    password = read_password_confirmation()
    if not read_confirmation('¿Confirmar registro de cliente? (S/N): '):
        print('Registro cancelado sin guardar datos.')
        return
    user_id = register_user(first, last, email, password)
    print(f'Cliente #{user_id} registrado correctamente.')


def sign_in():
    show_header('INICIAR SESIÓN')
    email = read_email('Correo electrónico: ')
    password = read_password('Contraseña: ')
    user = authenticate(email, password)
    if user is None:
        print('Credenciales incorrectas.')
        pause_and_clean()
        return
    try:
        if user['role'] == 'admin':
            admin_menu(user)
        elif user['role'] == 'customer':
            customer_menu(user)
        else:
            raise PermissionError('Rol de usuario no permitido.')
    finally:
        close_session(user)


def main():
    try:
        return run()
    except (EOFError, KeyboardInterrupt):
        print('\nHasta pronto.')
        return 0


def run():
    try:
        create_tables()
        seed_reference_data()
        prepare_initial_admin()
        seed_demo_data()
    except FormCancelled:
        print('Configuración inicial cancelada. No se pudo iniciar la aplicación.')
        return 1
    except DatabaseError + (ValueError, RuntimeError, ImportError, OSError) as error:
        print(f'No se pudo iniciar la base de datos. {error}')
        return 1
    while True:
        try:
            show_header('INICIO')
            show_options(('1', 'Iniciar sesión'), ('2', 'Registrarse como cliente'), ('0', 'Salir'))
            option = read_choice('Seleccione opción: ', ('0', '1', '2'))
            if option == '0':
                print('Hasta pronto.')
                return
            if option == '1':
                sign_in()
            else:
                register_customer()
                pause_and_clean()
        except FormCancelled:
            print('Operación cancelada. Regresando al inicio.')
            pause_and_clean()
        except DatabaseError:
            print('No se pudo completar la operación en la base de datos. Revise la conexión e intente nuevamente.')
            pause_and_clean()
        except (ValueError, PermissionError, RuntimeError) as error:
            print(f'Operación no realizada: {error}')
            pause_and_clean()


if __name__ == '__main__':
    raise SystemExit(main())
