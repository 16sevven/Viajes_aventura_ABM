from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal


@dataclass
class PackageDestination:
    package_id: int
    destination_id: int
    transport_type_id: int
    visit_order: int

    def show_data(self):
        return f'{self.package_id} | {self.visit_order} | {self.destination_id} | {self.transport_type_id}'

