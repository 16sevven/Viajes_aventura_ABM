import os
import sys


def clean_screen():
    if sys.stdout.isatty():
        os.system('cls' if os.name == 'nt' else 'clear')


def pause_and_clean():
    while True:
        try:
            value = input('\nPresione Enter o escriba CANCELAR para volver...')
        except KeyboardInterrupt:
            break
        if not value.strip() or value.strip().casefold() == 'cancelar':
            break
        print('Presione Enter o escriba CANCELAR para volver al menú.')
    clean_screen()
