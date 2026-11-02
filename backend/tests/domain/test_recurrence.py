from datetime import date

from app.domain.recurrence import next_occurrence
from app.models.enums import RecurrenceFrequency


def test_monthly_recurrence_keeps_anchor_day_after_short_month() -> None:
    start = date(2026, 1, 31)
    february = next_occurrence(
        start,
        start_date=start,
        frequency=RecurrenceFrequency.MONTHLY,
        interval_count=1,
    )
    march = next_occurrence(
        february,
        start_date=start,
        frequency=RecurrenceFrequency.MONTHLY,
        interval_count=1,
    )

    assert february == date(2026, 2, 28)
    assert march == date(2026, 3, 31)


def test_yearly_recurrence_clamps_leap_day() -> None:
    start = date(2024, 2, 29)

    assert next_occurrence(
        start,
        start_date=start,
        frequency=RecurrenceFrequency.YEARLY,
        interval_count=1,
    ) == date(2025, 2, 28)
