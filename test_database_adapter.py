import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from adapters.database import DatabaseAdapter
from models.data import ActivityRecord


class DatabaseAdapterTest(unittest.TestCase):
    def test_update_activities_appends_and_persists_records(self):
        initial = [{"name": "walking", "calories_per_60_min": 280}]
        added = ActivityRecord(name="boxing", calories_per_60_min=500)

        with tempfile.TemporaryDirectory() as directory:
            activities_path = Path(directory) / "activities.json"
            activities_path.write_text(json.dumps(initial), encoding="utf-8")

            with patch("adapters.database.ACTIVITIES_FILE", str(activities_path)):
                adapter = DatabaseAdapter.get_instance()
                adapter.update_activities([added])

                self.assertEqual(
                    json.loads(activities_path.read_text(encoding="utf-8")),
                    initial + [{"name": "boxing", "calories_per_60_min": 500}],
                )
                self.assertEqual(
                    adapter.get_activities(),
                    [
                        ActivityRecord("walking", 280),
                        ActivityRecord("boxing", 500),
                    ],
                )


if __name__ == "__main__":
    unittest.main()
