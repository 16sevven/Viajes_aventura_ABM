from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal


@dataclass
class Country:
    country_id: int
    name: str

    def show_data(self):
        return f'{self.country_id} | {self.name}'

