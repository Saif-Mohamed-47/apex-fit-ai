from fastapi import FastAPI, Depends, HTTPException, status, Query, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
import re
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import date, datetime
import json
import logging
from typing import Optional
import os
import secrets
from . import models, schemas, database, auth, workout, nutrition, adaptive, ai_chat, coach, coach_billing, admin_portal, checkin, clock, ratelimit, user_level, expenditure, cardio, entitlements
from .data import equipment as equipment_catalog
from .payments import routes as payment_routes
from .payments import plan_payments, coach_licenses
from .supabase_routes import router as supabase_router
from .nutrition_routes import router as nutrition_router
from .nutrition_seed import ensure_seeded
from .notifications import router as notifications_router
from . import notifications
from .ramadan import router as ramadan_router
from .ping import router as ping_router
from .database import engine, get_db
from .ai.failover import AllProvidersFailedError, QUOTA_EXHAUSTED_MESSAGE, failures_are_all_quota

# Uvicorn configures its own loggers and leaves the root logger at WARNING, so
# this app's INFO lines (which provider and model answered, which provider was
# skipped) never reached the log, and a failed coach request had no trace of
# where it went. One basicConfig makes them visible; LOG_LEVEL tunes it.
logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)

logger = logging.getLogger(__name__)

# Outside production the app may create its own tables so a fresh clone runs
# without a migration step. In production the migrations own the schema: the
# entrypoint runs `alembic upgrade head` before anything listens, and a table
# invented at import time makes the next migration fail on a table that is
# already there — which is how a deploy took the service down.
if not database.IS_PRODUCTION:
    models.Base.metadata.create_all(bind=engine)
ensure_seeded()

app = FastAPI()

# The screens are Arabic. Pydantic's own messages are English sentences about
# field names, and they were reaching the user as-is, so every refused request
# answers with one Arabic sentence naming the field and what it needs.
FIELD_LABELS_AR = {
    "age": "السن",
    "weight_kg": "الوزن",
    "height_cm": "الطول",
    "gender": "النوع",
    "goal": "الهدف",
    "activity_level": "مستوى النشاط",
    "lifestyle_activity": "النشاط اليومي",
    "session_minutes": "مدة الجلسة",
    "training_experience_months": "شهور الخبرة في التمرين",
    "days_per_week": "أيام التمرين في الأسبوع",
    "email": "الإيميل",
    "password": "كلمة المرور",
    "full_name": "الاسم",
    "phone_number": "رقم الموبايل",
    "sleep_hours": "ساعات النوم",
    "energy_rating": "تقييم الطاقة",
    "soreness_rating": "تقييم شد العضلات",
    "actual_weight_kg": "الوزن المستخدم",
    "target_weight_kg": "الوزن المستهدف",
    "actual_reps": "عدد التكرارات",
    "target_reps": "التكرارات المستهدفة",
    "set_number": "رقم المجموعة",
    "exercise_name": "اسم التمرين",
    "difficulty_rating": "تقييم صعوبة المجموعة",
    "code": "الكود",
    "message": "الرسالة",
    "items": "الأكل",
    "text": "النص",
    "kind": "نوع الكارديو",
    "duration_min": "مدة الكارديو",
    "distance_km": "المسافة",
    "intensity": "شدة الكارديو",
}


def _arabic_validation_message(error: dict) -> str:
    location = [str(part) for part in error.get("loc", ()) if part != "body"]
    field = location[-1] if location else ""
    label = FIELD_LABELS_AR.get(field, field or "البيانات")
    message = str(error.get("msg", ""))
    kind = str(error.get("type", ""))

    between = re.search(r"between (-?[\d.]+) and (-?[\d.]+)", message)
    if between:
        return f"{label} لازم يكون بين {between.group(1)} و {between.group(2)}."
    if kind == "missing":
        return f"{label} مطلوب."
    if "valid number" in message or "valid integer" in message or kind.startswith(("int", "float")):
        return f"{label} لازم يكون رقم."
    if kind.startswith("enum") or "one of" in message:
        return f"{label} مش من القيم المسموح بيها."
    return f"{label}: القيمة دي مش مقبولة."


@app.exception_handler(RequestValidationError)
async def validation_error_in_arabic(request: Request, exc: RequestValidationError):
    errors = exc.errors()
    first = errors[0] if errors else {}
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        # errors carries the raised ValueError objects in ctx, which are not JSON.
        content={"detail": _arabic_validation_message(first), "errors": jsonable_encoder(errors)},
    )

