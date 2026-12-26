from pydantic import BaseModel, field_validator
from typing import Optional
from datetime import date, datetime
from enum import Enum

from . import cardio
from .nutrition import LEGACY_ACTIVITY_TO_LIFESTYLE, LIFESTYLE_FACTORS

class DifficultyRating(str, Enum):
    EASY = "easy"
    MODERATE = "moderate"
    HARD = "hard"
    FAILED = "failed"

class GoalEnum(str, Enum):
    LOSE_FAT = "lose_fat"
    GAIN_MUSCLE = "gain_muscle"
    MAINTAIN = "maintain"

class Token(BaseModel):
    access_token: str
    token_type: str

# Bounds for the body numbers the app calculates from. The screen carries the
# same limits, but a request that never touched the screen is checked here too,
# so a negative weight or a thirty-hour night cannot be stored by calling the API.
AGE_MIN, AGE_MAX = 13, 100
WEIGHT_MIN_KG, WEIGHT_MAX_KG = 30.0, 400.0
HEIGHT_MIN_CM, HEIGHT_MAX_CM = 100.0, 250.0
EXPERIENCE_MIN_MONTHS, EXPERIENCE_MAX_MONTHS = 0, 900
DAYS_PER_WEEK_MIN, DAYS_PER_WEEK_MAX = 1, 7
SESSION_MINUTES_MIN, SESSION_MINUTES_MAX = 10, 300
SLEEP_HOURS_MIN, SLEEP_HOURS_MAX = 0.0, 24.0
RATING_MIN, RATING_MAX = 1, 5
LOAD_MAX_KG = 500.0
REPS_MIN, REPS_MAX = 1, 100
SETS_MIN, SETS_MAX = 1, 20

MIN_PASSWORD_LENGTH = 8


def _check_range(name: str, value, low, high):
    if value is None or not (low <= value <= high):
        raise ValueError(f"{name} must be between {low} and {high}")
    return value


class BodyFacts(BaseModel):
    """The measured numbers a profile is built from, checked at every door.

    Both signup paths and the onboarding profile inherit these, so a value the
    screen would never send is refused here instead of reaching the maths.
    """

    @field_validator("age", check_fields=False)
    @classmethod
    def check_age(cls, value: int) -> int:
        return _check_range("age", value, AGE_MIN, AGE_MAX)

    @field_validator("weight_kg", check_fields=False)
    @classmethod
    def check_weight_kg(cls, value: float) -> float:
        return _check_range("weight_kg", value, WEIGHT_MIN_KG, WEIGHT_MAX_KG)

    @field_validator("height_cm", check_fields=False)
    @classmethod
    def check_height_cm(cls, value: float) -> float:
        return _check_range("height_cm", value, HEIGHT_MIN_CM, HEIGHT_MAX_CM)

    @field_validator("training_experience_months", check_fields=False)
    @classmethod
    def check_experience_months(cls, value: int) -> int:
        return _check_range(
            "training_experience_months", value, EXPERIENCE_MIN_MONTHS, EXPERIENCE_MAX_MONTHS
        )

    @field_validator("days_per_week", check_fields=False)
    @classmethod
    def check_days_per_week(cls, value: int) -> int:
        return _check_range("days_per_week", value, DAYS_PER_WEEK_MIN, DAYS_PER_WEEK_MAX)

    @field_validator("session_minutes", check_fields=False)
    @classmethod
    def check_session_minutes(cls, value):
        if value is None:
            return None
        return _check_range("session_minutes", value, SESSION_MINUTES_MIN, SESSION_MINUTES_MAX)

class UserBase(BodyFacts):
    email: str
    full_name: Optional[str] = None
    phone_number: Optional[str] = None
    age: int
    weight_kg: float
    height_cm: float
    gender: str
    goal: GoalEnum
    activity_level: str
    lifestyle_activity: Optional[str] = None
    session_minutes: Optional[int] = None
    training_experience_months: int
    days_per_week: int
    role: Optional[str] = "client"
    invite_code: Optional[str] = None
    coach_id: Optional[int] = None
    injuries: Optional[str] = None
    available_equipment: Optional[str] = None
    preferred_days: Optional[str] = None
    preferred_times: Optional[str] = None
    avatar_url: Optional[str] = None

