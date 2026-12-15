from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal


@dataclass
class PassengerProgress:
    progress_id: int
    reservation_passenger_id: int
    itinerary_id: int
    trip_status_id: int
    started_at: date | None
    completed_at: date | None
    responsible_user_id: int | None

    def mark_started(self):
        self.started_at = self.started_at or date.today()

    def mark_completed(self):
        self.mark_started()
        self.completed_at = date.today()

