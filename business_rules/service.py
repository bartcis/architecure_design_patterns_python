from datetime import datetime

from business_rules.commands import LogSessionCommand, UndoLastSessionCommand
from business_rules.strategies import (
    DayStrategy,
    MonthStrategy,
    PeriodWindow,
    WeekStrategy,
)
from business_rules.states import GoalNotReachedState, GoalReachedState
from factories.records import create_calories_log
from models.const import LIFESTYLE_ACTIVITY
from models.enums import ActivityLevel, Gender, Period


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
            strategy = self._get_period_strategy(period)
        except (TypeError, ValueError):
            return None

        return strategy.get_window(datetime.now())

    def _get_period_strategy(self, period):
        return {
            Period.DAY: DayStrategy(),
            Period.WEEK: WeekStrategy(),
            Period.MONTH: MonthStrategy(),
        }[Period(period)]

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

    def scale_calories(self, total, period):
        return self._get_period_strategy(period).scale_calories(total)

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
        state = (
            GoalReachedState()
            if weekly_calories >= 500
            else GoalNotReachedState()
        )
        return state.handle(entry, calories, weekly_calories)

    def log_session(self, activity, minutes, activities, logs):
        command = LogSessionCommand(self)
        return command.execute(activity, minutes, activities, logs)

    def undo_last(self, logs):
        command = UndoLastSessionCommand(self)
        return command.execute(logs)