def validate_activity_level(value: str) -> str:
    """A new profile must name a real activity level, not an unknown label."""
    cleaned = (value or "").strip().lower()
    if cleaned not in LEGACY_ACTIVITY_TO_LIFESTYLE:
        raise ValueError(
            f"activity_level must be one of: {', '.join(sorted(LEGACY_ACTIVITY_TO_LIFESTYLE))}"
        )
    return cleaned


def validate_lifestyle_activity(value):
    """The lifestyle factor is a named level, not a free number."""
    if value is None:
        return None
    cleaned = str(value).strip().lower()
    if cleaned not in LIFESTYLE_FACTORS:
        raise ValueError(
            f"lifestyle_activity must be one of: {', '.join(sorted(LIFESTYLE_FACTORS))}"
        )
    return cleaned


class UserCreate(UserBase):
    password: str
    coach_invite_code: Optional[str] = None

    @field_validator("activity_level")
    @classmethod
    def check_activity_level(cls, value: str) -> str:
        return validate_activity_level(value)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        """Emails are matched case-insensitively, so store one canonical form."""
        cleaned = (value or "").strip().lower()
        local, _, domain = cleaned.partition("@")
        if not local or "." not in domain:
            raise ValueError("Invalid email address")
        return cleaned

    @field_validator("password")
    @classmethod
    def validate_password_length(cls, value: str) -> str:
        if len(value) < MIN_PASSWORD_LENGTH:
            raise ValueError(f"Password must be at least {MIN_PASSWORD_LENGTH} characters")
        return value

class User(UserBase):
    id: int
    custom_calories: Optional[int] = None
    custom_protein_g: Optional[float] = None
    custom_carbs_g: Optional[float] = None
    custom_fat_g: Optional[float] = None
    subscription_tier: Optional[str] = "free"
    ai_messages_today: Optional[int] = 0
    ai_daily_limit: Optional[int] = 5
    is_coach_active: Optional[bool] = False
    coach_bio: Optional[str] = None
    coach_avatar_url: Optional[str] = None
    coach_joined_date: Optional[date] = None
    subscription_expires_at: Optional[date] = None

    # Filled by the endpoint: the level needs logged training to cross-check
    # time, so it cannot be derived from the stored row alone.
    training_level: Optional[str] = None
    training_level_basis: Optional[str] = None
    training_level_detail: Optional[dict] = None

    class Config:
        from_attributes = True

class MacroOverrideRequest(BaseModel):
    custom_calories: int
    custom_protein_g: float
    custom_carbs_g: float
    custom_fat_g: float

class WeightEntryCreate(BaseModel):
    """One body-weight reading. measured_on defaults to the app-local today.

    confirm_weight_jump accepts this one reading after the user has seen the
    warning. It covers the reading it is sent with, not the ones after it.
    """
    weight_kg: float
    measured_on: Optional[date] = None
    confirm_weight_jump: bool = False

    @field_validator("weight_kg")
    @classmethod
    def check_weight(cls, value: float) -> float:
        if value <= 0 or value > 400:
            raise ValueError("weight_kg must be between 0 and 400")
        return value


class WeightEntry(BaseModel):
    id: int
    user_id: int
    weight_kg: float
    measured_on: date

    class Config:
        from_attributes = True


class CheckInCreate(BaseModel):
    weight_kg: float
    sleep_hours: Optional[float] = None
    energy_rating: Optional[int] = None
    soreness_rating: Optional[int] = None
    client_notes: Optional[str] = None

    @field_validator("weight_kg")
    @classmethod
    def check_weight(cls, value: float) -> float:
        return _check_range("weight_kg", value, WEIGHT_MIN_KG, WEIGHT_MAX_KG)

    @field_validator("sleep_hours")
    @classmethod
    def check_sleep(cls, value):
        """A night is a night: thirty hours of sleep is a typo, not a record."""
        if value is None:
            return None
        return _check_range("sleep_hours", value, SLEEP_HOURS_MIN, SLEEP_HOURS_MAX)

    @field_validator("energy_rating", "soreness_rating")
    @classmethod
    def check_rating(cls, value):
        if value is None:
from typing import Optional
from datetime import date, datetime
from enum import Enum

