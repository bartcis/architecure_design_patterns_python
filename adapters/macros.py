import json
import urllib.parse
import urllib.request

from factories.records import create_macros_response
from models.const import ACTIVITY_FOR_API


class MacrosServiceAdapter:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    @classmethod
    def get_instance(cls):
        return cls()

    def get_targets(self, age, gender, weight_kg, height_cm, activity_level, goal):
        activity = ACTIVITY_FOR_API[activity_level]
        query = urllib.parse.urlencode(
            {
                "age": age,
                "gender": gender.value,
                "weight_kg": weight_kg,
                "height_cm": height_cm,
                "activity": activity,
                "goal": goal,
            }
        )
        url = "https://calorieapiadmin.com/api/v1/public/calc/macros?" + query
        request = urllib.request.Request(
            url,
            headers={"User-Agent": "calorie-lab/1.0"},
        )

        response = urllib.request.urlopen(request, timeout=10)
        try:
            data = json.loads(response.read().decode("utf-8"))
        finally:
            response.close()

        return create_macros_response(
            activity=activity,
            daily_targets=data.get("daily_targets"),
            bmr=data.get("bmr"),
            tdee=data.get("tdee"),
        )