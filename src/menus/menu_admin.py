from textwrap import fill

from complementos.plugins import clean_screen
from complementos.validation import (
    MAX_AMOUNT,
    MAX_SLOTS,
    MAX_STOPS,
    MAX_COUNTRY_LENGTH,
    MAX_DESTINATION_LENGTH,
    MAX_PACKAGE_LENGTH,
    MAX_DESCRIPTION_LENGTH,
    FormCancelled,
    catalog_name_key,
    read_amount,
    read_choice,
    read_confirmation,
    read_date,
    read_end_date,
    read_identifier,
    read_integer,
    read_query_date,
    read_text,
)
from menus.common import (
    choose_trip_status,
    display_countries_table,
    display_departures_table,
    display_destinations_table,
    display_itinerary_table,
    display_packages_table,
    display_passengers_table,
    display_passenger_report_table,
    display_progress_history,
    display_progress_table,
    display_reservation_details,
    display_reservations_table,
    display_transports_table,
    format_money,
    run_action,
    show_header,
    show_options,
)
from servicios.authentication import require_admin
from servicios.catalog import CatalogService
from servicios.packages import PackageService
from servicios.reservations import ReservationService


def manage_destinations(admin):
    catalog = CatalogService()

    def show_menu():
        show_header('GESTIÓN DE DESTINOS')
        show_options(
            ('1', 'Registrar destino'), ('2', 'Modificar destino'), ('3', 'Desactivar destino'),
            ('4', 'Consultar destinos'), ('5', 'Agregar país'), ('0', 'Volver al panel administrador'),
        )

    def operation(option):
        if option in ('1', '2'):
            destination_id = None
            if option == '2':
                clean_screen()
                show_header('MODIFICAR DESTINO | SELECCIÓN')
                destinations = catalog.list_destinations()
                display_destinations_table(destinations)
                if not destinations:
                    return
                print()
                destination_id = read_identifier('ID del destino a modificar: ', destinations, 'destination_id')
                selected_dest = next(d for d in destinations if d['destination_id'] == destination_id)
                clean_screen()
                show_header(f'MODIFICAR DESTINO #{destination_id}')
                print(
                    f"Destino actual : {selected_dest['name']} ({selected_dest['country']})\n"
                    f"Costo actual   : {format_money(selected_dest['base_cost'])}"
                )
                print(fill(
                    f"Descripción    : {selected_dest.get('description') or '-'}",
                    width=100, subsequent_indent=' ' * len('Descripción    : '),
                    break_long_words=False,
                ))
            else:
                clean_screen()
                show_header('REGISTRAR DESTINO')
            print('\nPASO 1: DATOS DEL DESTINO')
            name = read_text('Nombre del destino: ', 'Destino', MAX_DESTINATION_LENGTH)
            countries = catalog.list_countries()
            display_countries_table(countries)
            if not countries:
                raise ValueError('No hay países registrados.')
            country_id = read_identifier('ID del país: ', countries, 'country_id')
            country_name = next(item['name'] for item in countries if item['country_id'] == country_id)
            names_in_country = {
                catalog_name_key(item['name']) for item in catalog.list_destinations()
                if catalog_name_key(item['country']) == catalog_name_key(country_name)
                and item['destination_id'] != destination_id
            }
            while catalog_name_key(name) in names_in_country:
                print('Ya existe ese destino en el país seleccionado. Ingrese otro nombre o escriba CANCELAR.')
                name = read_text('Nombre del destino: ', 'Destino', MAX_DESTINATION_LENGTH)
            print('\nPASO 2: COSTO Y DESCRIPCIÓN')
            cost = read_amount('Costo base: ', 'Costo base')
            description = read_text('Descripción (opcional): ', 'Descripción', MAX_DESCRIPTION_LENGTH, kind='description', optional=True)
            if option == '1':
                if not read_confirmation('¿Confirmar registro del destino? (S/N): '):
                    print('Registro cancelado sin guardar datos.')
                    return
                new_id = catalog.add_destination(admin, name, country_id, cost, description)
                print(f'\nDestino #{new_id} registrado correctamente.')
            else:
                if read_confirmation('\n¿Confirmar actualización del destino? (S/N): '):
                    catalog.update_destination(admin, destination_id, name, country_id, cost, description)
                    print('Destino actualizado correctamente.')
                else:
                    print('Operación cancelada sin guardar cambios.')
        elif option == '3':
            clean_screen()
            show_header('DESACTIVAR DESTINO')
            destinations = catalog.list_destinations(active_only=True)
            display_destinations_table(destinations)
            if not destinations:
                return
            print()
            destination_id = read_identifier('ID del destino a desactivar: ', destinations, 'destination_id')
            if read_confirmation('¿Confirmar desactivación? (S/N): '):
                catalog.deactivate_destination(admin, destination_id)
                print('Destino desactivado. El historial no se elimina.')
        elif option == '4':
            clean_screen()
            show_header('CATÁLOGO DE DESTINOS')
            display_destinations_table(catalog.list_destinations())
        else:
            clean_screen()
            show_header('REGISTRAR PAÍS')
            display_countries_table(catalog.list_countries())
            print()
            existing = {catalog_name_key(country['name']) for country in catalog.list_countries()}
            while True:
                name = read_text('Nuevo país: ', 'País', MAX_COUNTRY_LENGTH)
                if catalog_name_key(name) not in existing:
                    break
                print('El país ya existe. Ingrese un nombre diferente o escriba CANCELAR.')
            if not read_confirmation('¿Confirmar registro del país? (S/N): '):
                print('Registro cancelado sin guardar datos.')
                return
            country_id = catalog.add_country(admin, name)
            print(f'País #{country_id} registrado correctamente.')

    while True:
        show_menu()
        try:
            option = read_choice('Seleccione una opción: ', ('0', '1', '2', '3', '4', '5'))
        except FormCancelled:
            return
        if option == '0':
            return
        run_action(lambda: operation(option))