from . import cardio
from .nutrition import LEGACY_ACTIVITY_TO_LIFESTYLE, LIFESTYLE_FACTORS

class DifficultyRating(str, Enum):
    EASY = "easy"
    MODERATE = "moderate"
    HARD = "hard"
    FAILED = "failed"

class GoalEnum(str, Enum):
    LOSE_FAT = "lose_fat"
    GAIN_MUSCLE = "gain_muscle"
    MAINTAIN = "maintain"

class Token(BaseModel):
    access_token: str
    token_type: str

# Bounds for the body numbers the app calculates from. The screen carries the
# same limits, but a request that never touched the screen is checked here too,
# so a negative weight or a thirty-hour night cannot be stored by calling the API.
AGE_MIN, AGE_MAX = 13, 100
WEIGHT_MIN_KG, WEIGHT_MAX_KG = 30.0, 400.0
HEIGHT_MIN_CM, HEIGHT_MAX_CM = 100.0, 250.0
EXPERIENCE_MIN_MONTHS, EXPERIENCE_MAX_MONTHS = 0, 900
DAYS_PER_WEEK_MIN, DAYS_PER_WEEK_MAX = 1, 7
SESSION_MINUTES_MIN, SESSION_MINUTES_MAX = 10, 300
SLEEP_HOURS_MIN, SLEEP_HOURS_MAX = 0.0, 24.0
RATING_MIN, RATING_MAX = 1, 5
LOAD_MAX_KG = 500.0
REPS_MIN, REPS_MAX = 1, 100
SETS_MIN, SETS_MAX = 1, 20

MIN_PASSWORD_LENGTH = 8


def _check_range(name: str, value, low, high):
    if value is None or not (low <= value <= high):
        raise ValueError(f"{name} must be between {low} and {high}")
    return value


class BodyFacts(BaseModel):
    """The measured numbers a profile is built from, checked at every door.

    Both signup paths and the onboarding profile inherit these, so a value the
    screen would never send is refused here instead of reaching the maths.
    """

    @field_validator("age", check_fields=False)
    @classmethod
    def check_age(cls, value: int) -> int:
        return _check_range("age", value, AGE_MIN, AGE_MAX)

    @field_validator("weight_kg", check_fields=False)
    @classmethod
    def check_weight_kg(cls, value: float) -> float:
        return _check_range("weight_kg", value, WEIGHT_MIN_KG, WEIGHT_MAX_KG)

    @field_validator("height_cm", check_fields=False)
    @classmethod
    def check_height_cm(cls, value: float) -> float:
        return _check_range("height_cm", value, HEIGHT_MIN_CM, HEIGHT_MAX_CM)

    @field_validator("training_experience_months", check_fields=False)
    @classmethod
    def check_experience_months(cls, value: int) -> int:
        return _check_range(
            "training_experience_months", value, EXPERIENCE_MIN_MONTHS, EXPERIENCE_MAX_MONTHS
        )

    @field_validator("days_per_week", check_fields=False)
    @classmethod
    def check_days_per_week(cls, value: int) -> int:
        return _check_range("days_per_week", value, DAYS_PER_WEEK_MIN, DAYS_PER_WEEK_MAX)

    @field_validator("session_minutes", check_fields=False)
    @classmethod
    def check_session_minutes(cls, value):
        if value is None:
            return None
        return _check_range("session_minutes", value, SESSION_MINUTES_MIN, SESSION_MINUTES_MAX)

class UserBase(BodyFacts):
    email: str
    full_name: Optional[str] = None
    phone_number: Optional[str] = None
    age: int
    weight_kg: float
    height_cm: float
    gender: str
    goal: GoalEnum
    activity_level: str
    lifestyle_activity: Optional[str] = None
    session_minutes: Optional[int] = None
    training_experience_months: int
    days_per_week: int
    role: Optional[str] = "client"
    invite_code: Optional[str] = None
    coach_id: Optional[int] = None
    injuries: Optional[str] = None
    available_equipment: Optional[str] = None
    preferred_days: Optional[str] = None
    preferred_times: Optional[str] = None
    avatar_url: Optional[str] = None