app.include_router(coach.router)
app.include_router(coach_billing.router)
app.include_router(admin_portal.router)
app.include_router(checkin.router)
app.include_router(supabase_router)
app.include_router(payment_routes.router)
app.include_router(plan_payments.router)
app.include_router(coach_licenses.router)
app.include_router(nutrition_router)
app.include_router(notifications_router)
app.include_router(ramadan_router)
app.include_router(ping_router)

@app.post("/login", response_model=schemas.Token)
def login(
    request: Request,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    email = (form_data.username or "").strip().lower()

    # Brute-force protection: 10 attempts per address+email per 15 minutes.
    ratelimit.enforce(
        ratelimit.login_limiter,
        ratelimit.client_key(request, email),
        "محاولات دخول كتير في وقت قصير. استنى شوية وجرب تاني.",
    )

    user = db.query(models.User).filter(func.lower(models.User.email) == email).first()
    if not user or not user.password_hash or not auth.verify_password(form_data.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    access_token = auth.create_access_token(data={"sub": user.email})
    return {"access_token": access_token, "token_type": "bearer"}

@app.post("/users/", response_model=schemas.User)
def create_user(request: Request, user: schemas.UserCreate, db: Session = Depends(get_db)):
    # Signup spam protection: 5 new accounts per address per hour.
    ratelimit.enforce(
        ratelimit.signup_limiter,
        ratelimit.client_key(request),
        "عدد كبير من محاولات إنشاء الحساب. جرب تاني بعد شوية.",
    )

    db_user = db.query(models.User).filter(func.lower(models.User.email) == user.email).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Email already registered")

    coach_id = None
    invite = None
    if user.coach_invite_code and user.coach_invite_code.strip():
        code_clean = user.coach_invite_code.strip().upper()
        invite = db.query(models.CoachInvite).filter(
            models.CoachInvite.code == code_clean,
            models.CoachInvite.status == "unused",
        ).first()
        if not invite:
            raise HTTPException(status_code=400, detail="كود المدرب غير صحيح أو مستخدم قبل كده. اطلب كود جديد من مدربك.")
        coach_id = invite.coach_id

    hashed_password = auth.get_password_hash(user.password)
    user_data = user.dict(exclude={"password", "email", "coach_invite_code"})
    # Signing up makes a trainee; the coach role is granted by an admin.
    user_data["role"] = "client"
    # A coach link comes from a code, never from an id typed into the body, and
    # following a coach is a paid (pro) feature: a brand-new account is free, so
    # it cannot take a code here. The code is left unused for the dashboard,
    # where it works the moment the plan is on.
    if coach_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=entitlements.refusal("coach_followup"),
        )
    user_data["coach_id"] = None
    user_data["coach_joined_date"] = None

    new_user = models.User(email=user.email, password_hash=hashed_password, **user_data)
    db.add(new_user)
    # Flushed, not committed: the code and the coach's notice belong to the same
    # transaction as the link, so a failed signup leaves neither behind.
    db.flush()

    if invite is not None:
        invite.status = "used"
        invite.used_by_user_id = new_user.id
        invite.used_at = datetime.utcnow()
        coach = db.query(models.User).filter(models.User.id == invite.coach_id).first()
        if coach is not None:
            db.add(notifications.trainee_joined_message(coach, new_user, invite.id))

    db.commit()
    db.refresh(new_user)

    return new_user

PROFILE_FIELDS = (
    "age", "weight_kg", "height_cm", "gender", "goal", "activity_level",
    "training_experience_months", "days_per_week",
)


@app.put("/users/me/training-profile", response_model=schemas.User)
def update_training_profile(
    payload: schemas.TrainingProfileUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    """Saves the training facts the trainee owns, and nobody else can edit.

    These are what a coach programs from: a bad knee, the kit they actually have,
    and the days they can show up. Every field is optional so a partial save does
    not wipe the rest.
    """
    for field in ("injuries", "available_equipment", "preferred_days", "preferred_times", "avatar_url"):
        value = getattr(payload, field)
        if value is not None:
            setattr(current_user, field, value.strip() or None)
    db.commit()
    db.refresh(current_user)
    return current_user


@app.get("/me/entitlements")
def get_my_entitlements(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    """What this account may use right now, and what it would take to open more.

    The screens read this instead of guessing from a tier string, so a lock and
    the subscribe button beside it always agree with the server.
    """
    state = entitlements.subscription_state(current_user, db)
    return {
        "subscription": state,
        "features": entitlements.features_for(current_user, db),
        "levels": entitlements.LEVEL_LABELS,
        "prices_egp": entitlements.LEVEL_PRICES_EGP,
        "ai_daily_limit": entitlements.ai_daily_limit(current_user, db),
        "ai_messages_today": current_user.ai_messages_today or 0,
    }


@app.get("/users/me", response_model=schemas.User)
def get_me(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    # A Supabase identity with no app profile yet is a normal state: the person
    # signed up and the app sends them to onboarding. Answering with the
    # half-built row would fail the response model and come back as a 500, so
    # the screen that was supposed to open never does.
    missing = [name for name in PROFILE_FIELDS if getattr(current_user, name, None) in (None, "")]
    if missing:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "profile_required", "email": current_user.email, "missing": missing},
        )

    current_user.ai_daily_limit = entitlements.ai_daily_limit(current_user)

    # The displayed level needs the logged training as well as the months, so it
    # is resolved here rather than derived from the row.
    level = user_level.compute_user_level(current_user, db)
    current_user.training_level = level["level"]
    current_user.training_level_basis = level["basis"]
    current_user.training_level_detail = level
    return current_user

@app.get("/nutrition-target/")
def get_nutrition_target(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    # Cardio done today raises today's budget, and the screen needs both
    # numbers: the target the plan set and the target after the session.
    _, cardio_logs = _cardio_totals(db, current_user)
    cardio_burned = sum(log.calories_kcal or 0 for log in cardio_logs)
    cardio_block = {
        "burned_kcal": cardio_burned,
        "minutes": sum(log.duration_min or 0 for log in cardio_logs),
        "entries": len(cardio_logs),
    }

    if current_user.custom_calories and current_user.custom_protein_g:
        return {
            "protein_g": round(current_user.custom_protein_g),
            "carbs_g": round(current_user.custom_carbs_g or 0),
            "fat_g": round(current_user.custom_fat_g or 0),
            "target_calories": round(current_user.custom_calories),
            "adjusted_target_calories": round(current_user.custom_calories) + cardio_burned,
            "cardio": cardio_block,
            "is_custom_coach_override": True,
            # The day the server counts in: the screen reads meals for this date,
            # never for the device's own idea of today.
            "today": clock.app_today().isoformat(),
        }

    level = user_level.compute_user_level(current_user, db)

    # A measured expenditure only replaces the estimate when the guards pass.
    measured = expenditure.estimate_measured_expenditure(db, current_user)

    target = nutrition.safe_calculate_macros(
        current_user.weight_kg,
        current_user.age,
        current_user.height_cm,
        current_user.gender,
        current_user.activity_level,
        current_user.goal,
        user_id=current_user.id,
        level=level["level"],
        days_per_week=current_user.days_per_week or 0,
        lifestyle_activity=current_user.lifestyle_activity,
        session_minutes=current_user.session_minutes,
        measured_expenditure_kcal=(
            measured["expenditure_kcal"] if measured["available"] else None
        ),
    )
    target["is_custom_coach_override"] = False
    target["today"] = clock.app_today().isoformat()
    target["training_level"] = level["level"]
    target["training_level_basis"] = level["basis"]
    target["measured_expenditure"] = measured
    target["cardio"] = cardio_block
    # A trainee who has just run for twenty minutes has that much more room
    # today. The base target stays visible, so the raise is never invisible.
    target["adjusted_target_calories"] = int(round(target["target_calories"])) + cardio_burned
    return target


@app.get("/workout-recommendation/")
def get_recommendation(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    # The kit the trainee says they have decides what the plan may use. An
    # account that never filled the field keeps the full-gym plan it had.
    available = equipment_catalog.normalize_equipment(current_user.available_equipment)
    rec = workout.get_workout_recommendation(
        current_user.training_experience_months,
        current_user.days_per_week,
        current_user.gender,
        goal=current_user.goal,
        available_equipment=available,
    )

    # Calculate today's focus day index
    today_focus_index = workout.get_todays_focus_day_index(current_user.id, db, rec["schedule"])

    return {
        "split": rec["split"],
        "programme_level": rec["level"],
        "schedule": rec["schedule"],
        "today_focus_index": today_focus_index,
        # Which goal shaped the cardio block, so the screen can say why the
        # block is ten minutes for one trainee and thirty for another.
        "cardio_goal": rec.get("cardio_goal"),
        # What the plan was allowed to use, and how many movements were swapped
        # for something the trainee can actually do.
        "equipment": sorted(available) if available else [],
        "equipment_known": available is not None,
        "equipment_swaps": rec.get("equipment_swaps", 0),
    }


@app.get("/equipment/")
def get_equipment_catalog(
    current_user: models.User = Depends(auth.get_current_user)
):
    """The kit picker: every equipment key, grouped the way the screen shows it."""
    return equipment_catalog.catalog_payload()


@app.get("/users/me/equipment")
def get_my_equipment(
    current_user: models.User = Depends(auth.get_current_user)
):
    """What this trainee's saved value means, plus the catalogue to edit it.

    The saved field is free text from the coach portal's first version, so the
    screen gets the parsed keys instead of guessing at the words. known is False
    when nothing was saved or the text could not be read, which the planner
    treats as a full gym.
    """
    raw = current_user.available_equipment
    keys = equipment_catalog.normalize_equipment(raw)
    return {
        "raw": raw,
        "keys": sorted(keys) if keys else [],
        "known": keys is not None,
        "catalog": equipment_catalog.catalog_payload(),
    }


@app.get("/cardio-kinds/")
def get_cardio_kinds(
    current_user: models.User = Depends(auth.get_current_user)
):
    """Every activity the trainee can log, with its label and distance flag."""
    return cardio.kinds_payload()

@app.get("/meals/", response_model=list[schemas.Meal])
def get_meals(
    date_param: date = Query(None, alias="date"),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    query = db.query(models.Meal).filter(models.Meal.user_id == current_user.id)
    if date_param:
        query = query.filter(models.Meal.date == date_param)
    else:
        query = query.filter(models.Meal.date == clock.app_today())
    return query.all()

@app.post("/meals/", response_model=schemas.Meal)
def create_meal(
    meal: schemas.MealCreate, 
    db: Session = Depends(get_db), 
    current_user: models.User = Depends(auth.get_current_user)
):
    new_meal = models.Meal(**meal.dict(), user_id=current_user.id)
    db.add(new_meal)
    db.commit()
    db.refresh(new_meal)
    return new_meal

@app.post("/weight-entries/", response_model=schemas.WeightEntry, status_code=status.HTTP_201_CREATED)
def create_weight_entry(
    entry: schemas.WeightEntryCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    """Record a body-weight reading, one per local day.

    A reading on a day that already has one replaces it. A reading that jumps
    several kilos from the previous one is refused rather than stored, unless
    the user confirmed that one reading after seeing the warning.
    """
    measured_on = entry.measured_on or clock.app_today()
    if measured_on > clock.app_today():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                f"التاريخ اللي اخترته ({clock.arabic_date(measured_on)}) لسه مجاش. "
                "سجّل وزن النهاردة، أو ارجع لتاريخ فات."
            ),
        )

    problem = expenditure.check_new_weight_entry(
        db,
        current_user.id,
        entry.weight_kg,
        measured_on,
        confirm_jump=entry.confirm_weight_jump,
    )
    if problem:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=problem)

    existing = (
        db.query(models.WeightEntry)
        .filter(models.WeightEntry.user_id == current_user.id)
        .filter(models.WeightEntry.measured_on == measured_on)
        .first()
    )
    if existing:
        existing.weight_kg = entry.weight_kg
        record = existing
    else:
        record = models.WeightEntry(
            user_id=current_user.id,
            weight_kg=entry.weight_kg,
            measured_on=measured_on,
        )
        db.add(record)

    latest = (
        db.query(models.WeightEntry)
        .filter(models.WeightEntry.user_id == current_user.id)
        .order_by(models.WeightEntry.measured_on.desc())
        .first()
    )
    if latest is None or latest.measured_on <= measured_on:
        # The current weight the rest of the app reads follows the newest reading.
        current_user.weight_kg = entry.weight_kg

    db.commit()
    db.refresh(record)
    return record


@app.get("/weight-entries/", response_model=list[schemas.WeightEntry])
def list_weight_entries(
    limit: int = Query(30, gt=0, le=365),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    return (
        db.query(models.WeightEntry)
        .filter(models.WeightEntry.user_id == current_user.id)
        .order_by(models.WeightEntry.measured_on.desc())
        .limit(limit)
        .all()
    )


@app.post("/workout-logs/", response_model=schemas.WorkoutLog, status_code=status.HTTP_201_CREATED)
def create_workout_log(
    log: schemas.WorkoutLogCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    new_log = models.WorkoutLog(**log.dict(), user_id=current_user.id)
    db.add(new_log)
    db.commit()
    db.refresh(new_log)
    return new_log

@app.get("/workout-logs/today", response_model=schemas.TodayWorkoutLogs)
def get_todays_workout_logs(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    """Every set the user logged today, in one call, in the app timezone.

    Saves the client a request per exercise: it can count what is already logged
    and render today's progress from one response.
    """
    today = clock.app_today()
    day_start, day_end = clock.app_day_bounds_utc(today)
    logs = (
        db.query(models.WorkoutLog)
        .filter(models.WorkoutLog.user_id == current_user.id)
        .filter(models.WorkoutLog.logged_at >= day_start)
        .filter(models.WorkoutLog.logged_at < day_end)
        .order_by(models.WorkoutLog.logged_at.asc(), models.WorkoutLog.id.asc())
        .all()
    )

    by_exercise = {}
    for log in logs:
        summary = by_exercise.get(log.exercise_name)
        if summary is None:
            summary = {
                "exercise_name": log.exercise_name,
                "sets_logged": 0,
                "total_reps": 0,
                "top_weight_kg": 0.0,
                "last_logged_at": log.logged_at,
            }
            by_exercise[log.exercise_name] = summary
        summary["sets_logged"] += 1
        summary["total_reps"] += log.actual_reps or 0
        summary["top_weight_kg"] = max(summary["top_weight_kg"], log.actual_weight_kg or 0.0)
        if log.logged_at > summary["last_logged_at"]:
            summary["last_logged_at"] = log.logged_at

    # logged_at stays the stored UTC value; logged_at_local is the same instant
    # rendered in the app timezone, so the client prints a time the server chose.
    serialized_logs = []
    for log in logs:
        item = schemas.WorkoutLogWithLocalTime.model_validate(log)
        item.logged_at_local = clock.to_app_datetime(log.logged_at)
        serialized_logs.append(item)

    exercises = list(by_exercise.values())
    for summary in exercises:
        summary["last_logged_at_local"] = clock.to_app_datetime(summary["last_logged_at"])

    return {
        "date": today,
        "timezone": clock.APP_TIMEZONE,
        "exercise_count": len(by_exercise),
        "set_count": len(logs),
        "exercises": exercises,
        "logs": serialized_logs,
    }


@app.get("/workout-logs/progress/{exercise_name}")
def get_exercise_progress(
    exercise_name: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
    _analytics_feature: models.User = Depends(entitlements.require_feature("analytics")),
):
    from sqlalchemy import func
    
    # Query logs for this user/exercise, group by date, find max weight per date
    progress = (
        db.query(
            func.date(models.WorkoutLog.logged_at).label("date"),
            func.max(models.WorkoutLog.actual_weight_kg).label("max_weight_kg")
        )
        .filter(models.WorkoutLog.user_id == current_user.id)
        .filter(models.WorkoutLog.exercise_name == exercise_name)
        .group_by(func.date(models.WorkoutLog.logged_at))
        .order_by(func.date(models.WorkoutLog.logged_at).asc())
        .limit(20)
        .all()
    )
    
    return [{"date": str(p.date), "max_weight_kg": p.max_weight_kg} for p in progress]

@app.get("/workout-logs/history/{exercise_name}", response_model=list[schemas.WorkoutLog])
def get_workout_history(
    exercise_name: str,
    limit: int = Query(10, gt=0),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    return (
        db.query(models.WorkoutLog)
        .filter(models.WorkoutLog.user_id == current_user.id)
        .filter(models.WorkoutLog.exercise_name == exercise_name)
        .order_by(models.WorkoutLog.logged_at.desc())
        .limit(limit)
        .all()
    )

@app.get("/workout-recommendation/adaptive/{exercise_name}")
def get_adaptive_recommendation_endpoint(
    exercise_name: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
    _plan_feature: models.User = Depends(entitlements.require_feature("adaptive_plan")),
):
    return adaptive.get_adaptive_recommendation(current_user.id, exercise_name, db)

def _cardio_totals(db: Session, current_user: models.User, day=None):
    """Every cardio block the trainee logged on one app day, with its totals."""
    day = day or clock.app_today()
    day_start, day_end = clock.app_day_bounds_utc(day)
    logs = (
        db.query(models.CardioLog)
        .filter(models.CardioLog.user_id == current_user.id)
        .filter(models.CardioLog.logged_at >= day_start)
        .filter(models.CardioLog.logged_at < day_end)
        .order_by(models.CardioLog.logged_at.asc(), models.CardioLog.id.asc())
        .all()
    )
    return day, logs


def _serialize_cardio(log: models.CardioLog) -> schemas.CardioLogOut:
    item = schemas.CardioLogOut.model_validate(log)
    item.kind_name_ar = cardio.kind_name_ar(log.kind)
    item.intensity_ar = cardio.INTENSITIES[cardio.normalize_intensity(log.intensity)]["name_ar"]
    item.logged_at_local = clock.to_app_datetime(log.logged_at)
    return item


@app.post("/cardio-logs/", response_model=schemas.CardioLogOut, status_code=status.HTTP_201_CREATED)
def create_cardio_log(
    log: schemas.CardioLogCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    """Log one cardio block and the energy it cost at this trainee's weight.

    A trainee with no stored weight still gets the row; it just carries no
    calorie figure, because a number would have to be invented.
    """
    new_log = models.CardioLog(
        user_id=current_user.id,
        kind=log.kind,
        duration_min=log.duration_min,
        distance_km=log.distance_km,
        intensity=log.intensity or "moderate",
        calories_kcal=cardio.kcal_burned(
            log.kind, log.duration_min, current_user.weight_kg, log.intensity
        ),
        **({"logged_at": log.logged_at} if log.logged_at else {}),
    )
    db.add(new_log)
    db.commit()
    db.refresh(new_log)
    return _serialize_cardio(new_log)


@app.get("/cardio-logs/today", response_model=schemas.TodayCardio)
def get_todays_cardio(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    day, logs = _cardio_totals(db, current_user)
    return {
        "date": day,
        "timezone": clock.APP_TIMEZONE,
        "entry_count": len(logs),
        "total_minutes": sum(log.duration_min or 0 for log in logs),
        "total_distance_km": round(sum(log.distance_km or 0.0 for log in logs), 1),
        "burned_kcal": sum(log.calories_kcal or 0 for log in logs),
        "logs": [_serialize_cardio(log) for log in logs],
    }


@app.get("/cardio-logs/", response_model=list[schemas.CardioLogOut])
def list_cardio_logs(
    limit: int = Query(20, gt=0, le=100),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    logs = (
        db.query(models.CardioLog)
        .filter(models.CardioLog.user_id == current_user.id)
        .order_by(models.CardioLog.logged_at.desc(), models.CardioLog.id.desc())
        .limit(limit)
        .all()
    )
    return [_serialize_cardio(log) for log in logs]


@app.delete("/cardio-logs/{log_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_cardio_log(
    log_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    """Remove one of the trainee's own cardio rows; anyone else's is a 404."""
    log = (
        db.query(models.CardioLog)
        .filter(models.CardioLog.id == log_id)
        .filter(models.CardioLog.user_id == current_user.id)
        .first()
    )
    if log is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="السجل ده مش موجود.")
    db.delete(log)
    db.commit()
    return None


FREE_DAILY_AI_LIMIT = 5


def _has_unlimited_ai(current_user: models.User, db: Optional[Session] = None) -> bool:
    """Whether this account is past the free daily wall.

    The decision belongs to entitlements, not to this function: a plan that
    ended yesterday is back on the free quota, and the chat has to agree with
    the food screen about who is paying.
    """
    return entitlements.level_for(current_user, db) != "free"


def check_ai_quota(current_user: models.User, db: Session):
    """Refuses a chat request when today's allowance is gone.

    Every level has a daily number (3 free, 200 paid), and the day is the app's
    own day, so the count resets at midnight in Cairo rather than at the
    server's midnight. Only checks; the message is counted by `consume_ai_quota`
    once the model has actually answered, so a failed call never costs a
    message.
    """
    limit = entitlements.ai_daily_limit(current_user, db)

    today = clock.app_today()
    if current_user.last_ai_message_date != today:
        current_user.ai_messages_today = 0
        current_user.last_ai_message_date = today
        db.commit()

    used = current_user.ai_messages_today or 0
    if used >= limit:
        level = entitlements.level_for(current_user, db)
        next_level = "smart" if level == "free" else "pro"
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "ai_quota_exhausted",
                "level": level,
                "limit": limit,
                "used": used,
                "required_level": next_level,
                "price_egp": entitlements.LEVEL_PRICES_EGP[next_level],
                "message": (
                    f"خلصت رسايل الكوتش النهاردة ({used}/{limit}). الكوتة بتتجدد بكرة الصبح، "
                    f"أو افتح باقة {entitlements.LEVEL_LABELS[next_level]} "
                    f"بـ {entitlements.LEVEL_PRICES_EGP[next_level]} جنيه في الشهر وكلّم الكوتش من غير حد."
                ),
            },
        )


def consume_ai_quota(user_id: int, db: Session):
    """Counts one answered AI message for the user, in the app timezone's day."""
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if user is None:
        return

    today = clock.app_today()
    if user.last_ai_message_date != today:
        user.ai_messages_today = 0
        user.last_ai_message_date = today
    user.ai_messages_today = (user.ai_messages_today or 0) + 1
    db.commit()

@app.post("/chat/")
async def chat_with_coach_endpoint(
    request: schemas.ChatRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    # "بطّل تبعتلي" is the user's own instruction and outranks the model: it is
    # answered here, before the quota is touched, so a stopped feed is always
    # confirmed even when the coach is unavailable.
    control_reply = notifications.handle_control_phrase(db, current_user, request.message)
    if control_reply:
        return {"reply": control_reply}

    check_ai_quota(current_user, db)
    try:
        reply = await ai_chat.chat_with_coach(
            user_message=request.message, 
            conversation_history=request.history, 
            user=current_user, 
            db=db
        )
    except AllProvidersFailedError as exc:
        # Every provider is down, rate-limited or out of quota. Never dress this
        # up as a coach answer, and say which of the two it was: a free tier that
        # ran out is not a broken app.
        logger.error("Coach chat failed for user %s: %s", current_user.id, exc)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=QUOTA_EXHAUSTED_MESSAGE if failures_are_all_quota(exc)
            else "الخدمة مشغولة دلوقتي، جرّب تاني بعد شوية."
        ) from exc
    except Exception as exc:
        # The user only ever sees a short sentence, so the real cause has to reach
        # the log or the failure is undiagnosable.
        logger.exception("Coach chat failed for user %s (%s)", current_user.id, type(exc).__name__)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="تعذر الوصول إلى المدرب الذكي الآن، وسجّلنا التفاصيل. جرّب بعد لحظات، ولو اتكررت كلّم الدعم."
        ) from exc
    consume_ai_quota(current_user.id, db)
    return {"reply": reply}

@app.post("/chat/stream")
async def chat_stream_endpoint(
    request: schemas.ChatRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    control_reply = notifications.handle_control_phrase(db, current_user, request.message)
    if control_reply:
        async def _control_stream():
            payload = json.dumps({"event": "chunk", "content": control_reply}, ensure_ascii=False)
            yield f"data: {payload}\n\n"
            flag = json.dumps({"event": "flag", "mismatch": False, "message": ""}, ensure_ascii=False)
            yield f"data: {flag}\n\n"

        return StreamingResponse(_control_stream(), media_type="text/event-stream")

    check_ai_quota(current_user, db)
    user_id = current_user.id
    generator = ai_chat.stream_chat_with_coach(
        user_message=request.message,
        conversation_history=request.history,
        user=current_user,
        db=db
    )
    return StreamingResponse(
        _count_streamed_reply(generator, user_id),
        media_type="text/event-stream"
    )


async def _count_streamed_reply(generator, user_id: int):
    """Passes the stream through and counts the message only if it completed.

    A broken stream (provider error, client gone) leaves the quota untouched, so
    the user is not charged for an answer they never got.
    """
    completed = False
    try:
        async for chunk in generator:
            yield chunk
        completed = True
    finally:
        if completed:
            db = database.SessionLocal()
            try:
                consume_ai_quota(user_id, db)
            except Exception:
                logger.exception("Could not record the consumed AI quota for user %s", user_id)
            finally:
                db.close()
