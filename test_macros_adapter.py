import json
import unittest
import urllib.parse
from io import BytesIO
from unittest.mock import patch

from adapters.macros import MacrosServiceAdapter
from models.enums import ActivityLevel, Gender


class MacrosServiceAdapterTest(unittest.TestCase):
    @patch("adapters.macros.urllib.request.urlopen")
    def test_get_targets_uses_api_activity_and_returns_targets(self, urlopen):
        payload = {
            "bmr": 1500,
            "tdee": 2300,
            "daily_targets": {"calories": 2300},
        }
        urlopen.return_value = BytesIO(json.dumps(payload).encode("utf-8"))

        result = MacrosServiceAdapter().get_targets(
            age=30,
            gender=Gender.FEMALE,
            weight_kg=65,
            height_cm=170,
            activity_level=ActivityLevel.ACTIVE,
            goal="maintain",
        )

        request = urlopen.call_args.args[0]
        query = urllib.parse.parse_qs(urllib.parse.urlsplit(request.full_url).query)
        self.assertEqual(query["activity"], ["very_active"])
        self.assertNotIn("activity_level", query)
        urlopen.assert_called_once_with(request, timeout=10)
        self.assertEqual(result.activity, "very_active")
        self.assertEqual(result.daily_targets, payload["daily_targets"])
        self.assertEqual(result.bmr, payload["bmr"])
        self.assertEqual(result.tdee, payload["tdee"])


if __name__ == "__main__":
    unittest.main()