def validate_activity_level(value: str) -> str:
    """A new profile must name a real activity level, not an unknown label."""
    cleaned = (value or "").strip().lower()
    if cleaned not in LEGACY_ACTIVITY_TO_LIFESTYLE:
        raise ValueError(
            f"activity_level must be one of: {', '.join(sorted(LEGACY_ACTIVITY_TO_LIFESTYLE))}"
        )
    return cleaned


def validate_lifestyle_activity(value):
    """The lifestyle factor is a named level, not a free number."""
    if value is None:
        return None
    cleaned = str(value).strip().lower()
    if cleaned not in LIFESTYLE_FACTORS:
        raise ValueError(
            f"lifestyle_activity must be one of: {', '.join(sorted(LIFESTYLE_FACTORS))}"
        )
    return cleaned


class UserCreate(UserBase):
    password: str
    coach_invite_code: Optional[str] = None

    @field_validator("activity_level")
    @classmethod
    def check_activity_level(cls, value: str) -> str:
        return validate_activity_level(value)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        """Emails are matched case-insensitively, so store one canonical form."""
        cleaned = (value or "").strip().lower()
        local, _, domain = cleaned.partition("@")
        if not local or "." not in domain:
            raise ValueError("Invalid email address")
        return cleaned

    @field_validator("password")
    @classmethod
    def validate_password_length(cls, value: str) -> str:
        if len(value) < MIN_PASSWORD_LENGTH:
            raise ValueError(f"Password must be at least {MIN_PASSWORD_LENGTH} characters")
        return value

class User(UserBase):
    id: int
    custom_calories: Optional[int] = None
    custom_protein_g: Optional[float] = None
    custom_carbs_g: Optional[float] = None
    custom_fat_g: Optional[float] = None
    subscription_tier: Optional[str] = "free"
    ai_messages_today: Optional[int] = 0
    ai_daily_limit: Optional[int] = 5
    is_coach_active: Optional[bool] = False
    coach_bio: Optional[str] = None
    coach_avatar_url: Optional[str] = None
    coach_joined_date: Optional[date] = None
    subscription_expires_at: Optional[date] = None

    # Filled by the endpoint: the level needs logged training to cross-check
    # time, so it cannot be derived from the stored row alone.
    training_level: Optional[str] = None
    training_level_basis: Optional[str] = None
    training_level_detail: Optional[dict] = None

    class Config:
        from_attributes = True

class MacroOverrideRequest(BaseModel):
    custom_calories: int
    custom_protein_g: float
    custom_carbs_g: float
    custom_fat_g: float

class WeightEntryCreate(BaseModel):
    """One body-weight reading. measured_on defaults to the app-local today.

    confirm_weight_jump accepts this one reading after the user has seen the
    warning. It covers the reading it is sent with, not the ones after it.
    """
    weight_kg: float
    measured_on: Optional[date] = None
    confirm_weight_jump: bool = False

    @field_validator("weight_kg")
    @classmethod
    def check_weight(cls, value: float) -> float:
        if value <= 0 or value > 400:
            raise ValueError("weight_kg must be between 0 and 400")
        return value


class WeightEntry(BaseModel):
    id: int
    user_id: int
    weight_kg: float
    measured_on: date

    class Config:
        from_attributes = True


class CheckInCreate(BaseModel):
    weight_kg: float
    sleep_hours: Optional[float] = None
    energy_rating: Optional[int] = None
    soreness_rating: Optional[int] = None
    client_notes: Optional[str] = None

    @field_validator("weight_kg")
    @classmethod
    def check_weight(cls, value: float) -> float:
        return _check_range("weight_kg", value, WEIGHT_MIN_KG, WEIGHT_MAX_KG)

    @field_validator("sleep_hours")
    @classmethod
    def check_sleep(cls, value):
        """A night is a night: thirty hours of sleep is a typo, not a record."""
        if value is None:
            return None
        return _check_range("sleep_hours", value, SLEEP_HOURS_MIN, SLEEP_HOURS_MAX)

    @field_validator("energy_rating", "soreness_rating")
    @classmethod
    def check_rating(cls, value):
        if value is None:
            return None
        return _check_range("rating", value, RATING_MIN, RATING_MAX)

class CheckIn(CheckInCreate):
    id: int
    user_id: int
    coach_id: Optional[int] = None
    logged_at: datetime
    coach_feedback: Optional[str] = None

    class Config:
        from_attributes = True

