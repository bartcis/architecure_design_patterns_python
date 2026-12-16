from dataclasses import asdict

from flask import Flask, jsonify, request

from adapters.macros import MacrosAdapterError
from facades.data_target import DataTargetFacade
from builders.calories_response import CaloriesResponseBuilder
from decorators.request_log import request_log
from factories.records import (
    create_activity_record,
    create_activity_request,
    create_activity_response,
    create_error,
    create_log_request,
    create_log_response,
    create_period_request,
    create_request_stats_response,
    create_targets_response,
    create_user_profile_response,
    create_user_request,
)
from models.const import CAL_PER_HOUR
from models.enums import Gender, Period
from singletons.requests import RequestsSingleton
from business_rules.service import BusinessRulesService

app = Flask(__name__)


def error(message, status=400):
    return jsonify(asdict(create_error(message))), status

business_rules = BusinessRulesService.get_instance()

@app.route("/log", methods=["POST"])
@request_log
def log_activity():
    return _log_activity()


def _log_activity():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return error("body must be a json object")

    incoming = create_log_request(body.get("type"), body.get("minutes"))
    if incoming.type is None or incoming.minutes is None:
        return error("type and minutes are required")

    try:
        minutes = float(incoming.minutes)
    except (TypeError, ValueError):
        return error("minutes must be a number")
    if minutes <= 0:
        return error("minutes must be greater than 0")
    if minutes == int(minutes):
        minutes = int(minutes)

    data = DataTargetFacade.get_instance()
    activity_records = data.get_activities()
    found = next(
        (row for row in activity_records if row.name == incoming.type),
        None,
    )
    if found is None:
        return error("unknown activity")

    log_records = data.get_logs()
    entry, calories, week_total = business_rules.log_session(
        activity=found,
        minutes=minutes,
        activities=activity_records,
        logs=log_records,
    )
    log_records.append(entry)
    data.save_logs([asdict(row) for row in log_records])

    notice_records = data.get_notices()
    notice_records.extend(
        business_rules.build_notices(entry, calories, week_total)
    )

    data.save_notices([asdict(row) for row in notice_records])
    response = create_log_response(
        entry,
        calories,
        week_total,
        500,
        week_total >= 500,
    )
    return jsonify(asdict(response)), 201


@app.route("/log/undo", methods=["POST"])
@request_log
def undo_log():
    data = DataTargetFacade.get_instance()
    log_records = data.get_logs()
    removed = business_rules.undo_last(log_records)
    if removed is None:
        return error("nothing to undo")
    data.save_logs([asdict(row) for row in log_records])
    return jsonify(asdict(removed)), 200


@app.route("/notices", methods=["GET"])
@request_log
def list_notices():
    data = DataTargetFacade.get_instance()
    notice_records = data.get_notices()
    return jsonify([asdict(row) for row in notice_records])


@app.route("/stats", methods=["GET"])
@request_log
def stats():
    requests = RequestsSingleton.get_instance()
    response = create_request_stats_response(
        requests.count,
        requests.last_path,
        requests.last_seconds,
    )
    return jsonify(asdict(response))


@app.route("/activities", methods=["GET"])
@request_log
def list_activities():
    data = DataTargetFacade.get_instance()
    activity_records = data.get_activities()
    return jsonify([asdict(row) for row in activity_records])


@app.route("/activities", methods=["POST"])
@request_log
def add_activity():
    return _add_activity()


def _add_activity():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return error("body must be a json object")

    incoming = create_activity_request(
        body.get("name"),
        body.get("calories_per_60_min"),
    )
    if incoming.name is None or incoming.calories_per_60_min is None:
        return error("name and calories_per_60_min are required")
    if not isinstance(incoming.name, str) or incoming.name.strip() == "":
        return error("name must be a non-empty string")
    incoming.name = incoming.name.strip()

    try:
        calories = float(incoming.calories_per_60_min)
    except (TypeError, ValueError):
        return error("calories_per_60_min must be a number")
    if calories <= 0:
        return error("calories_per_60_min must be greater than 0")
    if calories == int(calories):
        calories = int(calories)
    incoming.calories_per_60_min = calories

    data = DataTargetFacade.get_instance()
    activity_records = data.get_activities()
    if any(row.name == incoming.name for row in activity_records):
        return error("activity already exists")

    activity_records.append(
        create_activity_record(incoming.name, incoming.calories_per_60_min)
    )
    data.save_activities(
        [
            {
                "name": row.name,
                CAL_PER_HOUR: row.calories_per_60_min,
            }
            for row in activity_records
        ],
    )
    response = create_activity_response(incoming)
    return jsonify(asdict(response)), 201


