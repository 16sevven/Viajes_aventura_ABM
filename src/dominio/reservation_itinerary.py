from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal


@dataclass
class ReservationItinerary:
    itinerary_id: int
    reservation_id: int
    visit_order: int
    destination_name: str
    transport_name: str
    agreed_cost: Decimal

    def show_data(self):
        return f'{self.visit_order} | {self.destination_name} | {self.transport_name} | {self.agreed_cost}'

