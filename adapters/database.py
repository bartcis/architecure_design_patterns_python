import json
from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from factories.records import (
    create_activity_records,
    create_log_records,
    create_notice_records,
    create_user_records,
)
from models.data import (
    ActivityLogged,
    ActivityRecord,
    LogRow,
    UserRecord,
    WeeklyGoalReached,
)

NoticeRecord = Union[ActivityLogged, WeeklyGoalReached]


class DatabaseAdapterError(Exception):
    pass


class DatabaseAdapter:
    _instance = None

    def __new__(cls) -> "DatabaseAdapter":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    @classmethod
    def get_instance(cls) -> "DatabaseAdapter":
        return cls()

    def read(self, path: str, default: Any = None) -> Any:
        try:
            file_path = Path(path)
            if not file_path.exists():
                return default
            with file_path.open("r", encoding="utf-8") as source:
                return json.loads(source.read())
        except Exception as err:
            print("database read failed", path, err)
            raise DatabaseAdapterError("could not read database") from err

    def read_json(self, path: str, default: Any = None) -> Any:
        return self.read(path, default)

    def write(self, path: str, value: Any) -> None:
        try:
            file_path = Path(path)
            file_path.parent.mkdir(parents=True, exist_ok=True)
            if is_dataclass(value):
                value = asdict(value)
            elif isinstance(value, list):
                value = [asdict(item) if is_dataclass(item) else item for item in value]
            with file_path.open("w", encoding="utf-8") as destination:
                json.dump(value, destination, indent=2)
        except Exception as err:
            print("database write failed", path, err)
            raise DatabaseAdapterError("could not write database") from err

    def write_json(self, path: str, value: Any) -> None:
        self.write(path, value)

    def get_activities(self) -> List[ActivityRecord]:
        return create_activity_records(self.read("data/activities.json", []))

    def save_activities(
        self,
        activities: List[Union[Dict[str, object], ActivityRecord]],
    ) -> None:
        self.write("data/activities.json", activities)

    def get_logs(self) -> List[LogRow]:
        return create_log_records(self.read("data/logs.json", []))

    def save_logs(
        self,
        logs: List[Union[Dict[str, object], LogRow]],
    ) -> None:
        self.write("data/logs.json", logs)

    def get_notices(self) -> List[NoticeRecord]:
        return create_notice_records(self.read("data/notices.json", []))

    def save_notices(
        self,
        notices: List[Union[Dict[str, object], NoticeRecord]],
    ) -> None:
        self.write("data/notices.json", notices)

    def get_user(self) -> Optional[UserRecord]:
        value = self.read("data/user.json", None)
        if value is None:
            return None
        return create_user_records(value)[0]

    def save_user(self, user: Union[UserRecord, Dict[str, object]]) -> None:
        self.write("data/user.json", user)
