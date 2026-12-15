import os
import re
import sys
from unicodedata import normalize
from datetime import date, datetime
from decimal import Decimal, InvalidOperation


MAX_IDENTIFIER = 2147483647
MAX_AMOUNT = Decimal('9999999999.99')
MAX_PASSENGERS = 20
MAX_STOPS = 20
MAX_SLOTS = 1000
MAX_TRIP_DAYS = 180
MAX_COUNTRY_LENGTH = 60
MAX_DESTINATION_LENGTH = 80
MAX_PACKAGE_LENGTH = 100
MAX_DESCRIPTION_LENGTH = 400
MAX_PERSON_NAME_LENGTH = 20
EMAIL_PATTERN = re.compile(r'^[A-Za-z0-9_%+\-]+(?:\.[A-Za-z0-9_%+\-]+)*@(?:[A-Za-z0-9](?:[A-Za-z0-9\-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z]{2,63}$')
DATE_PATTERN = re.compile(r'^[0-9]{4}-[0-9]{2}-[0-9]{2}$')
AMOUNT_PATTERN = re.compile(r'^[0-9]{1,10}(?:[.,][0-9]{1,2})?$')
DOCUMENT_PATTERN = re.compile(r'^[A-Za-z0-9][A-Za-z0-9.\-]{3,29}$')
RUT_PATTERN = re.compile(r'(?:[0-9]{1,8}|[0-9]{1,3}\.[0-9]{3}|[0-9]{1,2}\.[0-9]{3}\.[0-9]{3})-?[0-9K]')


class FormCancelled(Exception):
    pass


def _input_masked_password(prompt='Contraseña: '):
    if sys.stdin is None:
        raise EOFError
    if not sys.stdin.isatty():
        return input(prompt)

    sys.stdout.write(prompt)
    sys.stdout.flush()
    chars = []

    if os.name == 'nt':
        import msvcrt

        while True:
            ch = msvcrt.getwch()
            if ch in ('\r', '\n'):
                sys.stdout.write('\n')
                sys.stdout.flush()
                return ''.join(chars)
            if ch == '\x03':
                sys.stdout.write('\n')
                sys.stdout.flush()
                raise KeyboardInterrupt
            if ch in ('\b', '\x7f'):
                if chars:
                    chars.pop()
                    sys.stdout.write('\b \b')
                    sys.stdout.flush()
            elif ch in ('\x00', '\xe0'):
                msvcrt.getwch()
            elif ch.isprintable():
                chars.append(ch)
                sys.stdout.write('*')
                sys.stdout.flush()
    else:
        import termios
        import tty

        fd = sys.stdin.fileno()
        old_settings = termios.tcgetattr(fd)
        try:
            tty.setraw(fd)
            while True:
                ch = sys.stdin.read(1)
                if ch in ('\r', '\n'):
                    sys.stdout.write('\r\n')
                    sys.stdout.flush()
                    return ''.join(chars)
                if ch == '\x03':
                    sys.stdout.write('\r\n')
                    sys.stdout.flush()
                    raise KeyboardInterrupt
                if ch == '\x04':
                    sys.stdout.write('\r\n')
                    sys.stdout.flush()
                    raise EOFError
                if ch in ('\x7f', '\b'):
                    if chars:
                        chars.pop()
                        sys.stdout.write('\b \b')
                        sys.stdout.flush()
                elif ch == '\x1b':
                    next1 = sys.stdin.read(1)
                    if next1 == '[':
                        sys.stdin.read(1)
                elif ch.isprintable():
                    chars.append(ch)
                    sys.stdout.write('*')
                    sys.stdout.flush()
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)


def validate_text(value, label, max_length=255, allow_empty=False, kind='general'):
    if not isinstance(value, str):
        raise ValueError(f'{label} debe ser texto.')
    text = normalize('NFC', value.strip())
    if kind == 'person':
        max_length = min(max_length, MAX_PERSON_NAME_LENGTH)
    if not text:
        if allow_empty:
            return None
        raise ValueError(f'{label} es obligatorio.')
    if len(text) > max_length:
        raise ValueError(f'{label} no puede superar {max_length} caracteres.')
    if any(ord(char) < 32 or ord(char) == 127 for char in text):
        raise ValueError(f'{label} contiene caracteres no permitidos.')
    if kind == 'person':
        text = ' '.join(text.split())
        if len(text) < 2 or not all(part.isalpha() for part in re.split(r"[ '\-’]", text)):
            raise ValueError(f'{label} debe tener al menos dos letras y solo puede incluir letras, espacios, guiones y apóstrofes entre palabras.')
    elif kind == 'name':
        text = ' '.join(text.split())
        allowed = " -'.’/&()º°"
        if not any(char.isalpha() for char in text) or any(not (char.isalpha() or char.isdecimal() or char in allowed) for char in text):
            raise ValueError(f'{label} contiene caracteres no permitidos.')
    elif kind == 'description':
        if not any(char.isalnum() for char in text):
            raise ValueError(f'{label} debe contener letras o números.')
    return text


def catalog_name_key(value):
    return ' '.join(normalize('NFC', value).split()).casefold()