@app.route("/calories", methods=["GET"])
@request_log
def calories():
    return _calories()


def _calories():
    incoming = create_period_request(request.args.get("period"))
    time_window = business_rules.resolve_period_window(incoming.period)
    if time_window is None:
        return error("period must be day, week or month")
    facade = DataTargetFacade.get_instance()
    total, matched = business_rules.sum_burned_calories(
        activities=facade.get_activities(),
        logs=facade.get_logs(),
        start=time_window.start,
        end=time_window.end
    )

    builder = CaloriesResponseBuilder()
    builder.set_window(incoming.period, time_window.start, time_window.end)
    builder.add_totals(total, len(matched))
    builder.add_logs(matched)
    return jsonify(builder.get_result().to_dict())


@app.route("/user", methods=["POST"])
@request_log
def save_user():
    return _save_user()


def _save_user():
    incoming = create_user_request(
        request.args.get("age"),
        request.args.get("gender"),
        request.args.get("weight_kg"),
        request.args.get("height_cm"),
        request.args.get("goal"),
    )
    if any(
        value is None
        for value in (
            incoming.age,
            incoming.gender,
            incoming.weight_kg,
            incoming.height_cm,
            incoming.goal,
        )
    ):
        return error("age, gender, weight_kg, height_cm and goal are required")

    try:
        age = float(incoming.age)
        weight_kg = float(incoming.weight_kg)
        height_cm = float(incoming.height_cm)
    except (TypeError, ValueError):
        return error("age, weight_kg and height_cm must be numbers")
    if age <= 0 or weight_kg <= 0 or height_cm <= 0:
        return error("age, weight_kg and height_cm must be greater than 0")

    if age == int(age):
        age = int(age)
    if weight_kg == int(weight_kg):
        weight_kg = int(weight_kg)
    if height_cm == int(height_cm):
        height_cm = int(height_cm)

    gender_text = incoming.gender.strip().lower()
    try:
        gender = Gender(gender_text)
    except ValueError:
        return error("gender must be male or female")

    goal = incoming.goal.strip().lower()
    if goal not in ("lose", "maintain", "gain"):
        return error("goal must be lose, maintain or gain")

    incoming.age = age
    incoming.gender = gender.value
    incoming.weight_kg = weight_kg
    incoming.height_cm = height_cm
    incoming.goal = goal
    DataTargetFacade.get_instance().save_user(asdict(incoming))

    response = create_user_profile_response(incoming)
    return jsonify(asdict(response)), 200


@app.route("/targets", methods=["GET"])
@request_log
def daily_targets():
    return _daily_targets()


def _daily_targets():
    incoming = create_period_request(request.args.get("period"))
    time_window = business_rules.resolve_period_window(incoming.period)
    if time_window is None:
        return error("period must be day, week or month")
    period = Period(incoming.period)

    data = DataTargetFacade.get_instance()
    user_data = data.get_user()
    if user_data is None:
        return error("user is not saved")
    required = (user_data.age, user_data.gender, user_data.weight_kg, user_data.height_cm, user_data.goal)
    if any(value is None for value in required):
        return error("saved user is missing details")
    try:
        gender = Gender(user_data.gender)
    except ValueError:
        return error("saved user gender is not supported")

    saved_user = user_data
    log_records = data.get_logs()
    activity_records = data.get_activities()
    total, _ = business_rules.sum_burned_calories(
        activities=activity_records,
        logs=log_records,
        start=time_window.start,
        end=time_window.end,
    )
    weekly_calories = business_rules.scale_weekly_calories(total, period)
    level = business_rules.choose_lifestyle(weekly_calories, gender)

    try:
        payload = DataTargetFacade.get_instance().get_targets(
            saved_user.age,
            gender.value,
            saved_user.weight_kg,
            saved_user.height_cm,
            level,
            saved_user.goal,
        )
    except MacrosAdapterError:
        return error("could not load daily targets"), 502

    activity_level = level.value.replace("_", " ")
    response = create_targets_response(
        period,
        total,
        weekly_calories,
        activity_level,
        payload.activity,
        payload.daily_targets,
        payload.bmr,
        payload.tdee,
    )
    return jsonify(asdict(response))


if __name__ == "__main__":
    app.run(debug=True, port=5000)
