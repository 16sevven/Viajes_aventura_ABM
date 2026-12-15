from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal


@dataclass
class ReservationPassenger:
    reservation_passenger_id: int
    reservation_id: int
    first_name: str
    last_name: str
    document_number: str
    document_type: str | None = None

    def show_data(self):
        return f'{self.reservation_passenger_id} | {self.first_name} {self.last_name} | {self.document_number}'

