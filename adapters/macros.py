import json
import urllib.parse
import urllib.request
from dataclasses import asdict

from models.data import MacrosResponse
from models.enums import ActivityLevel

from factories.records import create_macros_query, create_macros_response
from models.const import ACTIVITY_FOR_API

class MacrosAdapterError(Exception):
    pass

class MacrosAdapter:
    _instance = None

    def __new__(cls) -> "MacrosAdapter":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    @classmethod
    def get_instance(cls) -> "MacrosAdapter":
        return cls()

    def get_targets(
        self,
        age: int,
        gender: str,
        weight_kg: int,
        height_cm: int,
        level: ActivityLevel,
        goal: str,
    ) -> MacrosResponse:
        api_activity = ACTIVITY_FOR_API[level]
        query = create_macros_query(
            age,
            gender,
            weight_kg,
            height_cm,
            api_activity,
            goal,
        )
        query_string = urllib.parse.urlencode(asdict(query))
        url = "https://calorieapiadmin.com/api/v1/public/calc/macros?" + query_string
        try:
            outgoing = urllib.request.Request(
                url,
                headers={"User-Agent": "calorie-lab/1.0"},
            )
            remote = urllib.request.urlopen(outgoing, timeout=10)
            payload = json.loads(remote.read().decode())
            remote.close()

            return create_macros_response(
                activity=payload["activity"],  
                daily_targets=payload["daily_targets"],
                bmr=payload["bmr"],
                tdee=payload["tdee"],
            )
        except Exception as err:
            print("macros api failed", err)
            raise MacrosAdapterError("could not load daily targets") from err