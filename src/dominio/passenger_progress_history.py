from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal


@dataclass
class PassengerProgressHistory:
    history_id: int
    progress_id: int
    previous_status_id: int | None
    new_status_id: int
    changed_at: datetime
    responsible_user_id: int | None
    notes: str | None