class ClientSummary(BaseModel):
    id: int
    email: str
    full_name: Optional[str] = None
    phone_number: Optional[str] = None
    goal: str
    weight_kg: float
    last_log_date: Optional[str] = None
    has_custom_macros: bool = False
    gender: Optional[str] = "male"
    joined_date: Optional[str] = None
    subscription_tier: Optional[str] = "free"
    subscription_expires_at: Optional[str] = None
    duration_days: Optional[int] = 30
    # What the coach needs to see at a glance on the card: the last weight on
    # record and the last day anything was logged. Null means "not logged yet",
    # which is a different fact from zero.
    last_weight_kg: Optional[float] = None
    last_weight_on: Optional[str] = None
    last_activity_on: Optional[str] = None


class LicenseRedeemRequest(BaseModel):
    code: str


class LicenseCodeIn(BaseModel):
    count: int = 1
    plan_months: int = 1
    note: Optional[str] = None

class CoachProfileUpdate(BaseModel):
    bio: Optional[str] = None
    avatar_url: Optional[str] = None

class TrainingProfileUpdate(BaseModel):
    """The training facts a trainee owns: limits, kit, and when they can train."""
    injuries: Optional[str] = None
    available_equipment: Optional[str] = None
    preferred_days: Optional[str] = None
    preferred_times: Optional[str] = None
    avatar_url: Optional[str] = None


class CoachNoteRequest(BaseModel):
    plan: Optional[str] = None
    note: Optional[str] = None


class StepDownRequest(BaseModel):
    """A coach going back to being a trainee, and saying so about their roster."""

    confirm: bool = False


class CoachInviteOut(BaseModel):
    id: int
    code: str
    status: str
    created_at: Optional[datetime] = None
    used_at: Optional[datetime] = None
    used_by_email: Optional[str] = None


class CoachJoinRequest(BaseModel):
    """An existing trainee attaching to a coach with the coach's invite code."""
    code: str


class CoachActivationRequest(BaseModel):
    payment_method: str = "vodafone_cash"
    sender_phone: Optional[str] = None
    transfer_ref: Optional[str] = None

class Login(BaseModel):
    email: str
    password: str

class MealBase(BaseModel):
    name: str
    calories: int
    protein_g: float
    carbs_g: float
    fat_g: float

class MealCreate(MealBase):
    date: date

class Meal(MealBase):
    id: int
    user_id: int
    date: date

    class Config:
        from_attributes = True

class WorkoutLogBase(BaseModel):
    exercise_name: str
    target_weight_kg: Optional[float] = None
    target_reps: Optional[int] = None
    actual_weight_kg: float
    actual_reps: int
    set_number: int
    difficulty_rating: DifficultyRating

    @field_validator("actual_weight_kg")
    @classmethod
    def check_actual_weight(cls, value: float) -> float:
        """Bodyweight is 0; a negative load is not a set anyone performed."""
        return _check_range("actual_weight_kg", value, 0.0, LOAD_MAX_KG)

    @field_validator("target_weight_kg")
    @classmethod
    def check_target_weight(cls, value):
        if value is None:
            return None
        return _check_range("target_weight_kg", value, 0.0, LOAD_MAX_KG)

    @field_validator("actual_reps")
    @classmethod
    def check_actual_reps(cls, value: int) -> int:
        return _check_range("actual_reps", value, REPS_MIN, REPS_MAX)

    @field_validator("target_reps")
    @classmethod
    def check_target_reps(cls, value):
        if value is None:
            return None
        return _check_range("target_reps", value, 0, REPS_MAX)

    @field_validator("set_number")
    @classmethod
    def check_set_number(cls, value: int) -> int:
        return _check_range("set_number", value, SETS_MIN, SETS_MAX)

class WorkoutLogCreate(WorkoutLogBase):
    pass

class WorkoutLog(WorkoutLogBase):
    id: int
    user_id: int
    logged_at: datetime

    class Config:
        from_attributes = True

class WorkoutLogWithLocalTime(WorkoutLog):
    """A workout log plus the same instant rendered in the app timezone."""

    logged_at_local: Optional[datetime] = None


