import json
from dataclasses import asdict

from factories.records import (
    create_activity_records,
    create_log_records,
    create_notice_records,
)

ACTIVITIES_FILE = "data/activities.json"
LOGS_FILE = "data/logs.json"
NOTICES_FILE = "data/notices.json"
USER_FILE = "data/user.json"


class DatabaseAdapter:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    @classmethod
    def get_instance(cls):
        return cls()

    def get_activities(self):
        return create_activity_records(self._read_json_file(ACTIVITIES_FILE, []))

    def update_activities(self, activities):
        existing_activities = self.get_activities()
        existing_activities.extend(activities)
        self._write_json_file(
            ACTIVITIES_FILE,
            [asdict(activity) for activity in existing_activities],
        )

    def get_logs(self):
        return create_log_records(self._read_json_file(LOGS_FILE, []))

    def update_logs(self, logs):
        self._write_json_file(LOGS_FILE, [asdict(log) for log in logs])

    def get_notices(self):
        return create_notice_records(self._read_json_file(NOTICES_FILE, []))

    def update_notices(self, notices):
        self._write_json_file(NOTICES_FILE, [asdict(notice) for notice in notices])

    def get_user(self):
        return self._read_json_file(USER_FILE, None)

    def update_user(self, user):
        self._write_json_file(USER_FILE, asdict(user))

    def _read_json_file(self, file_path, default):
        try:
            with open(file_path, "r") as file:
                return json.load(file)
        except FileNotFoundError as err:
            print("could not read", file_path, err)
            return default

    def _write_json_file(self, file_path, data):
        with open(file_path, "w") as file:
            json.dump(data, file, indent=4)
