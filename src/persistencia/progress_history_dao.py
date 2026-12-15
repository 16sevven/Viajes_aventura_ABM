from dominio import PassengerProgressHistory
from datetime import datetime

from dominio.passenger_progress_history import PassengerProgressHistory

from persistencia.base_dao import BaseDAO


class ProgressHistoryDAO(BaseDAO):
    model_class = PassengerProgressHistory
    table = 'passenger_progress_history'
    primary_key = 'history_id'
    columns = ('progress_id', 'previous_status_id', 'new_status_id', 'changed_at', 'responsible_user_id', 'notes')

    @classmethod
    def record(cls, db, progress_id, previous_status_id, new_status_id, responsible_user_id=None, notes=None, changed_at=None):
        moment = changed_at or datetime.now()
        if not isinstance(moment, datetime):
            moment = datetime.fromisoformat(str(moment))
        event = PassengerProgressHistory(
            0, progress_id, previous_status_id, new_status_id,
            moment, responsible_user_id, notes,
        )
        return cls.create_model(event, db)

    @classmethod
    def capture_existing_without_history(cls, db):
        records = db.all('''SELECT pr.progress_id, pr.trip_status_id, pr.responsible_user_id
            FROM passenger_progress pr
            WHERE NOT EXISTS (
                SELECT 1 FROM passenger_progress_history h WHERE h.progress_id=pr.progress_id
            )''')
        for record in records:
            cls.record(
                db, record['progress_id'], None, record['trip_status_id'],
                notes='Estado existente al activar el historial'
            )
        return len(records)

    @classmethod
    def list_customer_changes(cls, db, user_id, reservation_id=None):
        sql = '''SELECT h.history_id, r.reservation_id,
            rp.first_name AS passenger_first_name,
            rp.last_name AS passenger_last_name,
            ri.visit_order, ri.destination_name,
            old_status.name AS previous_status,
            new_status.name AS new_status,
            h.changed_at, h.notes
            FROM passenger_progress_history h
            JOIN passenger_progress progress ON progress.progress_id=h.progress_id
            JOIN reservation_passengers rp ON rp.reservation_passenger_id=progress.reservation_passenger_id
            JOIN reservations r ON r.reservation_id=rp.reservation_id
            JOIN reservation_itinerary ri ON ri.itinerary_id=progress.itinerary_id
            LEFT JOIN trip_status old_status ON old_status.trip_status_id=h.previous_status_id
            JOIN trip_status new_status ON new_status.trip_status_id=h.new_status_id
            WHERE r.user_id=? AND ri.reservation_id=r.reservation_id
              AND h.previous_status_id IS NOT NULL
              AND h.previous_status_id<>h.new_status_id'''
        params = [user_id]
        if reservation_id is not None:
            sql += ' AND r.reservation_id=?'
            params.append(reservation_id)
        sql += ' ORDER BY h.changed_at DESC, h.history_id DESC'
        return db.all(sql, tuple(params))

    @classmethod
    def list_for_progress(cls, db, progress_id):
        return db.all('''SELECT h.history_id, h.progress_id,
            previous_state.name AS previous_status, new_state.name AS new_status,
            h.changed_at, h.responsible_user_id,
            u.first_name AS responsible_first_name, u.last_name AS responsible_last_name,
            h.notes
            FROM passenger_progress_history h
            LEFT JOIN trip_status previous_state ON previous_state.trip_status_id=h.previous_status_id
            JOIN trip_status new_state ON new_state.trip_status_id=h.new_status_id
            LEFT JOIN users u ON u.user_id=h.responsible_user_id
            WHERE h.progress_id=? ORDER BY h.changed_at, h.history_id''', (progress_id,))