def prepare_package(admin):
    catalog = CatalogService()
    packages = PackageService()

    def operation():
        show_header('PREPARACIÓN DE PAQUETE | PÁGINA 1/3')
        name = read_text('Nombre del paquete: ', 'Nombre del paquete', MAX_PACKAGE_LENGTH)
        base = read_amount('Precio base: ', 'Precio base')
        print('Página 1 validada.')
        clean_screen()
        show_header('PREPARACIÓN DE PAQUETE | PÁGINA 2/3')
        destinations = catalog.list_destinations(active_only=True)
        transports = catalog.list_transports()
        display_destinations_table(destinations)
        display_transports_table(transports)
        maximum = min(MAX_STOPS, len(destinations))
        if maximum < 2 or not transports:
            raise ValueError('Se necesitan al menos dos destinos activos y un transporte registrado.')
        print()
        count = read_integer('Cantidad de destinos (mínimo 2): ', 'Cantidad de destinos', 2, maximum)
        stops = []
        seen = set()
        for order in range(1, count + 1):
            print(f'\nOrden de visita {order}:')
            while True:
                destination_id = read_identifier('ID del destino: ', destinations, 'destination_id')
                if destination_id not in seen:
                    break
                print('Ese destino ya fue seleccionado. Ingrese otro.')
            transport_id = read_identifier('ID de transporte: ', transports, 'transport_type_id')
            stops.append((destination_id, transport_id))
            seen.add(destination_id)
        estimated = packages.validate_stops(stops)
        print(f'Costo estimado de destinos: {format_money(estimated)}')
        clean_screen()
        show_header('PREPARACIÓN DE PAQUETE | PÁGINA 3/3')
        start = read_date('Fecha de inicio (AAAA-MM-DD): ', 'Fecha de inicio')
        end = read_end_date('Fecha de término (AAAA-MM-DD): ', start)
        slots = read_integer('Cupos de la salida: ', 'Cupos', 1, MAX_SLOTS)
        price = read_amount('Precio por persona (vacío = cálculo automático): ', 'Precio por persona', optional=True)
        if price is None and base + estimated > MAX_AMOUNT:
            raise ValueError('El precio calculado supera el máximo permitido por la base de datos.')
        print('Las tres páginas fueron validadas correctamente.')
        if not read_confirmation('¿Guardar paquete y salida? (S/N): '):
            print('Operación cancelada sin guardar datos.')
            return
        package_id, departure_id = packages.create_package(admin, name, base, stops, start, end, slots, price)
        print(f'Paquete #{package_id} y salida #{departure_id} guardados.')

    run_action(operation)


