from datetime import date

from airmap.airac import effective, is_airac_date, next_cycle


def test_effective():
    assert effective(date(2026, 12, 3)) == date(2026, 11, 26)
    assert effective(date(2026, 11, 26)) == date(2026, 11, 26)
    assert effective(date(2026, 11, 25)) == date(2026, 10, 29)
    assert effective(date(2026, 12, 24)) == date(2026, 12, 24)
    assert next_cycle(date(2026, 12, 3)) == date(2026, 12, 24)


def test_known_dates():
    # Dates seen on the NATS index and in cached file names.
    for d in (date(2026, 9, 3), date(2026, 10, 29), date(2026, 11, 26), date(2026, 12, 24)):
        assert is_airac_date(d)
