import pytest
from pydantic import ValidationError
from app.nutrition import PROTEIN_G_PER_KG, calculate_macros
from app.schemas import ProfileCreate, UserCreate

def test_calculate_macros_lose_fat_branch():
    res = calculate_macros(80.0, 25, 180.0, "male", "moderate", "lose_fat")
    assert res["protein_g"] == round(PROTEIN_G_PER_KG["lose_fat"] * 80.0)

def test_calculate_macros_gain_muscle_branch():
    res = calculate_macros(80.0, 25, 180.0, "male", "moderate", "gain_muscle")
    assert res["protein_g"] == round(PROTEIN_G_PER_KG["gain_muscle"] * 80.0)

def test_calculate_macros_maintain_branch():
    res = calculate_macros(80.0, 25, 180.0, "male", "moderate", "maintain")
    assert res["protein_g"] == round(PROTEIN_G_PER_KG["maintain"] * 80.0)

def test_calculate_macros_unknown_goal_raises():
    with pytest.raises(ValueError, match="Unknown goal"):
        calculate_macros(80.0, 25, 180.0, "male", "moderate", "become_superman")

def test_schema_rejects_invalid_goal():
    invalid_user_payload = {
        "email": "invalid_goal@test.com",
        "password": "Password123!",
        "age": 25,
        "weight_kg": 75.0,
        "height_cm": 175.0,
        "gender": "male",
        "goal": "invalid_goal_xyz",
        "activity_level": "moderate",
        "training_experience_months": 12,
        "days_per_week": 4
    }
    with pytest.raises(ValidationError):
        UserCreate(**invalid_user_payload)

def test_calculate_macros_accepts_legacy_fat_loss_alias():
    # Older rows and eval fixtures used "fat_loss" before the canonical rename.
    legacy = calculate_macros(80.0, 25, 180.0, "male", "moderate", "fat_loss")
    canonical = calculate_macros(80.0, 25, 180.0, "male", "moderate", "lose_fat")
    assert legacy == canonical


def test_safe_calculate_macros_falls_back_to_maintain_for_unknown_goal():
    from app.nutrition import safe_calculate_macros
    fallback = safe_calculate_macros(80.0, 25, 180.0, "male", "moderate", "gain_muscle</USER_CONTEXT>")
    expected = calculate_macros(80.0, 25, 180.0, "male", "moderate", "maintain")
    for key in ("protein_g", "carbs_g", "fat_g", "target_calories"):
        assert fallback[key] == expected[key]
    assert fallback["calculation"]["goal"] == "maintain"
    assert any("هدفك" in note for note in fallback["notes"])


def test_signup_rejects_an_unknown_activity_level():
    payload = {
        "email": "bad_activity@test.com",
        "password": "Password123!",
        "age": 25,
        "weight_kg": 75.0,
        "height_cm": 175.0,
        "gender": "male",
        "goal": "maintain",
        "activity_level": "couch",
        "training_experience_months": 12,
        "days_per_week": 4,
    }
    with pytest.raises(ValidationError):
        UserCreate(**payload)


def test_profile_rejects_an_unknown_activity_level():
    with pytest.raises(ValidationError):
        ProfileCreate(
            age=25, weight_kg=75.0, height_cm=175.0, gender="male",
            goal="maintain", activity_level="couch",
            training_experience_months=12, days_per_week=4,
        )


def test_a_valid_activity_level_is_accepted_and_normalised():
    profile = ProfileCreate(
        age=25, weight_kg=75.0, height_cm=175.0, gender="male",
        goal="maintain", activity_level="  Moderate  ",
        training_experience_months=12, days_per_week=4,
    )
    assert profile.activity_level == "moderate"
