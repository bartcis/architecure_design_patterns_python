from adapters.database import DatabaseAdapter
from adapters.macros import MacrosServiceAdapter


class DataTargetsFacade:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance.macros_service_adapter = MacrosServiceAdapter.get_instance()
            cls._instance.database_adapter = DatabaseAdapter.get_instance()
        return cls._instance

    @classmethod
    def get_instance(cls):
        return cls()

    def get_targets(self, age, gender, weight_kg, height_cm, activity_level, goal):
        return self.macros_service_adapter.get_targets(
            age, gender, weight_kg, height_cm, activity_level, goal
        )

    def get_user(self):
        return self.database_adapter.get_user()

    def update_user(self, user):
        self.database_adapter.update_user(user)

    def get_activities(self):
        return self.database_adapter.get_activities()

    def update_activities(self, activities):
        self.database_adapter.update_activities(activities)

    def get_logs(self):
        return self.database_adapter.get_logs()

    def update_logs(self, logs):
        self.database_adapter.update_logs(logs)

    def get_notices(self):
        return self.database_adapter.get_notices()

    def update_notices(self, notices):
        self.database_adapter.update_notices(notices)
