
from abc import ABC, abstractmethod
from typing import List, Union

from factories.records import create_activity_logged, create_weekly_goal_reached
from models.data import ActivityLogged, LogRow, WeeklyGoalReached


GoalNotice = Union[ActivityLogged, WeeklyGoalReached]


class WeeklyGoalState(ABC):
    @abstractmethod
    def handle(
        self,
        entry: LogRow,
        calories: int,
        weekly_total_calories: int,
    ) -> List[GoalNotice]:
        raise NotImplementedError


def _activity_notice(entry: LogRow, calories: int) -> ActivityLogged:
    return create_activity_logged(
        {
            "event": "activity_logged",
            "type": entry.type,
            "minutes": entry.minutes,
            "calories": calories,
            "at": entry.logged_at,
        }
    )


class GoalReachedState(WeeklyGoalState):
    def handle(
        self,
        entry: LogRow,
        calories: int,
        weekly_total_calories: int,
    ) -> List[GoalNotice]:
        return [
            _activity_notice(entry, calories),
            create_weekly_goal_reached(weekly_total_calories, entry.logged_at),
        ]


class GoalNotReachedState(WeeklyGoalState):
    def handle(
        self,
        entry: LogRow,
        calories: int,
        weekly_total_calories: int,
    ) -> List[GoalNotice]:
        return [
            _activity_notice(entry, calories),
        ]