def validate_email(value):
    email = validate_text(value, 'Correo electrónico', 150).lower()
    if not EMAIL_PATTERN.fullmatch(email):
        raise ValueError('Ingrese un correo válido, por ejemplo nombre@dominio.cl.')
    return email


def validate_password(value):
    if not isinstance(value, str) or len(value) < 8 or len(value) > 128 or len(value.encode('utf-8')) > 72:
        raise ValueError('La contraseña debe tener entre 8 y 128 caracteres y máximo 72 bytes.')
    if value.isspace() or any(ord(char) < 32 or ord(char) == 127 for char in value):
        raise ValueError('La contraseña contiene caracteres de control no permitidos.')
    return value


def validate_identifier(value, label='ID'):
    if type(value) is int:
        number = value
    elif isinstance(value, str) and re.fullmatch(r'[0-9]{1,10}', value.strip()):
        number = int(value.strip())
    else:
        raise ValueError(f'{label} debe ser un entero positivo, sin letras ni decimales.')
    if not 1 <= number <= MAX_IDENTIFIER:
        raise ValueError(f'{label} debe estar entre 1 y {MAX_IDENTIFIER}.')
    return number


def validate_integer(value, label, minimum=1, maximum=MAX_IDENTIFIER):
    if type(value) is int:
        number = value
    elif isinstance(value, str) and re.fullmatch(r'[0-9]{1,10}', value.strip()):
        number = int(value.strip())
    else:
        raise ValueError(f'{label} debe ser un número entero entre {minimum} y {maximum}.')
    if number < minimum or number > maximum:
        raise ValueError(f'{label} debe estar entre {minimum} y {maximum}.')
    return number


def validate_amount(value, label='Monto', positive=False):
    if type(value) is bool:
        raise ValueError(f'{label} debe ser numérico.')
    text = str(value).strip()
    if not AMOUNT_PATTERN.fullmatch(text):
        raise ValueError(f'{label} debe tener como máximo 10 dígitos enteros y dos decimales, sin separador de miles.')
    try:
        number = Decimal(text.replace(',', '.'))
    except (InvalidOperation, ValueError) as error:
        raise ValueError(f'{label} no es válido.') from error
    if not number.is_finite() or number < 0 or (positive and number == 0) or number > MAX_AMOUNT:
        raise ValueError(f'{label} debe estar entre {"0.01" if positive else "0"} y {MAX_AMOUNT}.')
    return number


def parse_date(value, label='Fecha'):
    if type(value) is date:
        return value
    if type(value) is datetime:
        return value.date()
    if not isinstance(value, str) or not DATE_PATTERN.fullmatch(value.strip()):
        raise ValueError(f'{label} debe tener el formato AAAA-MM-DD (ejemplo: 2027-01-15).')
    try:
        return date.fromisoformat(value.strip())
    except ValueError as error:
        raise ValueError(f'{label} no existe en el calendario.') from error


def validate_departure_date(value, label='Fecha', today=None):
    day = parse_date(value, label)
    minimum = today or date.today()
    if day < minimum:
        raise ValueError(f'{label} debe ser igual o posterior a {minimum.isoformat()}.')
    return day


def validate_date_range(start, end, today=None):
    start_day = validate_departure_date(start, 'Fecha de inicio', today=today)
    end_day = validate_departure_date(end, 'Fecha de término', today=today)
    if end_day < start_day:
        raise ValueError('La fecha de término no puede ser anterior a la de inicio.')
    if (end_day - start_day).days > MAX_TRIP_DAYS:
        raise ValueError(f'El viaje no puede durar más de {MAX_TRIP_DAYS} días.')
    return start_day, end_day


def validate_query_date(value, label='Fecha de consulta', today=None):
    if value is None or value == '':
        return None
    day = parse_date(value, label)
    lower = date(2000, 1, 1)
    if day < lower:
        raise ValueError(f'{label} debe ser igual o posterior a {lower.isoformat()}.')
    return day


def validate_query_date_range(start=None, end=None, today=None):
    first = validate_query_date(start, 'Fecha desde', today=today)
    last = validate_query_date(end, 'Fecha hasta', today=today)
    if first is not None and last is not None and first > last:
        raise ValueError('La fecha hasta no puede ser anterior a la fecha desde.')
    return first, last


def validate_document(value):
    document = validate_text(value, 'Documento', 30).upper()
    if not DOCUMENT_PATTERN.fullmatch(document) or not any(char.isdigit() for char in document):
        raise ValueError('El documento debe tener entre 4 y 30 caracteres e incluir números; se permiten letras, puntos y guiones.')
    return document



def normalize_rut(value):
    text = validate_text(value, 'RUT', 14).upper()
    if not RUT_PATTERN.fullmatch(text):
        raise ValueError('Ingrese un RUT con su dígito verificador (ejemplo: 12.345.678-5).')
    digits = text.replace('.', '').replace('-', '')
    number = int(digits[:-1])
    if not number:
        raise ValueError('El número de RUT debe ser mayor que cero.')
    return f"{number:,}".replace(',', '.') + f'-{digits[-1]}'


