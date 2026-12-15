from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal


@dataclass
class TripStatus:
    trip_status_id: int
    name: str
    description: str | None

    def show_data(self):
        return f'{self.trip_status_id} | {self.name}'

