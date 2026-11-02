import calendar
from datetime import date, timedelta

from app.models.enums import RecurrenceFrequency


def next_occurrence(
    current: date,
    *,
    start_date: date,
    frequency: RecurrenceFrequency,
    interval_count: int,
) -> date:
    if frequency == RecurrenceFrequency.DAILY:
        return current + timedelta(days=interval_count)
    if frequency == RecurrenceFrequency.WEEKLY:
        return current + timedelta(weeks=interval_count)
    if frequency == RecurrenceFrequency.MONTHLY:
        month_index = current.year * 12 + current.month - 1 + interval_count
        year, month_zero = divmod(month_index, 12)
        month = month_zero + 1
        day = min(start_date.day, calendar.monthrange(year, month)[1])
        return date(year, month, day)

    year = current.year + interval_count
    day = min(start_date.day, calendar.monthrange(year, start_date.month)[1])
    return date(year, start_date.month, day)
