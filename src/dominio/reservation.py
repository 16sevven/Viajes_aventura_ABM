from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal


@dataclass
class Reservation:
    reservation_id: int
    user_id: int
    departure_id: int
    reservation_date: date
    number_of_people: int
    total_amount: Decimal
    status: str

    def show_data(self):
        return f'{self.reservation_id} | Salida {self.departure_id} | {self.number_of_people} | {self.total_amount}'

    def confirm(self):
        self.status = 'confirmed'

