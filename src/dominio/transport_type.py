from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal


@dataclass
class TransportType:
    transport_type_id: int
    name: str
    description: str | None

    def show_data(self):
        return f'{self.transport_type_id} | {self.name}'

