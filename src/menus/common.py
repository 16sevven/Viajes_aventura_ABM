import os
import sys
from decimal import Decimal
from shutil import get_terminal_size
from textwrap import fill, wrap

from complementos.plugins import clean_screen, pause_and_clean
from complementos.validation import FormCancelled, read_choice


FIELD_LABELS = {
    'user_id': 'ID de usuario',
    'first_name': 'Nombre',
    'last_name': 'Apellido',
    'email': 'Correo',
    'role': 'Rol',
    'country_id': 'ID de país',
    'name': 'Nombre',
    'country': 'País',
    'destination_id': 'ID de destino',
    'destination': 'Destino',
    'description': 'Descripción',
    'base_cost': 'Costo base',
    'is_active': 'Activo',
    'transport_type_id': 'ID de transporte',
    'transport': 'Transporte',
    'trip_status_id': 'ID de estado',
    'trip_status': 'Estado del viaje',
    'package_id': 'ID de paquete',
    'package_name': 'Paquete',
    'base_price': 'Precio base',
    'destinations_count': 'Cantidad de destinos',
    'visit_order': 'Orden de visita',
    'departure_id': 'ID de salida',
    'start_date': 'Fecha de inicio',
    'end_date': 'Fecha de término',
    'available_slots': 'Cupos disponibles',
    'price': 'Precio',
    'reservation_id': 'ID de reserva',
    'reservation_date': 'Fecha de reserva',
    'number_of_people': 'Número de pasajeros',
    'total_amount': 'Monto total',
    'status': 'Estado',
    'reservation_passenger_id': 'ID de pasajero',
    'document_number': 'Documento',
    'itinerary_id': 'ID de itinerario',
    'destination_name': 'Destino',
    'transport_name': 'Transporte',
    'agreed_cost': 'Costo contratado',
    'progress_id': 'ID de avance',
    'completed_stages': 'Etapas completadas',
    'total_stages': 'Total de etapas',
    'started_at': 'Inicio de etapa',
    'completed_at': 'Término de etapa',
    'responsible_user_id': 'ID de responsable',
    'history_id': 'ID de cambio',
    'changed_at': 'Fecha y hora',
    'notes': 'Observación',
}

VALUE_LABELS = {
    'Planned': 'Planificado',
    'In Progress': 'En progreso',
    'Completed': 'Completado',
    'Cancelled': 'Cancelado',
    'confirmed': 'Confirmada',
    'cancelled': 'Cancelada',
    'admin': 'Administrador',
    'customer': 'Cliente',
    'Plane': 'Avión',
    'Bus': 'Autobús',
    'Train': 'Tren',
    'Car': 'Automóvil',
    'Boat': 'Barco',
    'Private Transfer': 'Traslado privado',
    'Ferry': 'Transbordador',
    'Minibus': 'Minibús',
    'Metro': 'Metro',
    'Bicycle': 'Bicicleta',
}

SECTION_LABELS = {
    'reservation': 'RESERVA',
    'passengers': 'PASAJEROS',
    'itinerary': 'ITINERARIO',
    'progress': 'SEGUIMIENTO',
}


def show_header(title):
    clean_screen()
    width = max(16, min(78, get_terminal_size(fallback=(100, 24)).columns - 1))
    rule = ('─' if sys.stdout.isatty() else '-') * width
    print('\n' + style(rule, '36'))
    heading = fill(f'VIAJES AVENTURA | {title}', width=width - 4, subsequent_indent='  ')
    print('  ' + style(heading, '1;36'))
    print(style(rule, '36'))
    print(fill('CANCELAR para volver sin guardar.', width=width - 2, initial_indent='  ',
               subsequent_indent='  '))


def style(value, color):
    if sys.stdout.isatty() and 'NO_COLOR' not in os.environ and (os.name != 'nt' or os.getenv('WT_SESSION')):
        return f'\033[{color}m{value}\033[0m'
    return value


def show_options(*options):
    print()
    for number, label in options:
        print(f"  {style(f'[{number}]', '33' if number == '0' else '1;36')}  {label}")
    print()


def display_records(rows):
    if not rows:
        print('No hay registros disponibles.')
        return
    for row in rows:
        cells = []
        for key, value in row.items():
            label = FIELD_LABELS.get(key, key.replace('_', ' ').capitalize())
            if key == 'is_active':
                shown = 'Sí' if value else 'No'
            else:
                shown = VALUE_LABELS.get(value, value) if isinstance(value, str) else value
            cells.append(f'{label}: {shown}')
        print(' | '.join(cells))


