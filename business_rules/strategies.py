from dataclasses import dataclass
from datetime import datetime, timedelta

from models.enums import Period


@dataclass
class PeriodWindow:
    start: datetime
    end: datetime
    type: Period


class DayStrategy:
    def get_window(self, now: datetime) -> PeriodWindow:
        start = now - timedelta(days=1)
        return PeriodWindow(start=start, end=now, type=Period.DAY)

    def scale_calories(self, total: int) -> int:
        return total * 7


class WeekStrategy:
    def get_window(self, now: datetime) -> PeriodWindow:
        start = now - timedelta(days=7)
        return PeriodWindow(start=start, end=now, type=Period.WEEK)

    def scale_calories(self, total: int) -> int:
        return total


class MonthStrategy:
    def get_window(self, now: datetime) -> PeriodWindow:
        start = now - timedelta(days=30)
        return PeriodWindow(start=start, end=now, type=Period.MONTH)

    def scale_calories(self, total: int) -> int:
        return int(round(total * 7 / 30))