def manage_packages(admin):
    packages = PackageService()

    def show_menu():
        show_header('PAQUETES Y SALIDAS')
        show_options(
            ('1', 'Listar paquetes'), ('2', 'Consultar itinerario'), ('3', 'Listar salidas'),
            ('4', 'Agregar salida a paquete'), ('5', 'Desactivar paquete'),
            ('6', 'Cambiar estado de salida'), ('0', 'Volver al panel administrador'),
        )

    def operation(option):
        if option == '1':
            clean_screen()
            show_header('LISTADO DE PAQUETES')
            display_packages_table(packages.list_packages())
        elif option == '2':
            clean_screen()
            show_header('CONSULTAR ITINERARIO')
            rows = packages.list_packages()
            display_packages_table(rows)
            package_id = read_identifier('ID del paquete: ', rows, 'package_id')
            clean_screen()
            show_header(f'ITINERARIO | PAQUETE #{package_id}')
            display_itinerary_table(packages.get_itinerary(package_id))
        elif option == '3':
            clean_screen()
            show_header('LISTADO DE SALIDAS')
            display_departures_table(packages.list_departures())
        elif option == '4':
            clean_screen()
            show_header('AGREGAR SALIDA A PAQUETE')
            rows = packages.list_packages(active_only=True)
            display_packages_table(rows)
            package_id = read_identifier('ID del paquete: ', rows, 'package_id')
            start = read_date('Fecha de inicio (AAAA-MM-DD): ', 'Fecha de inicio')
            end = read_end_date('Fecha de término (AAAA-MM-DD): ', start)
            slots = read_integer('Cupos: ', 'Cupos', 1, MAX_SLOTS)
            price = read_amount('Precio por persona (vacío = cálculo automático): ', 'Precio por persona', optional=True)
            if not read_confirmation('¿Confirmar creación de la salida? (S/N): '):
                print('Operación cancelada sin guardar datos.')
                return
            departure_id = packages.create_departure(admin, package_id, start, end, slots, price)
            print(f'Salida creada: #{departure_id}')
        elif option == '5':
            clean_screen()
            show_header('DESACTIVAR PAQUETE')
            rows = packages.list_packages(active_only=True)
            display_packages_table(rows)
            package_id = read_identifier('ID del paquete: ', rows, 'package_id')
            if read_confirmation('¿Confirmar desactivación? (S/N): '):
                packages.deactivate_package(admin, package_id)
                print('Paquete desactivado.')
        else:
            clean_screen()
            show_header('CAMBIAR ESTADO DE SALIDA')
            rows = packages.list_departures()
            display_departures_table(rows)
            departure_id = read_identifier('ID de salida: ', rows, 'departure_id')
            status = choose_trip_status()
            if not read_confirmation('¿Confirmar cambio de estado de la salida? (S/N): '):
                print('Operación cancelada sin guardar cambios.')
                return
            packages.update_departure_status(admin, departure_id, status)
            print('Estado actualizado.')

    while True:
        show_menu()
        try:
            option = read_choice('Opción: ', ('0', '1', '2', '3', '4', '5', '6'))
        except FormCancelled:
            return
        if option == '0':
            return
        run_action(lambda: operation(option))