class TodayExerciseSummary(BaseModel):
    exercise_name: str
    sets_logged: int
    total_reps: int
    top_weight_kg: float
    last_logged_at: datetime
    last_logged_at_local: Optional[datetime] = None


class TodayWorkoutLogs(BaseModel):
    date: date
    timezone: str
    exercise_count: int
    set_count: int
    exercises: list[TodayExerciseSummary]
    logs: list[WorkoutLogWithLocalTime]


class CardioLogCreate(BaseModel):
    """One cardio block the trainee is logging.

    The kind, the duration and the intensity are checked against the catalogue
    here, so a request that never touched the screen cannot store an activity
    the app has no MET for, a zero-minute block, or an intensity that does not
    exist. The calories are not accepted from the client: the server computes
    them from the stored body weight.
    """

    kind: str
    duration_min: int
    distance_km: Optional[float] = None
    intensity: Optional[str] = "moderate"
    logged_at: Optional[datetime] = None

    @field_validator("kind")
    @classmethod
    def check_kind(cls, value: str) -> str:
        clean = cardio.normalize_kind(value)
        if clean is None:
            raise ValueError(
                "kind must be one of: " + ", ".join(sorted(cardio.CARDIO_KINDS))
            )
        return clean

    @field_validator("duration_min")
    @classmethod
    def check_duration(cls, value: int) -> int:
        return _check_range("duration_min", value, cardio.MIN_DURATION_MIN, cardio.MAX_DURATION_MIN)

    @field_validator("distance_km")
    @classmethod
    def check_distance(cls, value):
        if value is None:
            return None
        return _check_range("distance_km", value, 0.0, cardio.MAX_DISTANCE_KM)

    @field_validator("intensity")
    @classmethod
    def check_intensity(cls, value):
        if value is None:
            return "moderate"
        clean = str(value).strip().lower()
        if clean not in cardio.INTENSITIES:
            raise ValueError(
                "intensity must be one of: " + ", ".join(sorted(cardio.INTENSITIES))
            )
        return clean


class CardioLogOut(BaseModel):
    id: int
    user_id: int
    kind: str
    kind_name_ar: str = ""
    duration_min: int
    distance_km: Optional[float] = None
    intensity: str
    intensity_ar: str = ""
    calories_kcal: Optional[int] = None
    logged_at: datetime
    logged_at_local: Optional[datetime] = None

    class Config:
        from_attributes = True


class TodayCardio(BaseModel):
    """Today's cardio, as the dashboard and the session screen read it."""

    date: date
    timezone: str
    entry_count: int
    total_minutes: int
    total_distance_km: float
    burned_kcal: int
    logs: list[CardioLogOut]


class ChatMessage(BaseModel):
    role: str
    content: str

class ChatRequest(BaseModel):
    message: str
    history: list[ChatMessage] = []

class ProfileCreate(BodyFacts):
    """The profile a Supabase-authenticated user fills in after signing up."""
    full_name: Optional[str] = None
    phone_number: Optional[str] = None
    age: int
    weight_kg: float
    height_cm: float
    gender: str
    goal: GoalEnum
    activity_level: str
    lifestyle_activity: Optional[str] = None
    session_minutes: Optional[int] = None
    training_experience_months: int
    days_per_week: int
    role: Optional[str] = "client"
    coach_invite_code: Optional[str] = None
    # The kit the trainee picked at signup, as a JSON list of equipment keys.
    # Without it the planner cannot know the plan must be bodyweight only, and
    # a home trainee is handed a barbell they do not own.
    available_equipment: Optional[str] = None

    @field_validator("activity_level")
    @classmethod
    def check_activity_level(cls, value: str) -> str:
        return validate_activity_level(value)

    @field_validator("lifestyle_activity")
    @classmethod
    def check_lifestyle_activity(cls, value):
        return validate_lifestyle_activity(value)


class TransactionOut(BaseModel):
    id: int
    plan_id: str
    amount_cents: int
    currency: str
    payment_method: Optional[str] = None
    reference_number: Optional[str] = None
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


class AdminTransactionOut(TransactionOut):
    user_id: int
    user_email: Optional[str] = None
    user_full_name: Optional[str] = None
    reviewed_by: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    proof_url: Optional[str] = None
