"""The kit a trainee has decides the plan, and the cardio catalogue is wider.

These tests guard the promise the screen makes: a movement is never left in a
plan for equipment the trainee does not have, the swaps are real movements with
the same job, and a session never repeats the same movement because a swap ran
out of options.
"""

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import auth, cardio, models, workout
from app.data import equipment
from app.data.exercises import (
    BODYWEIGHT_FOR_FOCUS,
    CORE_BY_FOCUS,
    EXERCISE_BY_NAME,
    EXERCISES,
    FALLBACK_BY_MUSCLE,
    LIBRARY,
)
from app.database import Base, get_db
from app.main import app

SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


client = TestClient(app)


def setup_function():
    Base.metadata.create_all(bind=engine)
    app.dependency_overrides[get_db] = override_get_db


def teardown_function():
    Base.metadata.drop_all(bind=engine)
    app.dependency_overrides.pop(get_db, None)


def make_user(email="kit@apex.fit", equipment_value=None):
    db = TestingSessionLocal()
    user = models.User(
        email=email,
        password_hash=auth.get_password_hash("Athlete123!"),
        role="client",
        subscription_tier="free",
        age=25,
        weight_kg=80.0,
        height_cm=180.0,
        gender="male",
        goal="lose_fat",
        activity_level="moderate",
        training_experience_months=12,
        days_per_week=4,
        available_equipment=equipment_value,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    token = auth.create_access_token({"sub": user.email})
    db.close()
    return token


def auth_headers(token):
    return {"Authorization": f"Bearer {token}"}


def plan_for(available, goal="lose_fat", experience=12, days=4, gender="male"):
    return workout.get_workout_recommendation(
        experience, days, gender, goal=goal, available_equipment=available
    )


# ---------------------------------------------------------------------------
# The catalogue and the library agree.
# ---------------------------------------------------------------------------


def test_every_equipment_key_the_library_uses_is_in_the_catalogue():
    unknown = {
        name: [key for key in exercise["equipment"] if key not in equipment.ALL_EQUIPMENT]
        for name, exercise in LIBRARY.items()
        if any(key not in equipment.ALL_EQUIPMENT for key in exercise["equipment"])
    }
    assert unknown == {}


def test_every_listed_alternative_is_a_real_library_movement():
    missing = {
        name: [alt for alt in exercise["alternatives"] if alt not in LIBRARY]
        for name, exercise in LIBRARY.items()
        if any(alt not in LIBRARY for alt in exercise["alternatives"])
    }
    assert missing == {}


def test_every_movement_offers_at_least_two_swaps():
    thin = [name for name, exercise in LIBRARY.items() if len(exercise["alternatives"]) < 2]
    assert thin == []


def test_every_core_pick_and_fallback_exists():
    for names in CORE_BY_FOCUS.values():
        assert all(name in LIBRARY for name in names)
    for names in FALLBACK_BY_MUSCLE.values():
        assert all(name in LIBRARY for name in names)


def test_the_bodyweight_blocks_still_name_real_movements():
    for group in BODYWEIGHT_FOR_FOCUS.values():
        assert EXERCISES[group]
        assert all(item["equipment"] == ["bodyweight"] or "pullup_bar" in item["equipment"]
                   for item in EXERCISES[group])


def test_the_core_group_is_in_the_library_and_has_abs_work():
    assert EXERCISES["core"]
    assert all("abs" in item["target_muscle"] or "core" in item["target_muscle"]
               for item in EXERCISES["core"])


# ---------------------------------------------------------------------------
# Reading what a trainee typed.
# ---------------------------------------------------------------------------


def test_nothing_saved_means_not_told_not_an_empty_gym():
    assert equipment.normalize_equipment(None) is None
    assert equipment.normalize_equipment("") is None
    assert equipment.normalize_equipment("   ") is None
    assert equipment.normalize_equipment("حاجة مش مفهومة") is None


def test_a_full_gym_names_every_key():
    keys = equipment.normalize_equipment("جيم كامل")
    assert set(equipment.FULL_GYM) <= keys
    assert "bodyweight" in keys


def test_free_text_from_the_old_field_is_read_as_words():
    assert equipment.normalize_equipment("دمبل بس") == {"dumbbell", "bodyweight"}
    assert equipment.normalize_equipment("بيت") == {"bodyweight"}
    assert equipment.normalize_equipment("كابل وبار") == {"cable", "barbell", "bodyweight"}
    # A pull-up bar is not a barbell, even though one word contains the other.
    assert "barbell" not in equipment.normalize_equipment("بار عقلة")


def test_the_picker_saves_and_reads_a_json_list():
    assert equipment.normalize_equipment('["dumbbell", "bench"]') == {
        "dumbbell", "bench", "bodyweight"
    }
    assert equipment.normalize_equipment('["dumbbell", "nonsense"]') == {"dumbbell", "bodyweight"}


def test_the_catalogue_has_every_group_and_preset():
    payload = equipment.catalog_payload()
    assert [group["key"] for group in payload["groups"]] == ["free", "machines", "cardio", "body"]
    assert {preset["key"] for preset in payload["presets"]} == {"full_gym", "home", "dumbbells"}
    for group in payload["groups"]:
        assert group["items"]
        assert all(item["name_ar"] for item in group["items"])


# ---------------------------------------------------------------------------
# The plan uses only the kit that is there.
# ---------------------------------------------------------------------------


def test_an_account_that_never_saved_keeps_the_full_gym_plan():
    plan = plan_for(None)
    assert plan["equipment_swaps"] == 0
    names = {exercise["exercise_name"] for day in plan["schedule"] for exercise in day["exercises"]}
    assert "Bench Press" in names
    assert plan["schedule"][0]["cardio"]["kind"] == "run"


def test_a_bodyweight_trainee_never_gets_a_machine_or_a_barbell():
    available = {"bodyweight"}
    plan = plan_for(available)
    assert plan["equipment_swaps"] > 0
    for day in plan["schedule"]:
        assert day["exercises"]
        for exercise in day["exercises"]:
            assert equipment.is_available(exercise["equipment"], available), exercise["exercise_name"]
            assert not exercise.get("equipment_missing")


def test_no_session_repeats_a_movement_after_the_swaps():
    for available in ({"bodyweight"}, {"dumbbell", "bench", "bodyweight"}):
        plan = plan_for(available)
        for day in plan["schedule"]:
            names = [exercise["exercise_name"] for exercise in day["exercises"]]
            assert len(names) == len(set(names)), f"{day['day']} repeats: {names}"


def test_a_swap_carries_what_it_stands_in_for():
    plan = plan_for({"bodyweight"})
    swapped = [
        exercise
        for day in plan["schedule"]
        for exercise in day["exercises"]
        if exercise.get("substituted_for")
    ]
    assert swapped
    for exercise in swapped:
        assert exercise["substituted_for"] in EXERCISE_BY_NAME
        assert exercise["substituted_for_ar"]
        assert exercise["exercise_name"] != exercise["substituted_for"]


def test_a_dumbbell_trainee_loses_the_barbell_and_the_cable_work():
    available = {"dumbbell", "bench", "bodyweight"}
    plan = plan_for(available)
    forbidden = {"barbell", "cable", "machine", "pullup_bar"}
    for day in plan["schedule"]:
        for exercise in day["exercises"]:
            assert not (set(exercise["equipment"]) & forbidden), exercise["exercise_name"]


def test_every_session_closes_with_core_work():
    plan = plan_for({"bodyweight"})
    for day in plan["schedule"]:
        core_names = {item["exercise_name"] for item in EXERCISES["core"]}
        assert core_names & {exercise["exercise_name"] for exercise in day["exercises"]}, day["day"]


def test_the_swaps_shown_are_only_the_ones_the_trainee_can_do():
    plan = plan_for({"dumbbell", "bench", "bodyweight"})
    for day in plan["schedule"]:
        for exercise in day["exercises"]:
            for name in exercise.get("alternatives", []):
                assert equipment.is_available(EXERCISE_BY_NAME[name]["equipment"],
                                              {"dumbbell", "bench", "bodyweight"}), name


def test_a_female_plan_also_respects_the_kit():
    plan = plan_for({"bodyweight"}, gender="female", days=4)
    for day in plan["schedule"]:
        for exercise in day["exercises"]:
            assert equipment.is_available(exercise["equipment"], {"bodyweight"}), exercise["exercise_name"]


# ---------------------------------------------------------------------------
# Cardio: wider catalogue, same equation, kit-aware choice.
# ---------------------------------------------------------------------------


def test_the_cardio_catalogue_covers_the_gym_and_the_street():
    for kind in (
        "walk", "jog", "run", "treadmill_walk", "treadmill_run", "stair_climber",
        "stationary_bike", "cycle", "elliptical", "row", "jump_rope", "battle_ropes",
        "burpees", "bodyweight_circuit", "hiit", "aerobics", "boxing", "swim",
    ):
        assert kind in cardio.CARDIO_KINDS
        entry = cardio.CARDIO_KINDS[kind]
        assert entry["met"] > 0
        assert entry["name_ar"]
        assert entry["group"] in {group for group, _ in cardio.KIND_GROUPS}
        for key in entry["equipment"]:
            assert key in equipment.ALL_EQUIPMENT


def test_the_cardio_picker_is_grouped_for_the_logging_screen():
    payload = cardio.kinds_payload()
    kinds = [item["kind"] for group in payload["groups"] for item in group["items"]]
    assert set(kinds) == set(cardio.CARDIO_KINDS)
    assert [group["key"] for group in payload["groups"]] == ["machine", "outdoor", "body", "class"]


def test_the_mets_rank_the_way_the_activities_cost_energy():
    met = {kind: entry["met"] for kind, entry in cardio.CARDIO_KINDS.items()}
    assert met["jump_rope"] > met["run"] > met["jog"] > met["walk"]
    assert met["stair_climber"] > met["walk"]
    assert met["elliptical"] < met["run"]


def test_the_kit_picks_the_activity_and_the_goal_picks_the_size():
    with_treadmill = cardio.prescription("lose_fat", "intermediate", equipment={"treadmill", "bodyweight"})
    assert with_treadmill["kind"] == "treadmill_run"
    assert with_treadmill["has_distance"] is True

    at_home = cardio.prescription("lose_fat", "intermediate", equipment={"bodyweight"})
    # Running outside needs no kit, so it is the honest home answer; what must
    # not happen is a machine the trainee does not own.
    assert cardio.CARDIO_KINDS[at_home["kind"]]["equipment"] == []
    assert at_home["kind"] != "treadmill_run"
    assert at_home["duration_min"] == with_treadmill["duration_min"]
    assert at_home["intensity"] == "high"


def test_the_detail_line_names_the_activity_it_prescribes():
    block = cardio.prescription("gain_muscle", "beginner", equipment={"bodyweight"})
    assert block["kind_name_ar"] in block["detail"]


def test_logging_one_of_the_new_activities_costs_the_met_equation():
    token = make_user()
    res = client.post(
        "/cardio-logs/",
        headers=auth_headers(token),
        json={"kind": "treadmill_run", "duration_min": 30, "distance_km": 5.0, "intensity": "moderate"},
    )
    assert res.status_code == 201
    body = res.json()
    assert body["kind_name_ar"] == "جري على التريد ميل"
    assert body["calories_kcal"] == cardio.kcal_burned("treadmill_run", 30, 80.0)


# ---------------------------------------------------------------------------
# The API: saved kit in, kit-aware plan out.
# ---------------------------------------------------------------------------


def test_the_profile_endpoint_returns_the_parsed_kit_and_the_catalogue():
    token = make_user(equipment_value="دمبل بس")
    body = client.get("/users/me/equipment", headers=auth_headers(token)).json()
    assert body["known"] is True
    assert body["keys"] == ["bodyweight", "dumbbell"]
    assert body["catalog"]["groups"]


def test_saving_the_picker_changes_the_plan_the_api_returns():
    token = make_user()
    saved = client.put(
        "/users/me/training-profile",
        headers=auth_headers(token),
        json={"available_equipment": '["bodyweight"]'},
    )
    assert saved.status_code == 200

    body = client.get("/workout-recommendation/", headers=auth_headers(token)).json()
    assert body["equipment_known"] is True
    assert body["equipment"] == ["bodyweight"]
    assert body["equipment_swaps"] > 0
    for day in body["schedule"]:
        for exercise in day["exercises"]:
            assert equipment.is_available(exercise["equipment"], {"bodyweight"})
        # The cardio block also respects the kit: no treadmill for a home plan.
        assert equipment.is_available(
            cardio.CARDIO_KINDS[day["cardio"]["kind"]]["equipment"], {"bodyweight"}
        )


def test_the_cardio_catalogue_is_served_to_the_logging_screen():
    token = make_user()
    body = client.get("/cardio-kinds/", headers=auth_headers(token)).json()
    kinds = [item["kind"] for group in body["groups"] for item in group["items"]]
    assert "treadmill_run" in kinds
    assert "stair_climber" in kinds
    assert "jump_rope" in kinds


def test_signing_up_with_a_home_kit_gives_a_bodyweight_plan():
    """The signup form's kit choice has to reach the plan.

    Onboarding asks what the trainee has before the account exists, so the
    answer travels with the profile itself. If the field were dropped there, a
    home trainee would be handed a barbell plan on their first visit.
    """
    app.dependency_overrides[auth.get_supabase_identity] = lambda: {
        "email": "home-signup@apex.fit",
        "sub": "supabase-sub-1",
    }
    try:
        created = client.post(
            "/auth/profile",
            json={
                "full_name": "متدرب بيت",
                "phone_number": "01000000000",
                "age": 26,
                "weight_kg": 82.0,
                "height_cm": 178.0,
                "gender": "male",
                "goal": "lose_fat",
                "activity_level": "moderate",
                "training_experience_months": 12,
                "days_per_week": 3,
                "available_equipment": '["bodyweight"]',
            },
        )
        assert created.status_code == 200, created.text
    finally:
        app.dependency_overrides.pop(auth.get_supabase_identity, None)

    token = auth.create_access_token({"sub": "home-signup@apex.fit"})
    plan = client.get("/workout-recommendation/", headers=auth_headers(token)).json()

    assert plan["equipment_known"] is True
    assert plan["equipment"] == ["bodyweight"]
    names = {exercise["exercise_name"] for day in plan["schedule"] for exercise in day["exercises"]}
    assert "Bench Press" not in names
    assert "Squats" not in names
    for day in plan["schedule"]:
        for exercise in day["exercises"]:
            assert equipment.is_available(exercise["equipment"], {"bodyweight"}), exercise["exercise_name"]
