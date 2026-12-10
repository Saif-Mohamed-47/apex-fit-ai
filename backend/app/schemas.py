from pydantic import BaseModel, field_validator
from typing import Optional
from datetime import date, datetime
from enum import Enum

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

class UserBase(BaseModel):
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

MIN_PASSWORD_LENGTH = 8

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


class ChatMessage(BaseModel):
    role: str
    content: str

class ChatRequest(BaseModel):
    message: str
    history: list[ChatMessage] = []

class ProfileCreate(BaseModel):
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


