import unittest
from unittest.mock import Mock, patch

from facades.data_targets import DataTargetsFacade


class DataTargetsFacadeTest(unittest.TestCase):
    def test_delegates_to_all_adapter_operations(self):
        facade = DataTargetsFacade.get_instance()
        macros_adapter = Mock()
        database_adapter = Mock()

        with patch.object(
            facade, "macros_service_adapter", macros_adapter
        ), patch.object(
            facade, "database_adapter", database_adapter
        ):
            target_args = (30, "female", 65, 170, "active", "maintain")
            targets = facade.get_targets(*target_args)
            self.assertIs(targets, macros_adapter.get_targets.return_value)
            macros_adapter.get_targets.assert_called_once_with(*target_args)

            user = {"age": 30}
            self.assertIs(facade.get_user(), database_adapter.get_user.return_value)
            facade.update_user(user)
            database_adapter.update_user.assert_called_once_with(user)

            activities = [{"name": "running"}]
            self.assertIs(
                facade.get_activities(),
                database_adapter.get_activities.return_value,
            )
            facade.update_activities(activities)
            database_adapter.update_activities.assert_called_once_with(activities)

            logs = [{"type": "running"}]
            self.assertIs(facade.get_logs(), database_adapter.get_logs.return_value)
            facade.update_logs(logs)
            database_adapter.update_logs.assert_called_once_with(logs)

            notices = [{"event": "activity_logged"}]
            self.assertIs(
                facade.get_notices(),
                database_adapter.get_notices.return_value,
            )
            facade.update_notices(notices)
            database_adapter.update_notices.assert_called_once_with(notices)


if __name__ == "__main__":
    unittest.main()
