from sqlalchemy import Column, Integer, String, Float, ForeignKey, Date, DateTime, Boolean, LargeBinary, Text, Time, func, UniqueConstraint
from sqlalchemy.orm import relationship
from .database import Base

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True)
    password_hash = Column(String)
    role = Column(String, default="client")  # "client" or "coach"
    coach_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    invite_code = Column(String, unique=True, nullable=True, index=True)
    age = Column(Integer)
    weight_kg = Column(Float)
    height_cm = Column(Float)
    gender = Column(String)
    goal = Column(String)
    activity_level = Column(String)
    # Newer activity model: habitual lifestyle only, with training counted from
    # days_per_week and session_minutes. activity_level stays for older rows.
    lifestyle_activity = Column(String, nullable=True)
    session_minutes = Column(Integer, nullable=True)
    training_experience_months = Column(Integer)
    days_per_week = Column(Integer)

    # Contact & Profile Info
    full_name = Column(String, nullable=True)
    phone_number = Column(String, nullable=True)

    # What a coach needs to program for a person rather than for a spreadsheet:
    # what hurts, what equipment they have, and when they can actually train.
    injuries = Column(Text, nullable=True)
    available_equipment = Column(Text, nullable=True)
    preferred_days = Column(String, nullable=True)
    preferred_times = Column(String, nullable=True)
    avatar_url = Column(String, nullable=True)

    # Supabase Auth identity (null for legacy local-password accounts)
    supabase_user_id = Column(String, unique=True, nullable=True, index=True)

    # Optional Coach Macro Overrides
    custom_calories = Column(Integer, nullable=True)
    custom_protein_g = Column(Float, nullable=True)
    custom_carbs_g = Column(Float, nullable=True)
    custom_fat_g = Column(Float, nullable=True)

    # Subscription & 24h AI Rate Limit Quota
    subscription_tier = Column(String, default="free")  # "free", "pro", "vip_coach"
    ai_messages_today = Column(Integer, default=0)
    last_ai_message_date = Column(Date, nullable=True)

    # Coach Specific Fields & Client Tracking
    is_coach_active = Column(Boolean, default=False)
    coach_bio = Column(String, nullable=True)
    coach_avatar_url = Column(String, nullable=True)
    # No rating system exists yet. The columns stay for old databases, but a
    # row must not invent a score: an empty value is the honest one.
    coach_rating = Column(Float, nullable=True)
    coach_rating_count = Column(Integer, nullable=True)
    coach_joined_date = Column(Date, nullable=True)
    subscription_expires_at = Column(Date, nullable=True)
    # The trainee plan's own end date. Kept apart from subscription_expires_at,
    # which is a coach's license: one column for both would let a 199-pound
    # trainee plan extend a coach's license by mistake.
    plan_expires_at = Column(Date, nullable=True)

    # The coach writes on its own only while this is null: a user who asked to
    # be left alone stays left alone.
    coach_notifications_opted_out_at = Column(DateTime, nullable=True)
    # Who may review the coach license queue. Set by hand, never by signup.
    is_admin = Column(Boolean, default=False, nullable=False)
    # Set by an admin: a suspended account is refused at the door, not deleted.
    is_suspended = Column(Boolean, default=False, nullable=False)
    # Last time this account was seen authenticated; NULL means never.
    last_seen_at = Column(DateTime, nullable=True)

    meals = relationship("Meal", back_populates="user")
    workout_logs = relationship("WorkoutLog", back_populates="user")
    check_ins = relationship("CheckIn", foreign_keys="[CheckIn.user_id]", back_populates="user")

class Meal(Base):
    __tablename__ = "meals"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    name = Column(String)
    calories = Column(Integer)
    protein_g = Column(Float)
    carbs_g = Column(Float)
    fat_g = Column(Float)
    date = Column(Date)
    user = relationship("User", back_populates="meals")
    items = relationship("MealItem", back_populates="meal")

