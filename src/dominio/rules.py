from complementos.validation import (
    validate_amount as validate_money,
    validate_date_range,
    validate_identifier,
    validate_text,
)


def positive_integer(value, label):
    return validate_identifier(value, label)


def validate_amount(value, label, positivo=False):
    return validate_money(value, label, positive=positivo)


def parse_date(value, label):
    from complementos.validation import parse_date as parse
    return parse(value, label)
