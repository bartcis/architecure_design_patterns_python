from dataclasses import dataclass
from datetime import datetime, timedelta

from factories.records import (
    create_activity_logged,
    create_calories_log,
    create_log_row,
    create_weekly_goal_reached,
)
from models.const import LIFESTYLE_ACTIVITY
from models.enums import ActivityLevel, Gender, Period


@dataclass
class PeriodWindow:
    start: datetime
    end: datetime


class BusinessRulesService:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    @classmethod
    def get_instance(cls):
        return cls()

    def resolve_period_window(self, period):
        try:
            period = Period(period)
        except (TypeError, ValueError):
            return None

        end = datetime.now()
        if period == Period.DAY:
            start = end - timedelta(days=1)
        elif period == Period.WEEK:
            start = end - timedelta(days=7)
        else:
            start = end - timedelta(days=30)
        return PeriodWindow(start=start, end=end)

    def sum_burned_calories(self, activities, logs, start, end):
        total = 0
        matched = []
        for log in logs:
            logged_at = datetime.strptime(log.logged_at, "%Y-%m-%dT%H:%M:%S")
            if not start <= logged_at <= end:
                continue

            activity = next(
                (activity for activity in activities if activity.name == log.type),
                None,
            )
            if activity is None:
                continue

            calories = self.calculate_calories(
                activity.calories_per_60_min,
                log.minutes,
            )
            total += calories
            matched.append(create_calories_log(log, calories))
        return total, matched

    def scale_weekly_calories(self, total, period):
        period = Period(period)
        if period == Period.DAY:
            return total * 7
        if period == Period.WEEK:
            return total
        return int(round(total * 7 / 30))

    def calculate_calories(self, calories_per_60_min, minutes):
        return int(round(calories_per_60_min * minutes / 60))

    def choose_lifestyle(self, weekly_calories, gender):
        gender = Gender(gender)
        level = ActivityLevel.NOT_ACTIVE
        for candidate in (
            ActivityLevel.NOT_ACTIVE,
            ActivityLevel.LITTLE_ACTIVITY,
            ActivityLevel.MODERATE,
            ActivityLevel.ACTIVE,
            ActivityLevel.VERY_ACTIVE,
        ):
            band = LIFESTYLE_ACTIVITY[candidate][gender]
            if weekly_calories >= band["min_calories_per_week"]:
                level = candidate
        return level

    def build_notices(self, entry, calories, weekly_calories):
        notices = [
            create_activity_logged(
                {
                    "event": "activity_logged",
                    "type": entry.type,
                    "minutes": entry.minutes,
                    "calories": calories,
                    "at": entry.logged_at,
                }
            )
        ]
        if weekly_calories >= 500:
            notices.append(
                create_weekly_goal_reached(weekly_calories, entry.logged_at)
            )
        return notices

    def log_session(self, activity, minutes, activities, logs):
        logged_at = datetime.now().replace(microsecond=0)
        entry = create_log_row(
            activity.name,
            minutes,
            logged_at.strftime("%Y-%m-%dT%H:%M:%S"),
        )
        calories = self.calculate_calories(activity.calories_per_60_min, minutes)

        logs_with_entry = [*logs, entry]
        weekly_calories, _ = self.sum_burned_calories(
            activities=activities,
            logs=logs_with_entry,
            start=logged_at - timedelta(days=7),
            end=logged_at,
        )
        return entry, calories, weekly_calories

    def undo_last(self, logs):
        if not logs:
            return None
        return logs.pop()

