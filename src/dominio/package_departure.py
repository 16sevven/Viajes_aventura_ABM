from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal


@dataclass
class PackageDeparture:
    departure_id: int
    package_id: int
    trip_status_id: int
    start_date: date
    end_date: date
    available_slots: int
    price: Decimal

    def has_availability(self, people):
        return isinstance(people,int) and people>0 and self.available_slots>=people

    def update_slots(self, people):
        if not self.has_availability(people):
            raise ValueError('No hay cupos suficientes.')
        self.available_slots-=people