def choose_trip_status():
    options = {'1': 'Planned', '2': 'In Progress', '3': 'Completed', '4': 'Cancelled'}
    print('1. Planificado')
    print('2. En progreso')
    print('3. Completado')
    print('4. Cancelado')
    return options[read_choice('Seleccione el estado: ', options)]


def run_action(func, *, propagate_cancel=False):
    try:
        func()
    except FormCancelled:
        if propagate_cancel:
            raise
        print('Operación cancelada. No se guardaron datos nuevos de este formulario.')
    except (ValueError, PermissionError, RuntimeError) as error:
        print(f'Operación no realizada: {error}')
    pause_and_clean()


def format_money(value):
    number = Decimal(str(value))
    formatted = f'{number:,.2f}' if number != number.to_integral_value() else f'{number:,.0f}'
    return '$' + formatted.translate(str.maketrans(',.', '.,'))


def format_document(person):
    labels = {'rut': 'RUT', 'passport': 'Pasaporte'}
    label = labels.get(person.get('document_type'))
    number = person['document_number']
    return f'{label} {number}' if label else number


def print_wrapped_table(headers, rows, preferred_widths=None, minimum_widths=None, right_align=()):
    if not rows:
        print('No hay registros disponibles.')
        return
    headers = tuple(str(header) for header in headers)
    records = [tuple('-' if value is None else str(value) for value in record) for record in rows]
    if any(len(record) != len(headers) for record in records):
        raise ValueError('Las filas no coinciden con las columnas de la tabla.')
    natural = [max(len(header), *(len(row[index]) for row in records)) for index, header in enumerate(headers)]
    widths = list(preferred_widths) if preferred_widths else [min(30, value) for value in natural]
    if len(widths) != len(headers):
        raise ValueError('La configuración de columnas no coincide con la tabla.')
    widths = [max(3, min(width, natural[index])) for index, width in enumerate(widths)]
    minimums = list(minimum_widths) if minimum_widths else [3] * len(headers)
    if len(minimums) != len(headers):
        raise ValueError('La configuración mínima de columnas no coincide con la tabla.')
    limit = min(120, max(16, get_terminal_size(fallback=(112, 24)).columns - 1))
    spacing = 3 * (len(headers) - 1)
    if 3 * len(headers) + spacing > limit:
        for record in records:
            print('-' * limit)
            for header, value in zip(headers, record):
                print(fill(f'{header}: {value}', width=limit, subsequent_indent='  '))
        return
    while sum(widths) + spacing > limit:
        available = [index for index in range(len(widths)) if widths[index] > minimums[index]]
        if not available:
            break
        index = max(available, key=lambda item: widths[item] - minimums[item])
        widths[index] -= 1
    while sum(widths) + spacing > limit:
        available = [index for index, width in enumerate(widths) if width > 3]
        if not available:
            break
        index = max(available, key=lambda item: widths[item])
        widths[index] -= 1

    def pieces(value, width):
        parts = []
        for block in value.splitlines() or ['']:
            parts.extend(wrap(block, width=width, break_long_words=True, break_on_hyphens=False,
                              replace_whitespace=False, drop_whitespace=True) or [''])
        return parts

    def print_row(values):
        groups = [pieces(value, width) for value, width in zip(values, widths)]
        for line in range(max(len(group) for group in groups)):
            cells = []
            for index, (group, width) in enumerate(zip(groups, widths)):
                value = group[line] if line < len(group) else ''
                cells.append(value.rjust(width) if index in right_align else value.ljust(width))
            print(' | '.join(cells))

    border = '-' * (sum(widths) + spacing)
    print(border)
    print_row(headers)
    print(border)
    for row in records:
        print_row(row)
        print(border)


def display_countries_table(countries):
    print('\nPAÍSES REGISTRADOS')
    if not countries:
        print('No hay países registrados.')
        return
    print_wrapped_table(('ID', 'Nombre del País'), [
        (country['country_id'], country['name']) for country in countries
    ], (4, 32), (3, 12))


def display_destinations_table(destinations):
    print('\nDESTINOS TURÍSTICOS')
    if not destinations:
        print('No hay destinos disponibles.')
        return
    print_wrapped_table(
        ('ID', 'Destino', 'País', 'Costo Base', 'Estado', 'Descripción'),
        [
            (dest['destination_id'], dest.get('name', ''), dest.get('country', ''),
             format_money(dest['base_cost']),
             'Activo' if dest.get('is_active') else 'Inactivo',
             dest.get('description') or '-')
            for dest in destinations
        ], (4, 21, 15, 13, 10, 39), (3, 11, 8, 10, 6, 18), right_align=(3,)
    )


