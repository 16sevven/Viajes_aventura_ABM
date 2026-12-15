from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal


@dataclass
class Destination:
    destination_id: int
    name: str
    country_id: int
    description: str | None
    base_cost: Decimal
    is_active: bool

    def show_data(self):
        return f'{self.destination_id} | {self.name} | {self.base_cost} | {"Active" if self.is_active else "Inactive"}'

    def retire(self):
        self.is_active = False

