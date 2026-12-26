"""Egyptian food logging: read the sentence, show the numbers, save the meal."""
import json
from datetime import date
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from . import auth, clock, entitlements, models, nutrition, user_level
from .targets import daily_targets as shared_daily_targets
from .database import get_db
from .nutrition_parse import normalize, parse_text

router = APIRouter(prefix="/nutrition", tags=["Nutrition"])

NO_FOODS_YET = "قايمة الأكل لسه مش متحمّلة على السيرفر. جرّب تاني بعد شوية أو كلّم الدعم."
NOT_YOUR_MEAL = "الوجبة دي مش بتاعتك."


class FoodParseRequest(BaseModel):
    text: str


class MealLogItem(BaseModel):
    food_id: int
    quantity: float = 1.0
    unit: Optional[str] = None


class MealLogRequest(BaseModel):
    items: List[MealLogItem]
    text: Optional[str] = None


def food_as_dict(food: models.Food) -> Dict[str, Any]:
    return {
        "id": food.id,
        "name_ar": food.name_ar,
        "name_en": food.name_en,
        "aliases": json.loads(food.aliases or "[]"),
        "category": food.category,
        "units": json.loads(food.units or "[]"),
        "kcal": food.kcal,
        "protein_g": food.protein_g,
        "carbs_g": food.carbs_g,
        "fat_g": food.fat_g,
        "fiber_g": food.fiber_g,
        "source_type": food.source_type,
        "source_url": food.source_url,
    }


def loggable_item(food: Dict[str, Any]) -> Dict[str, Any]:
    """One food the way the food screen logs it: its own default portion.

    The screen adds a searched food to the same list the parser fills, so it has
    to arrive with a portion it can be logged with. A food with no units falls
    back to 100 grams, which the log always accepts.
    """
    units = food.get("units") or []
    unit = units[0] if units else {"name_ar": "جرام", "grams": 100}
    grams = float(unit.get("grams") or 100)
    factor = grams / 100.0
    return {
        "food_id": food["id"],
        "name_ar": food["name_ar"],
        "name_en": food["name_en"],
        "quantity": 1.0,
        "unit": unit.get("name_ar", "جرام"),
        "grams": round(grams, 1),
        "kcal": round(float(food["kcal"]) * factor, 1),
        "protein": round(float(food["protein_g"]) * factor, 1),
        "carbs": round(float(food["carbs_g"]) * factor, 1),
        "fat": round(float(food["fat_g"]) * factor, 1),
        "confidence": 1.0,
        "source_url": food["source_url"],
    }


def load_foods(db: Session) -> List[Dict[str, Any]]:
    return [food_as_dict(food) for food in db.query(models.Food).all()]


# Weight words every food can be logged in, whatever its own portions are:
# "150 جرام فراخ" is a real amount even when the chicken is portioned by piece.
WEIGHT_UNITS = {
    "جرام": ("جرام", 1.0),
    "جرامات": ("جرام", 1.0),
    "جم": ("جرام", 1.0),
    "كيلو": ("كيلو", 1000.0),
    "كجم": ("كيلو", 1000.0),
    "كيلوجرام": ("كيلو", 1000.0),
    "كيلو جرام": ("كيلو", 1000.0),
    "gram": ("جرام", 1.0),
    "grams": ("جرام", 1.0),
    "kg": ("كيلو", 1000.0),
    "kilogram": ("كيلو", 1000.0),
}


def resolve_unit(food: Dict[str, Any], unit_name: Optional[str]) -> Dict[str, Any]:
    """Finds the portion the user confirmed, or the food's default one.

    A weight is always a valid answer: the parser reads "200 جرام فراخ" and the
    screen sends that unit back, so a food whose own portions are pieces still
    has to accept grams instead of refusing the meal.
    """
    units = food.get("units") or []
    if unit_name:
        weight = WEIGHT_UNITS.get(normalize(unit_name))
        if weight is not None:
            return {"name_ar": weight[0], "name_en": "gram", "grams": weight[1]}
    if not units:
        return {"name_ar": "جرام", "grams": 1.0}
    if unit_name:
        wanted = normalize(unit_name)
        for unit in units:
            names = [unit.get("name_ar", ""), unit.get("name_en", "")] + list(unit.get("aliases") or [])
            if any(normalize(name) == wanted for name in names):
                return unit
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"الوحدة «{unit_name}» مش معروفة لـ«{food['name_ar']}». استخدم: "
            + "، ".join(unit.get("name_ar", "") for unit in units),
        )
    return units[0]


def day_totals(db: Session, user: models.User) -> Dict[str, float]:
    today = clock.app_today()
    meals = db.query(models.Meal).filter(models.Meal.user_id == user.id, models.Meal.date == today).all()
    return {
        "kcal": round(sum(meal.calories or 0 for meal in meals), 1),
        "protein_g": round(sum(meal.protein_g or 0 for meal in meals), 1),
        "carbs_g": round(sum(meal.carbs_g or 0 for meal in meals), 1),
        "fat_g": round(sum(meal.fat_g or 0 for meal in meals), 1),
    }