def manage_reservations(admin):
    reservations = ReservationService()

    def show_menu():
        show_header('RESERVAS Y SEGUIMIENTO')
        show_options(
            ('1', 'Listar reservas'), ('2', 'Ver detalle, pasajeros y progreso'),
            ('3', 'Actualizar progreso del pasajero'), ('4', 'Cancelar reserva'),
            ('5', 'Consultar pasajeros con filtros'), ('6', 'Consultar historial de seguimiento'),
            ('0', 'Volver al panel administrador'),
        )

    def operation(option):
        if option == '5':
            clean_screen()
            show_header('CONSULTA DE PASAJEROS')
            print('Seleccione un paquete o deje el ID vacío para incluirlos todos.')
            packages = PackageService().list_packages()
            display_packages_table(packages)
            package_id = read_identifier('ID del paquete (vacío = todos): ', packages, 'package_id', optional=True)
            print('\nFILTROS DE FECHA DE SALIDA (opcionales)')
            start = read_query_date('Fecha desde (AAAA-MM-DD, opcional): ', 'Fecha desde')
            end = read_query_date('Fecha hasta (AAAA-MM-DD, opcional): ', 'Fecha hasta', start=start)
            print('\nESTADO DEL PASAJERO')
            print('1. Todos los estados')
            print('2. Planificado')
            print('3. En progreso')
            print('4. Completado')
            print('5. Cancelado')
            states = {'1': None, '2': 'Planned', '3': 'In Progress', '4': 'Completed', '5': 'Cancelled'}
            status = states[read_choice('Estado del pasajero: ', states)]
            results = reservations.get_passengers_by_filters(admin, package_id, start, end, status)
            clean_screen()
            show_header('RESULTADOS DE PASAJEROS')
            chosen_package = next((item['name'] for item in packages if item['package_id'] == package_id), 'Todos')
            chosen_status = {None: 'Todos', 'Planned': 'Planificado', 'In Progress': 'En progreso',
                             'Completed': 'Completado', 'Cancelled': 'Cancelado'}[status]
            print(f'Paquete: {chosen_package}')
            print(f'Período de salida: {start or "Sin límite"} a {end or "Sin límite"}')
            print(f'Estado: {chosen_status} | Pasajeros encontrados: {len(results)}')
            display_passenger_report_table(results)
            return
        records = reservations.list_reservations(admin, all_records=True)
        if option == '1':
            clean_screen()
            show_header('LISTADO DE RESERVAS')
            display_reservations_table(records)
            return
        clean_screen()
        show_header('SELECCIONAR RESERVA')
        display_reservations_table(records)
        if not records:
            return
        reservation_id = read_identifier('ID de reserva: ', records, 'reservation_id')
        if option == '2':
            data = reservations.get_details(admin, reservation_id)
            clean_screen()
            show_header(f'DETALLE DE RESERVA #{reservation_id}')
            display_reservation_details(data)
        elif option == '3':
            data = reservations.get_details(admin, reservation_id)
            clean_screen()
            show_header(f'ACTUALIZAR PROGRESO | RESERVA #{reservation_id}')
            print('Seleccione primero el pasajero de la reserva.')
            display_passengers_table(data['passengers'])
            passenger_id = read_identifier('ID del pasajero: ', data['passengers'], 'reservation_passenger_id')
            stages = [item for item in data['progress'] if item['reservation_passenger_id'] == passenger_id]
            if not stages:
                print('El pasajero seleccionado no tiene etapas de seguimiento.')
                return
            selected_passenger = next(item for item in data['passengers']
                                      if item['reservation_passenger_id'] == passenger_id)
            clean_screen()
            show_header(f'ETAPAS DEL PASAJERO #{passenger_id}')
            print(f'Pasajero: {selected_passenger["first_name"]} {selected_passenger["last_name"]}')
            print()
            display_progress_table(stages, show_passenger=False)
            progress_id = read_identifier('ID del avance de la etapa: ', stages, 'progress_id')
            status = choose_trip_status()
            notes = read_text('Observación (opcional): ', 'Observación', MAX_DESCRIPTION_LENGTH, kind='description', optional=True)
            if read_confirmation('¿Confirmar actualización? (S/N): '):
                changed = reservations.update_progress(admin, progress_id, status, notes)
                if changed:
                    print('Progreso actualizado y cambio guardado en el historial.')
                else:
                    print('El estado ya era el seleccionado. No se agregó un cambio duplicado.')
        elif option == '6':
            data = reservations.get_details(admin, reservation_id)
            clean_screen()
            show_header(f'HISTORIAL DE SEGUIMIENTO | RESERVA #{reservation_id}')
            display_passengers_table(data['passengers'])
            passenger_id = read_identifier('ID del pasajero: ', data['passengers'], 'reservation_passenger_id')
            stages = [item for item in data['progress'] if item['reservation_passenger_id'] == passenger_id]
            selected_passenger = next(item for item in data['passengers']
                                      if item['reservation_passenger_id'] == passenger_id)
            clean_screen()
            show_header(f'ETAPAS DEL PASAJERO #{passenger_id}')
            print(f'Pasajero: {selected_passenger["first_name"]} {selected_passenger["last_name"]}')
            print()
            display_progress_table(stages, show_passenger=False)
            progress_id = read_identifier('ID del avance de la etapa: ', stages, 'progress_id')
            history = reservations.get_progress_history(admin, reservation_id, progress_id)
            clean_screen()
            display_progress_history(history, detailed=True)
        else:
            if read_confirmation('¿Confirmar cancelación? (S/N): '):
                reservations.cancel(admin, reservation_id)
                print('Reserva cancelada. Los cupos se restituyeron.')

    while True:
        show_menu()
        try:
            option = read_choice('Opción: ', ('0', '1', '2', '3', '4', '5', '6'))
        except FormCancelled:
            return
        if option == '0':
            return
        run_action(lambda: operation(option))


def admin_menu(user):
    require_admin(user)
    while True:
        require_admin(user)
        show_header(f'PANEL ADMINISTRADOR | {user["first_name"]}')
        show_options(
            ('1', 'Gestionar destinos y países'), ('2', 'Preparar paquete'),
            ('3', 'Consultar paquetes y administrar salidas'),
            ('4', 'Gestionar reservas y seguimiento'), ('0', 'Cerrar sesión'),
        )
        try:
            option = read_choice('Seleccione una opción: ', ('0', '1', '2', '3', '4'))
        except FormCancelled:
            print('Regresando al inicio.')
            return
        if option == '0':
            return
        actions = {'1': manage_destinations, '2': prepare_package, '3': manage_packages, '4': manage_reservations}
        actions[option](user)