def rut_check_digit(number):
    total = sum(int(digit) * (2 + index % 6) for index, digit in enumerate(reversed(str(number))))
    return '0123456789K'[(11 - total % 11) % 11]


def validate_rut(value):
    document = normalize_rut(value)
    body, check_digit = document.split('-')
    if rut_check_digit(body.replace('.', '')) != check_digit:
        raise ValueError('El dígito verificador del RUT es incorrecto.')
    return document


def validate_passport(value):
    document = validate_text(value, 'Pasaporte', 20).upper()
    if not re.fullmatch(r'[A-Z0-9]{5,20}', document):
        raise ValueError('El pasaporte debe contener entre 5 y 20 letras o números, sin espacios ni símbolos.')
    if not any(char.isdigit() for char in document):
        raise ValueError('El pasaporte debe incluir al menos un número.')
    return document


def validate_passenger_document(value, document_type):
    if document_type == 'rut':
        return validate_rut(value)
    if document_type == 'passport':
        return validate_passport(value)
    raise ValueError('El tipo de documento debe ser RUT o pasaporte.')


def validate_choice(value, choices):
    text = str(value).strip().lower()
    valid = {str(item).lower(): str(item) for item in choices}
    if text not in valid:
        raise ValueError(f'Seleccione una opción válida: {", ".join(valid.values())}.')
    return valid[text]


def validate_confirmation(value):
    choice = validate_choice(value, ('s', 'n'))
    return choice == 's'


def read_value(prompt, validator, allow_empty=False, reader=None):
    reader = reader or input
    while True:
        try:
            response = reader(prompt)
        except KeyboardInterrupt as error:
            raise FormCancelled('Entrada interrumpida.') from error
        if not isinstance(response, str):
            raise FormCancelled('Entrada interrumpida.')
        text = response.strip()
        if text.casefold() in ('cancelar', ':q'):
            raise FormCancelled('Operación cancelada.')
        if not text and allow_empty:
            return None
        try:
            return validator(text)
        except (TypeError, ValueError) as error:
            print(f'{error} Intente nuevamente o escriba CANCELAR.')


def read_text(prompt, label, maximum, kind='name', optional=False):
    return read_value(prompt, lambda text: validate_text(text, label, maximum, kind=kind), allow_empty=optional)


def read_email(prompt='Correo electrónico: ', is_registered=None):
    def check(text):
        email = validate_email(text)
        if is_registered is not None and is_registered(email):
            raise ValueError('El correo ya está registrado. Ingrese uno diferente.')
        return email
    return read_value(prompt, check)


def read_password(prompt='Contraseña: '):
    return read_value(prompt, validate_password, reader=_input_masked_password)


def read_password_confirmation():
    first = read_password('Contraseña (mínimo 8 caracteres): ')
    while True:
        second = read_password('Repetir contraseña: ')
        if first == second:
            return first
        print('Las contraseñas no coinciden. Repita la confirmación o escriba CANCELAR para comenzar de nuevo.')


def read_identifier(prompt, records=None, key=None, optional=False):
    available = None
    if records is not None:
        if not key:
            raise ValueError('Es necesario indicar la clave del identificador.')
        available = {validate_identifier(item[key], key) for item in records}
        if not available and not optional:
            raise ValueError('No existen registros disponibles para seleccionar.')
    def check(text):
        number = validate_identifier(text)
        if available is not None and number not in available:
            raise ValueError('El ID no está en los registros disponibles.')
        return number
    return read_value(prompt, check, allow_empty=optional)


def read_integer(prompt, label, minimum=1, maximum=MAX_IDENTIFIER):
    return read_value(prompt, lambda text: validate_integer(text, label, minimum, maximum))


def read_amount(prompt, label, optional=False, positive=False):
    return read_value(prompt, lambda text: validate_amount(text, label, positive), allow_empty=optional)


def read_date(prompt, label='Fecha'):
    return read_value(prompt, lambda text: validate_departure_date(text, label).isoformat())


def read_end_date(prompt, start):
    return read_value(prompt, lambda text: validate_date_range(start, text)[1].isoformat())


def read_query_date(prompt, label, start=None):
    def check(text):
        day = validate_query_date(text, label)
        if start is not None:
            validate_query_date_range(start, day)
        return day.isoformat()
    return read_value(prompt, check, allow_empty=True)


def read_choice(prompt, choices):
    return read_value(prompt, lambda text: validate_choice(text, choices))


def read_confirmation(prompt):
    return read_value(prompt, validate_confirmation)


def read_document_type():
    print('Tipo de documento:')
    print('1. RUT chileno')
    print('2. Pasaporte')
    option = read_choice('Seleccione una opción (1/2): ', ('1', '2'))
    return 'rut' if option == '1' else 'passport'


def read_document_by_type(document_type):
    if document_type == 'rut':
        return read_value('RUT (ejemplo: 12.345.678-5): ', validate_rut)
    if document_type == 'passport':
        return read_value('Número de pasaporte: ', validate_passport)
    raise ValueError('Tipo de documento no válido.')


def read_document(prompt='Documento: '):
    return read_value(prompt, validate_document)