def display_transports_table(transports):
    print('\nMEDIOS DE TRANSPORTE')
    if not transports:
        print('No hay medios de transporte registrados.')
        return
    print_wrapped_table(('ID', 'Transporte'), [
        (item['transport_type_id'], VALUE_LABELS.get(item.get('name'), item.get('name', '')))
        for item in transports
    ], (4, 30), (3, 12))


def display_packages_table(packages):
    print('\nPAQUETES TURÍSTICOS')
    if not packages:
        print('No hay paquetes disponibles.')
        return
    print_wrapped_table(
        ('ID', 'Nombre del Paquete', 'Precio Base', 'Destinos', 'Estado'),
        [
            (pkg['package_id'], pkg['name'], format_money(pkg['base_price']),
             pkg.get('destinations_count', 0),
             'Activo' if pkg.get('is_active') else 'Inactivo')
            for pkg in packages
        ], (4, 42, 13, 8, 10), (3, 16, 11, 6, 7), right_align=(2, 3)
    )


def display_departures_table(departures):
    print('\nSALIDAS PROGRAMADAS')
    if not departures:
        print('No hay salidas disponibles.')
        return
    print_wrapped_table(
        ('ID', 'Paquete', 'Inicio', 'Término', 'Precio/Pers.', 'Cupos', 'Estado'),
        [
            (dep['departure_id'], dep.get('package_name', ''), dep['start_date'],
             dep['end_date'], format_money(dep['price']), dep['available_slots'],
             VALUE_LABELS.get(dep.get('trip_status'), dep.get('trip_status', '')))
            for dep in departures
        ], (4, 32, 10, 10, 13, 5, 13), (3, 14, 9, 9, 11, 5, 9), right_align=(4, 5)
    )


def display_itinerary_table(stops):
    print('\nITINERARIO DEL PAQUETE')
    if not stops:
        print('Este paquete no tiene etapas registradas.')
        return
    print_wrapped_table(
        ('Orden', 'Destino', 'Transporte', 'Costo Base'),
        [
            (stop['visit_order'], stop.get('destination', ''),
             VALUE_LABELS.get(stop.get('transport'), stop.get('transport', '')),
             format_money(stop['base_cost']))
            for stop in stops
        ], (5, 33, 25, 15), (4, 12, 12, 11), right_align=(3,)
    )


def display_reservations_table(reservations):
    print('\nRESERVAS')
    if not reservations:
        print('No hay reservas registradas.')
        return
    has_email = any('email' in reservation for reservation in reservations)
    if has_email:
        headers = ('ID', 'Cliente', 'Paquete', 'Inicio', 'Pers.', 'Total', 'Estado')
        rows = [
            (res['reservation_id'], res.get('email', ''), res.get('package_name', ''),
             res.get('start_date', ''), res['number_of_people'],
             format_money(res['total_amount']), VALUE_LABELS.get(res.get('status'), res.get('status', '')))
            for res in reservations
        ]
        print_wrapped_table(headers, rows, (4, 26, 29, 10, 5, 13, 12),
                            (3, 12, 13, 9, 4, 11, 9), right_align=(4, 5))
    else:
        headers = ('ID', 'Paquete', 'Inicio', 'Término', 'Pers.', 'Total', 'Estado')
        rows = [
            (res['reservation_id'], res.get('package_name', ''),
             res.get('start_date', ''), res.get('end_date', ''),
             res['number_of_people'], format_money(res['total_amount']),
             VALUE_LABELS.get(res.get('status'), res.get('status', '')))
            for res in reservations
        ]
        print_wrapped_table(headers, rows, (4, 31, 10, 10, 5, 13, 12),
                            (3, 13, 9, 9, 4, 11, 9), right_align=(4, 5))


def display_passenger_report_table(passengers):
    print('\nPASAJEROS POR PAQUETE, FECHA Y ESTADO')
    if not passengers:
        print('No se encontraron pasajeros para los filtros seleccionados.')
        return
    print_wrapped_table(
        ('ID', 'Reserva', 'Pasajero', 'Documento', 'Paquete', 'Salida', 'Estado', 'Etapas'),
        [
            (person['reservation_passenger_id'], person['reservation_id'],
             f"{person['first_name']} {person['last_name']}", format_document(person),
             person['package_name'], person['start_date'],
             VALUE_LABELS.get(person['status'], person['status']),
             f"{person['completed_stages']}/{person['total_stages']}")
            for person in passengers
        ], (4, 7, 23, 17, 31, 10, 13, 7),
        (3, 5, 9, 9, 11, 8, 8, 5), right_align=(7,)
    )


