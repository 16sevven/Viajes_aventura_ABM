from decimal import Decimal

from complementos.plugins import clean_screen, pause_and_clean
from complementos.validation import (
    MAX_PERSON_NAME_LENGTH,
    FormCancelled,
    MAX_AMOUNT,
    MAX_PASSENGERS,
    read_choice,
    read_confirmation,
    read_document_by_type,
    read_document_type,
    read_integer,
    read_text,
)
from menus.common import (
    VALUE_LABELS,
    format_document,
    format_money,
    print_wrapped_table,
    display_itinerary_table,
    display_progress_history,
    run_action,
    show_header,
    show_options,
)
from servicios.authentication import require_customer
from servicios.packages import PackageService
from servicios.reservations import ReservationService


def _print_table(headers, rows):
    preferences = {
        'Opción': 6, 'N°': 4, 'Paquete': 44, 'Pasajero': 32,
        'Etapa': 30, 'Destino': 34, 'Transporte': 23, 'Documento': 20,
        'Estado': 13, 'Precio base': 15, 'Precio/persona': 16,
        'Personas': 8, 'Total': 15, 'Cupos': 6, 'Destinos': 8,
        'Inicio': 19, 'Término': 19, 'Salida': 12, 'Costo': 15,
        'Tipo': 12, 'Cambio de estado': 29, 'Fecha y hora': 19,
        'Fecha de reserva': 19, 'Monto total': 15,
    }
    right = {'Total', 'Costo', 'Precio base', 'Precio/persona', 'Monto total', 'Cupos'}
    print_wrapped_table(
        headers, rows,
        preferred_widths=[preferences.get(header, 23) for header in headers],
        minimum_widths=[3 if header in ('Opción', 'N°') else 8 for header in headers],
        right_align=tuple(index for index, header in enumerate(headers) if header in right),
    )


def _choose_record(title, records, describe, headers, empty_message='No hay registros disponibles.'):
    print(f'\n{title}')
    if not records:
        print(empty_message)
        return None
    rows = [(f'{number})', *describe(record)) for number, record in enumerate(records, start=1)]
    _print_table(('Opción', *headers), rows)
    print('0) Volver')
    choices = tuple(str(number) for number in range(len(records) + 1))
    option = read_choice('Seleccione una opción: ', choices)
    return None if option == '0' else records[int(option) - 1]


def _package_label(package):
    status = 'Activo' if package.get('is_active') else 'Inactivo'
    return (
        str(package['name']),
        format_money(package['base_price']),
        str(package.get('destinations_count', 0)),
        status,
    )


def _departure_label(departure):
    status = VALUE_LABELS.get(departure.get('trip_status'), departure.get('trip_status', ''))
    return (
        str(departure['start_date']),
        str(departure['end_date']),
        format_money(departure['price']),
        str(departure['available_slots']),
        status,
    )


def _reservation_label(reservation):
    status = VALUE_LABELS.get(reservation.get('status'), reservation.get('status', ''))
    return (
        str(reservation.get('package_name', 'Paquete turístico')),
        str(reservation.get('start_date', '-')),
        str(reservation['number_of_people']),
        format_money(reservation['total_amount']),
        status,
    )


def _passenger_label(passenger):
    return (
        f"{passenger['first_name']} {passenger['last_name']}",
        format_document(passenger),
    )


def _stage_label(stage):
    status = VALUE_LABELS.get(stage.get('trip_status'), stage.get('trip_status', ''))
    return (
        f"{stage.get('visit_order', '-')}. {stage.get('destination_name', 'Etapa')}",
        str(status),
        str(stage.get('started_at') or '-'),
        str(stage.get('completed_at') or '-'),
    )