class WorkoutLog(Base):
    __tablename__ = "workout_logs"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    exercise_name = Column(String, index=True)
    logged_at = Column(DateTime, default=func.now())
    target_weight_kg = Column(Float, nullable=True)
    target_reps = Column(Integer, nullable=True)
    actual_weight_kg = Column(Float)
    actual_reps = Column(Integer)
    set_number = Column(Integer)
    difficulty_rating = Column(String)
    user = relationship("User", back_populates="workout_logs")

class CardioLog(Base):
    """One cardio block a trainee actually did.

    The plan asks for a kind, a duration and an intensity; this row is what
    happened, including the distance when the activity has one. The energy the
    block cost is stored with it rather than recomputed on read: a body weight
    that changes next month must not rewrite what last week's session cost.
    """
    __tablename__ = "cardio_logs"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    kind = Column(String, nullable=False, index=True)
    duration_min = Column(Integer, nullable=False)
    distance_km = Column(Float, nullable=True)
    intensity = Column(String, nullable=False, default="moderate")
    calories_kcal = Column(Integer, nullable=True)
    logged_at = Column(DateTime, default=func.now())

    user = relationship("User")


class WeightEntry(Base):
    """One body-weight reading per user per local day.

    This is the history the expenditure estimate is built on: a single current
    weight cannot show a trend. measured_on is the app-local date, so a reading
    belongs to the day the user had it, not to the server's day.
    """
    __tablename__ = "weight_entries"
    __table_args__ = (
        UniqueConstraint("user_id", "measured_on", name="uq_weight_entries_user_day"),
    )
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    weight_kg = Column(Float, nullable=False)
    measured_on = Column(Date, nullable=False, index=True)
    created_at = Column(DateTime, default=func.now())

    user = relationship("User")


class CheckIn(Base):
    __tablename__ = "check_ins"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    coach_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    logged_at = Column(DateTime, default=func.now())
    weight_kg = Column(Float)
    sleep_hours = Column(Float, nullable=True)
    energy_rating = Column(Integer, nullable=True)  # 1-5 scale
    soreness_rating = Column(Integer, nullable=True)  # 1-5 scale
    client_notes = Column(String, nullable=True)
    coach_feedback = Column(String, nullable=True)

    user = relationship("User", foreign_keys=[user_id], back_populates="check_ins")



class Transaction(Base):
    """A payment attempt. Kept for the payment work that is not built yet.

    Nothing in the API creates or activates one today: checkout answers 503.
    """
    __tablename__ = "transactions"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    plan_id = Column(String, nullable=False)
    amount_cents = Column(Integer, nullable=False)
    currency = Column(String, default="EGP", nullable=False)
    payment_method = Column(String, nullable=True)
    reference_number = Column(String, nullable=True)
    status = Column(String, default="pending", nullable=False, index=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    user = relationship("User")


class Food(Base):
    """One Egyptian food with its macros per 100 g and its own portion units.

    Every row carries the source it was read from: a USDA FoodData Central entry,
    or (for dishes USDA does not publish) a weighted sum of USDA entries listed in
    components. Nothing here is a guessed number.
    """
    __tablename__ = "foods"
    id = Column(Integer, primary_key=True, index=True)
    name_ar = Column(String, unique=True, index=True, nullable=False)
    name_en = Column(String, nullable=False)
    aliases = Column(Text, default="[]")
    category = Column(String, index=True)
    kcal = Column(Float, nullable=False)
    protein_g = Column(Float, nullable=False)
    carbs_g = Column(Float, nullable=False)
    fat_g = Column(Float, nullable=False)
    fiber_g = Column(Float, nullable=False)
    units = Column(Text, default="[]")
    source_type = Column(String, nullable=False)
    source_url = Column(String, nullable=False)
    source_note = Column(Text, nullable=True)
    components = Column(Text, default="[]")

    items = relationship("MealItem", back_populates="food")


class MealItem(Base):
    """What one logged meal was made of, in grams and macros.

    The meal row keeps the day total the dashboard and the coach read; the items
    keep the detail, so "طبق كشري ونص فرخة" can be shown and corrected later.
    """
    __tablename__ = "meal_items"
    id = Column(Integer, primary_key=True, index=True)
    meal_id = Column(Integer, ForeignKey("meals.id"), index=True, nullable=False)
    food_id = Column(Integer, ForeignKey("foods.id"), index=True, nullable=False)
    quantity = Column(Float, nullable=False)
    unit = Column(String, nullable=False)
    grams = Column(Float, nullable=False)
    kcal = Column(Float, nullable=False)
    protein_g = Column(Float, nullable=False)
    carbs_g = Column(Float, nullable=False)
    fat_g = Column(Float, nullable=False)
    fiber_g = Column(Float, default=0.0)
    raw_text = Column(String, nullable=True)

    meal = relationship("Meal", back_populates="items")
    food = relationship("Food", back_populates="items")


class CoachMessage(Base):
    """One message the coach decided to send, and why it decided that.

    Pending rows are the coach's plan for today; sent rows are what the user
    actually received. A cancelled row keeps its reason, so "why did I not get a
    message" is answerable instead of a mystery.
    """
    __tablename__ = "coach_messages"
    __table_args__ = (
        UniqueConstraint("user_id", "dedupe_key", name="uq_coach_messages_user_key"),
    )
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    kind = Column(String, nullable=False, index=True)
    status = Column(String, default="pending", nullable=False, index=True)
    body = Column(Text, nullable=False)
    reason = Column(String, nullable=False)
    data = Column(Text, default="{}")
    for_date = Column(Date, nullable=False, index=True)
    dedupe_key = Column(String, nullable=False)
    scheduled_for = Column(DateTime, nullable=False)
    sent_at = Column(DateTime, nullable=True)
    cancelled_reason = Column(String, nullable=True)
    # When the user actually looked at it. NULL means it is still unread, which
    # is what the bell counts; a sent message is not a read one.
    read_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=func.now())

    user = relationship("User")


