from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal


@dataclass
class Package:
    package_id: int
    name: str
    base_price: Decimal
    is_active: bool

    def show_data(self):
        return f'{self.package_id} | {self.name} | {self.base_price}'

    def validate_itinerary(self, stops=None):
        if stops is None:
            return False
        stops = list(stops)
        return len(stops) >= 2 and len(set(stops)) == len(stops)