def _complete_booking(user, departures, preselected_departure_id=None):
    if not departures:
        print('No hay salidas disponibles para reservar en este momento.')
        return
    if preselected_departure_id is None:
        selected = _choose_record('SALIDAS DISPONIBLES', departures, _departure_label, ('Inicio', 'Término', 'Precio/persona', 'Cupos', 'Estado'))
        if selected is None:
            return
    else:
        selected = next(dep for dep in departures if dep['departure_id'] == preselected_departure_id)
    departure_id = selected['departure_id']
    maximum = min(MAX_PASSENGERS, int(selected['available_slots']))
    if maximum < 1:
        raise ValueError('Esta salida ya no tiene cupos disponibles.')
    price = Decimal(str(selected['price']))
    if price:
        maximum = min(maximum, int(MAX_AMOUNT // price))
    if maximum < 1:
        raise ValueError('El precio supera el monto máximo permitido para una reserva.')
    print(f"\nSalida seleccionada: {selected.get('package_name', 'Paquete turístico')}")
    count = read_integer('Cantidad de pasajeros: ', 'Cantidad de pasajeros', 1, maximum)
    passengers = []
    documents = set()
    for index in range(count):
        print(f'\nPasajero {index + 1}')
        first = read_text('Nombre: ', 'Nombre del pasajero', MAX_PERSON_NAME_LENGTH, kind='person')
        last = read_text('Apellido: ', 'Apellido del pasajero', MAX_PERSON_NAME_LENGTH, kind='person')
        document_type = read_document_type()
        while True:
            document = read_document_by_type(document_type)
            if document not in documents:
                break
            print('Ese documento ya está en esta reserva. Ingrese otro.')
        documents.add(document)
        passengers.append((first, last, document, document_type))
    estimated = price * count
    show_header('RESUMEN DE LA RESERVA')
    print('\nDATOS DEL VIAJE')
    _print_table(('Paquete', 'Inicio', 'Término', 'Personas', 'Total'), [
        (
            selected.get('package_name', 'Paquete turístico'),
            selected['start_date'],
            selected['end_date'],
            str(count),
            format_money(estimated),
        )
    ])
    print(f'Precio por persona: {format_money(selected["price"])}')
    print('\nPASAJEROS DE LA RESERVA')
    _print_table(('N°', 'Pasajero', 'Tipo', 'Documento'), [
        (
            str(number),
            f'{first} {last}',
            'RUT' if document_type == 'rut' else 'Pasaporte',
            document,
        )
        for number, (first, last, document, document_type) in enumerate(passengers, start=1)
    ])
    print(f'\nTOTAL A PAGAR: {format_money(estimated)}')
    if not read_confirmation('¿Confirma el pago y la reserva? (S/N): '):
        print('Reserva cancelada sin guardar datos ni descontar cupos.')
        return
    reservation_id = ReservationService().book(user, departure_id, passengers, True)
    print(f'Reserva confirmada. Pasajeros e itinerario guardados. Referencia: {reservation_id}.')



def _show_customer_reservation_details(data):
    reservation = data['reservation']
    status = VALUE_LABELS.get(reservation.get('status'), reservation.get('status', ''))
    print('\nRESUMEN DE LA RESERVA')
    _print_table(('Fecha de reserva', 'Pasajeros', 'Monto total', 'Estado'), [
        (reservation['reservation_date'], reservation['number_of_people'],
         format_money(reservation['total_amount']), status),
    ])

    print('\nPASAJEROS REGISTRADOS')
    _print_table(('N°', 'Pasajero', 'Documento'), [
        (str(number), f"{person['first_name']} {person['last_name']}", format_document(person))
        for number, person in enumerate(data['passengers'], start=1)
    ])

    print('\nITINERARIO CONTRATADO')
    _print_table(('Etapa', 'Destino', 'Transporte', 'Costo'), [
        (str(stop['visit_order']), str(stop['destination_name']),
         VALUE_LABELS.get(stop.get('transport_name'), stop.get('transport_name', '')),
         format_money(stop['agreed_cost']))
        for stop in data['itinerary']
    ])

    print('\nESTADO ACTUAL DEL SEGUIMIENTO')
    stages = [
        (f"{person['first_name']} {person['last_name']}",
         f"{stage.get('visit_order', '-')}. {stage.get('destination_name', '')}",
         VALUE_LABELS.get(stage.get('trip_status'), stage.get('trip_status', '')))
        for person in data['passengers']
        for stage in data['progress']
        if stage['reservation_passenger_id'] == person['reservation_passenger_id']
    ]
    _print_table(('Pasajero', 'Etapa', 'Estado'), stages)


def browse_and_book(user):
    require_customer(user)
    service = PackageService()
    while True:
        go_back = False

        def operation():
            nonlocal go_back
            show_header('CATÁLOGO DE PAQUETES Y RESERVAS')
            packages = service.list_packages(active_only=True)
            if not packages:
                print('No hay paquetes turísticos disponibles.')
                go_back = True
                return
            selected = _choose_record('PAQUETES TURÍSTICOS', packages, _package_label, ('Paquete', 'Precio base', 'Destinos', 'Estado'))
            if selected is None:
                go_back = True
                return
            clean_screen()
            show_header('ITINERARIO DEL PAQUETE')
            print(f"\nPaquete: {selected['name']}")
            display_itinerary_table(service.get_itinerary(selected['package_id']))
            print('\n1) Consultar salidas disponibles para reservar')
            print('0) Volver a los paquetes')
            option = read_choice('Seleccione una opción: ', ('0', '1'))
            if option == '0':
                return
            departures = [
                departure for departure in service.list_departures(available_only=True)
                if departure['package_id'] == selected['package_id']
            ]
            clean_screen()
            show_header('SALIDAS DISPONIBLES')
            print(f"\nPaquete: {selected['name']}")
            _complete_booking(user, departures)

        try:
            run_action(operation, propagate_cancel=True)
        except FormCancelled:
            return
        if go_back:
            return


def _display_tracking_changes(changes, option_by_reservation=None):
    print('\nACTUALIZACIONES DEL SEGUIMIENTO')
    if not changes:
        print('Aún no hay cambios de estado registrados para los pasajeros de estas reservas.')
        return
    rows = []
    for change in changes:
        reservation = change['reservation_id']
        reference = (
            f"{option_by_reservation[reservation]})"
            if option_by_reservation is not None else 'Actual'
        )
        before = VALUE_LABELS.get(change['previous_status'], change['previous_status'])
        after = VALUE_LABELS.get(change['new_status'], change['new_status'])
        changed_at = str(change['changed_at']).split('.')[0].replace('T', ' ')
        rows.append((
            reference,
            f"{change['passenger_first_name']} {change['passenger_last_name']}",
            f"{change['visit_order']}. {change['destination_name']}",
            f'{before} -> {after}',
            changed_at,
        ))
    _print_table(('Reserva', 'Pasajero', 'Etapa', 'Cambio de estado', 'Fecha y hora'), rows)
    print('El estado Confirmada o Cancelada corresponde a la reserva, no a cada etapa.')


def my_reservations(user):
    require_customer(user)
    service = ReservationService()
    while True:
        show_header('HISTORIAL DE RESERVAS')
        records = service.list_reservations(user)
        if not records:
            print('No tienes reservas registradas.')
            pause_and_clean()
            return
        records = sorted(records, key=lambda record: record.get('status') != 'confirmed')
        print('\nMIS RESERVAS')
        _print_table(('Opción', 'Paquete', 'Salida', 'Personas', 'Total', 'Estado'), [
            (f'{number})', *_reservation_label(record))
            for number, record in enumerate(records, start=1)
        ])
        print('\nSeleccione una reserva para consultar su detalle y seguimiento.')
        print('0) Volver')
        try:
            answer = read_choice('Seleccione una opción: ', tuple(str(n) for n in range(len(records) + 1)))
            selected = None if answer == '0' else records[int(answer) - 1]
        except FormCancelled:
            return
        if selected is None:
            return

        def operation():
            reservation_id = selected['reservation_id']
            data = service.get_details(user, reservation_id)
            clean_screen()
            show_header('DETALLE DE MI RESERVA')
            print(f"\nPaquete: {selected.get('package_name', 'Paquete turístico')}")
            _show_customer_reservation_details(data)
            _display_tracking_changes(service.list_customer_tracking_changes(user, reservation_id))
            print('\n1) Ver historial de seguimiento de una etapa')
            print('0) Volver a mis reservas')
            option = read_choice('Seleccione una opción: ', ('0', '1'))
            if option == '0':
                return
            clean_screen()
            show_header('SEGUIMIENTO DE MIS PASAJEROS')
            passenger = _choose_record('PASAJEROS', data['passengers'], _passenger_label, ('Pasajero', 'Documento'))
            if passenger is None:
                return
            stages = [
                item for item in data['progress']
                if item['reservation_passenger_id'] == passenger['reservation_passenger_id']
            ]
            clean_screen()
            show_header('ETAPAS DEL PASAJERO')
            print(f"\nPasajero: {passenger['first_name']} {passenger['last_name']}")
            stage = _choose_record('ETAPAS DEL VIAJE', stages, _stage_label, ('Etapa', 'Estado', 'Inicio', 'Término'))
            if stage is None:
                return
            history = service.get_progress_history(user, reservation_id, stage['progress_id'])
            clean_screen()
            display_progress_history(history)

        run_action(operation)


def cancel_reservation(user):
    require_customer(user)

    def operation():
        show_header('CANCELACIÓN DE RESERVA')
        service = ReservationService()
        active = [
            item for item in service.list_reservations(user)
            if item['status'] == 'confirmed'
        ]
        if not active:
            print('\nNo tienes reservas confirmadas disponibles para cancelar.')
            return
        selected = _choose_record('RESERVAS CONFIRMADAS', active, _reservation_label, ('Paquete', 'Salida', 'Personas', 'Total', 'Estado'))
        if selected is None:
            return
        if read_confirmation('¿Confirmar cancelación? (S/N): '):
            service.cancel(user, selected['reservation_id'])
            print('Reserva cancelada y cupos restituidos.')
        else:
            print('La reserva se mantuvo sin cambios.')

    run_action(operation)


def customer_menu(user):
    require_customer(user)
    while True:
        require_customer(user)
        show_header(f'MENÚ CLIENTE | {user["first_name"]}')
        show_options(
            ('1', 'Consultar paquetes y reservar'), ('2', 'Historial y seguimiento'),
            ('3', 'Cancelar reserva'), ('0', 'Cerrar sesión'),
        )
        try:
            option = read_choice('Seleccione opción: ', ('0', '1', '2', '3'))
        except FormCancelled:
            print('Regresando al inicio.')
            return
        if option == '0':
            return
        actions = {'1': browse_and_book, '2': my_reservations, '3': cancel_reservation}
        actions[option](user)