class CoachInvite(Base):
    """One invite code, one trainee.

    A shared per-coach code told the coach nothing about who used it and could
    not be revoked. Each row here belongs to one coach, is good for one trainee,
    and says who used it and when.
    """
    __tablename__ = "coach_invites"
    id = Column(Integer, primary_key=True, index=True)
    coach_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    code = Column(String, unique=True, nullable=False, index=True)
    status = Column(String, default="unused", nullable=False)  # unused / used / revoked
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=func.now())
    used_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    used_at = Column(DateTime, nullable=True)


class CoachLicenseCode(Base):
    """One license code, one coach.

    The owner mints these from the admin console; a coach spends one to switch
    their license on. The row remembers who spent it and when, which is what
    makes "one code, one coach" a fact in the database rather than a promise in
    a screen.
    """
    __tablename__ = "coach_license_codes"
    id = Column(Integer, primary_key=True, index=True)
    code = Column(String, unique=True, nullable=False, index=True)
    status = Column(String, default="unused", nullable=False)  # unused / used / revoked
    plan_months = Column(Integer, nullable=False, default=1)
    note = Column(String, nullable=True)
    created_by_admin_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=func.now())
    used_by_coach_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    used_at = Column(DateTime, nullable=True)


class CoachPaymentRequest(Base):
    """One manual transfer a coach says they made, and what an admin did with it.

    There is no gateway: the coach transfers to the number the owner published,
    types the reference, and an admin approves it. The row keeps the amount and
    the plan at the moment of asking, so a later price change never rewrites
    what the coach agreed to pay.
    """
    __tablename__ = "coach_payment_requests"
    id = Column(Integer, primary_key=True, index=True)
    coach_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    plan_months = Column(Integer, nullable=False, default=1)
    amount_egp = Column(Integer, nullable=False)
    method = Column(String, nullable=False)  # instapay / vodafone_cash
    reference = Column(String, nullable=False)
    proof_url = Column(String, nullable=True)
    status = Column(String, nullable=False, default="pending", index=True)
    created_at = Column(DateTime, default=func.now())
    reviewed_at = Column(DateTime, nullable=True)
    reviewed_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    rejection_reason = Column(Text, nullable=True)

    coach = relationship("User", foreign_keys=[coach_id])