def daily_targets(db: Session, user: models.User) -> Dict[str, float]:
    """The same targets the dashboard shows, so a log cannot disagree with it."""
    targets = shared_daily_targets(db, user)
    if targets is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="محتاجين وزنك وطولك وسنك ونوعك في البروفايل الأول عشان نحسب هدفك.",
        )
    return {
        "kcal": round(targets["kcal"], 1),
        "protein_g": round(targets["protein_g"], 1),
        "carbs_g": round(targets["carbs_g"], 1),
        "fat_g": round(targets["fat_g"], 1),
    }


@router.post("/parse")
def parse_meal(
    request: FoodParseRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
    _food_feature: models.User = Depends(entitlements.require_feature("food_analysis")),
):
    """Reads an Egyptian sentence and returns the foods, amounts and macros.

    When the amount is vague or a word matches nothing, the answer carries a
    question instead of a guessed number.
    """
    foods = load_foods(db)
    if not foods:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=NO_FOODS_YET)

    result = parse_text(request.text, foods)
    result["text"] = request.text
    # The client asks for this day's meals; it must not decide that itself.
    result["today"] = clock.app_today().isoformat()
    return result


@router.get("/search")
def search_foods(
    q: str = Query(..., min_length=1, description="اسم الأكل بالمصري أو الإنجليزي"),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    wanted = normalize(q)
    if not wanted:
        return {"query": q, "count": 0, "foods": []}

    scored = []
    for food in db.query(models.Food).all():
        payload = food_as_dict(food)
        names = [payload["name_ar"], payload["name_en"]] + payload["aliases"]
        best = 0
        for name in names:
            key = normalize(name)
            if not key:
                continue
            if key == wanted:
                best = max(best, 3)
            elif key.startswith(wanted) or wanted in key:
                best = max(best, 2)
            elif wanted in key.split():
                best = max(best, 1)
        if best:
            scored.append((best, payload))

    scored.sort(key=lambda item: (-item[0], item[1]["name_ar"]))
    foods = [payload for _, payload in scored[:limit]]
    return {
        "query": q,
        "count": len(foods),
        "foods": foods,
        # The same foods as a portion the screen can add to the meal and log.
        "items": [loggable_item(food) for food in foods],
    }


@router.post("/log")
def log_meal(
    request: MealLogRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    """Saves the meal the user confirmed and returns what is left of the day.

    Macros are recomputed here from the food and the portion, never taken from
    the client, so a wrong number cannot be written into the day.
    """
    if not request.items:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="مفيش أكل في الرسالة. ابعت الأكل اللي اتأكل.")

    foods = {food.id: food_as_dict(food) for food in db.query(models.Food).all()}
    if not foods:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=NO_FOODS_YET)

    meal = models.Meal(
        user_id=current_user.id,
        name=request.text or "وجبة",
        calories=0, protein_g=0.0, carbs_g=0.0, fat_g=0.0,
        date=clock.app_today(),
    )
    db.add(meal)
    db.flush()

    logged = []
    for item in request.items:
        food = foods.get(item.food_id)
        if food is None:
            db.rollback()
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"الأكل رقم {item.food_id} مش موجود في القايمة.")
        if item.quantity <= 0:
            db.rollback()
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="الكمية لازم تكون أكبر من صفر.")

        unit = resolve_unit(food, item.unit)
        grams = float(unit["grams"]) * item.quantity
        macros = {
            "kcal": food["kcal"] * grams / 100.0,
            "protein_g": food["protein_g"] * grams / 100.0,
            "carbs_g": food["carbs_g"] * grams / 100.0,
            "fat_g": food["fat_g"] * grams / 100.0,
            "fiber_g": food["fiber_g"] * grams / 100.0,
        }
        item_row = {
            "food_id": food["id"], "food": food["name_ar"], "quantity": item.quantity,
            "unit": unit["name_ar"], "grams": round(grams, 1),
            "kcal": round(macros["kcal"], 1), "protein_g": round(macros["protein_g"], 1),
            "carbs_g": round(macros["carbs_g"], 1), "fat_g": round(macros["fat_g"], 1),
        }
        db.add(models.MealItem(
            meal_id=meal.id, food_id=food["id"], quantity=item.quantity,
            unit=unit["name_ar"], grams=item_row["grams"],
            kcal=item_row["kcal"], protein_g=item_row["protein_g"],
            carbs_g=item_row["carbs_g"], fat_g=item_row["fat_g"],
            fiber_g=round(macros["fiber_g"], 1), raw_text=request.text,
        ))
        logged.append(item_row)

    # The meal total is the sum of the numbers the user just read on the screen,
    # rounded once at the end. Adding the raw values and rounding on every step
    # used to turn 492.6 + 501.8 into 995 while the screen said 994.
    meal.calories = int(round(sum(row["kcal"] for row in logged)))
    meal.protein_g = round(sum(row["protein_g"] for row in logged), 1)
    meal.carbs_g = round(sum(row["carbs_g"] for row in logged), 1)
    meal.fat_g = round(sum(row["fat_g"] for row in logged), 1)

    db.commit()

    totals = day_totals(db, current_user)
    targets = daily_targets(db, current_user)
    remaining = {key: round(targets[key] - totals[key], 1) for key in targets}
    return {
        "meal_id": meal.id,
        "date": meal.date.isoformat(),
        "logged": logged,
        "day_totals": totals,
        "targets": targets,
        "remaining": remaining,
    }
