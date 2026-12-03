"""AIRAC cycle dates: a new cycle every 28 days from a known effective date."""
from datetime import date, timedelta

ANCHOR = date(2026, 11, 26)  # a known AIRAC effective date
CYCLE = timedelta(days=28)


def effective(on: date) -> date:
    """AIRAC effective date in force on the given day."""
    n = (on - ANCHOR).days // 28
    return ANCHOR + n * CYCLE


def next_cycle(on: date) -> date:
    return effective(on) + CYCLE


def is_airac_date(d: date) -> bool:
    return (d - ANCHOR).days % 28 == 0