class AppSetting(Base):
    """One setting the owner can change from the admin page.

    Prices and transfer numbers live here first and fall back to the environment,
    so changing a number does not need a deploy.
    """
    __tablename__ = "app_settings"
    key = Column(String, primary_key=True)
    value = Column(String, nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    updated_by = Column(Integer, ForeignKey("users.id"), nullable=True)


class CoachLicenseLog(Base):
    """Every license change an admin made by hand, and the reason they gave.

    The payment queue records the transfers; this records the times an admin
    turned a license on, extended it, or took it away without a transfer.
    """
    __tablename__ = "coach_license_log"
    id = Column(Integer, primary_key=True, index=True)
    coach_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    action = Column(String, nullable=False)  # activate / extend / cancel
    months = Column(Integer, nullable=True)
    reason = Column(Text, nullable=False)
    admin_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=func.now())
    expires_at = Column(Date, nullable=True)

    coach = relationship("User", foreign_keys=[coach_id])


class CoachNote(Base):
    """The coach's plan and running notes for one trainee.

    Check-ins carry the trainee's own report and a single feedback line; a real
    program needs somewhere of its own, and it belongs to the coach, not to the
    week it was written in.
    """
    __tablename__ = "coach_notes"
    id = Column(Integer, primary_key=True, index=True)
    coach_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    client_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    plan = Column(Text, nullable=True)
    note = Column(Text, nullable=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    __table_args__ = (UniqueConstraint("coach_id", "client_id", name="uq_coach_note_pair"),)


class RamadanSettings(Base):
    """One user's Ramadan day: their times, their choice, and whether it is on.

    Nothing here is filled in by the app: the mode is off until the user turns
    it on, and the times are the ones they set. A row exists only because they
    asked for one.
    """
    __tablename__ = "ramadan_settings"
    __table_args__ = (
        UniqueConstraint("user_id", name="uq_ramadan_settings_user"),
    )
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    enabled = Column(Boolean, default=True, nullable=False)
    fasting = Column(Boolean, default=True, nullable=False)
    suhoor_time = Column(Time, nullable=False)
    fajr_time = Column(Time, nullable=False)
    iftar_time = Column(Time, nullable=False)
    training_timing = Column(String, default="after_iftar", nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    user = relationship("User")


class PlanPaymentRequest(Base):
    """One transfer a trainee says they made, and what an admin did with it.

    The plan, the amount and the month are copied onto the row at the moment of
    asking: a price change next month must not rewrite what this person agreed
    to pay. The image lives here too, so a proof can never point at a file that
    was overwritten or deleted.
    """
    __tablename__ = "plan_payment_requests"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    plan_id = Column(String, nullable=False)
    plan_label = Column(String, nullable=False)
    amount_egp = Column(Integer, nullable=False)
    months = Column(Integer, nullable=False, default=1)
    status = Column(String, nullable=False, default="pending", index=True)
    proof_image = Column(LargeBinary, nullable=True)
    proof_mime = Column(String, nullable=True)
    proof_filename = Column(String, nullable=True)
    proof_size = Column(Integer, nullable=True)
    note = Column(Text, nullable=True)
    created_at = Column(DateTime, default=func.now())
    reviewed_at = Column(DateTime, nullable=True)
    reviewed_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    rejection_reason = Column(Text, nullable=True)
    starts_at = Column(Date, nullable=True)
    expires_at = Column(Date, nullable=True)


class PlanSubscriptionLog(Base):
    """Every plan an admin turned on, and the transfer it was turned on for.

    The request rows answer "what is waiting for me"; this answers "what did I
    sell, and when", which is the question asked months later.
    """
    __tablename__ = "plan_subscription_log"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    plan_id = Column(String, nullable=False)
    plan_label = Column(String, nullable=False)
    action = Column(String, nullable=False)  # activate / extend
    months = Column(Integer, nullable=True)
    amount_egp = Column(Integer, nullable=True)
    reason = Column(Text, nullable=False)
    admin_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    payment_request_id = Column(Integer, ForeignKey("plan_payment_requests.id"), nullable=True)
    starts_at = Column(Date, nullable=True)
    expires_at = Column(Date, nullable=True)
    created_at = Column(DateTime, default=func.now())
