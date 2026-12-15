from dataclasses import fields
from datetime import date, datetime
from decimal import Decimal
from types import UnionType
from typing import get_args, get_origin, get_type_hints


def record_to_entity(model_class, record):
    if record is None:
        return None
    field_types = get_type_hints(model_class)
    values = {}
    for field in fields(model_class):
        name = field.name
        if name not in record:
            raise ValueError(f'Falta el campo {name} para {model_class.__name__}.')
        value = record[name]
        expected = field_types[name]
        types = get_args(expected) if get_origin(expected) in (UnionType,) else (expected,)
        if value is not None:
            if Decimal in types:
                value = Decimal(str(value))
            elif datetime in types:
                value = value if isinstance(value, datetime) else datetime.fromisoformat(str(value))
            elif date in types:
                value = value if isinstance(value, date) else date.fromisoformat(str(value)[:10])
            elif bool in types:
                value = bool(value)
        values[name] = value
    return model_class(**values)


def entity_to_record(entity, allowed_columns):
    values = {}
    for field in fields(entity):
        if field.name not in allowed_columns:
            continue
        value = getattr(entity, field.name)
        if isinstance(value, datetime):
            value = value.strftime('%Y-%m-%d %H:%M:%S.%f')
        elif isinstance(value, date):
            value = value.isoformat()
        elif isinstance(value, Decimal):
            value = str(value)
        elif isinstance(value, bool):
            value = int(value)
        values[field.name] = value
    return values