def display_passengers_table(passengers):
    print('\nPASAJEROS DE LA RESERVA')
    if not passengers:
        print('No hay pasajeros registrados.')
        return
    print_wrapped_table(
        ('ID', 'Nombre', 'Apellido', 'Documento'),
        [
            (person['reservation_passenger_id'], person['first_name'],
             person['last_name'], format_document(person))
            for person in passengers
        ], (4, 22, 22, 20), (3, 9, 9, 12)
    )


def display_reservation_itinerary_table(itinerary):
    print('\nITINERARIO CONTRATADO')
    if not itinerary:
        print('No hay etapas registradas.')
        return
    print_wrapped_table(
        ('Orden', 'Destino', 'Transporte', 'Costo Acordado'),
        [
            (stage['visit_order'], stage.get('destination_name', ''),
             VALUE_LABELS.get(stage.get('transport_name'), stage.get('transport_name', '')),
             format_money(stage['agreed_cost']))
            for stage in itinerary
        ], (5, 33, 25, 15), (4, 12, 12, 11), right_align=(3,)
    )


def display_progress_table(progress_rows, show_passenger=True):
    title = 'SEGUIMIENTO POR PASAJERO Y ETAPA' if show_passenger else 'ETAPAS DE SEGUIMIENTO'
    print(f'\n{title}')
    if not progress_rows:
        print('No hay registros de seguimiento.')
        return
    if show_passenger:
        print_wrapped_table(
            ('ID', 'Pasajero', 'Etapa', 'Estado', 'Inicio', 'Término'),
            [
                (row['progress_id'],
                 f"{row.get('first_name', '')} {row.get('last_name', '')}".strip(),
                 f"{row.get('visit_order', '')}. {row.get('destination_name', '')}",
                 VALUE_LABELS.get(row.get('trip_status'), row.get('trip_status', '')),
                 row.get('started_at') or '-', row.get('completed_at') or '-')
                for row in progress_rows
            ], (4, 24, 27, 13, 19, 19), (3, 10, 12, 9, 10, 10)
        )
    else:
        print_wrapped_table(
            ('ID', 'Etapa', 'Estado', 'Inicio', 'Término'),
            [
                (row['progress_id'],
                 f"{row.get('visit_order', '')}. {row.get('destination_name', '')}",
                 VALUE_LABELS.get(row.get('trip_status'), row.get('trip_status', '')),
                 row.get('started_at') or '-', row.get('completed_at') or '-')
                for row in progress_rows
            ], (4, 31, 13, 19, 19), (3, 12, 9, 10, 10)
        )


def display_reservation_details(data):
    res = data['reservation']
    status = VALUE_LABELS.get(res.get('status'), res.get('status', ''))
    print(
        f"\nRESUMEN RESERVA #{res['reservation_id']} | "
        f"Fecha: {res['reservation_date']} | "
        f"Pasajeros: {res['number_of_people']} | "
        f"Total: {format_money(res['total_amount'])} | "
        f"Estado: {status}"
    )
    display_passengers_table(data['passengers'])
    display_reservation_itinerary_table(data['itinerary'])
    display_progress_table(data['progress'])


def display_progress_history(data, detailed=False):
    show_header(f"HISTORIAL DE SEGUIMIENTO | RESERVA #{data['reservation_id']}")
    print(f"Pasajero     : {data['passenger_name']}")
    print(f"Etapa        : {data['visit_order']}. {data['destination_name']}")
    print(f"Estado actual: {VALUE_LABELS.get(data['current_status'], data['current_status'])}")
    if not data['events']:
        print('\nTodavía no hay registros históricos para esta etapa.')
        return
    events = []
    for number, event in enumerate(data['events'], start=1):
        current = VALUE_LABELS.get(event['new_status'], event['new_status'])
        previous = event['previous_status']
        action = f"{VALUE_LABELS.get(previous, previous)} -> {current}" if previous else current
        timestamp = str(event['changed_at'])[:19]
        if detailed:
            first = event.get('responsible_first_name')
            last = event.get('responsible_last_name')
            responsible = f"{first} {last or ''}".strip() if first else 'Sistema'
            events.append((number, timestamp, action, responsible, event.get('notes') or '-'))
        else:
            events.append((number, timestamp, action))
    print('\nCAMBIOS REGISTRADOS')
    if detailed:
        print_wrapped_table(
            ('#', 'Fecha y hora', 'Transición', 'Responsable', 'Observación'),
            events, (3, 19, 28, 18, 35), (3, 16, 15, 10, 15)
        )
    else:
        print_wrapped_table(
            ('#', 'Fecha y hora', 'Transición'),
            events, (3, 19, 33), (3, 16, 15)
        )
