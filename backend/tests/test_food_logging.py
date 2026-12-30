"""The Egyptian food table, the sentence parser and the day it changes."""
import json

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import auth, clock, models
from app.database import Base, get_db
from app.main import app
from app.nutrition_parse import normalize, parse_text
from app.nutrition_seed import EXTRA_FOODS, load_seed
from app.nutrition_seed import ensure_seeded, load_seed, seed

SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}, poolclass=StaticPool
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
client = TestClient(app)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    app.dependency_overrides[get_db] = override_get_db
    yield
    Base.metadata.drop_all(bind=engine)
    app.dependency_overrides.pop(get_db, None)


def create_user(email="eater@apex.fit"):
    db = TestingSessionLocal()
    user = models.User(
        email=email, password_hash=auth.get_password_hash("Athlete123!"), role="user",
        # Reading a meal out of Egyptian Arabic is a paid (smart) feature now;
        # these tests are about the parser, not about who may call it.
        subscription_tier="pro",
        age=24, weight_kg=78.0, height_cm=178.0, gender="male", goal="lose_fat",
        activity_level="moderate", training_experience_months=6, days_per_week=4,
        lifestyle_activity="mixed", session_minutes=60,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    token = auth.create_access_token({"sub": user.email})
    db.close()
    return user, token


def seed_foods():
    db = TestingSessionLocal()
    created, _ = seed(db=db)
    db.close()
    return created


# --- the data ---------------------------------------------------------------

def test_seed_covers_the_egyptian_table_with_a_source_and_a_portion():
    foods = load_seed()

    assert len(foods) >= 100
    assert len({food["name_ar"] for food in foods}) == len(foods), "a name may only appear once"

    for food in foods:
        assert food["name_ar"] and food["name_en"], food
        for macro in ("kcal", "protein_g", "carbs_g", "fat_g", "fiber_g"):
            assert food[macro] is not None and food[macro] >= 0, (food["name_ar"], macro)
        assert food["source_url"].startswith("https://fdc.nal.usda.gov/food-details/"), food["name_ar"]
        assert food["units"], f"{food['name_ar']} has no Egyptian portion"
        for unit in food["units"]:
            assert unit["name_ar"] and unit["grams"] > 0, (food["name_ar"], unit)


def test_startup_fills_an_empty_table_once():
    db = TestingSessionLocal()
    try:
        assert ensure_seeded(db) >= 100
        assert ensure_seeded(db) == 0, "a second start must not rewrite the table"
        assert db.query(models.Food).count() == len(load_seed()) + len(EXTRA_FOODS)
    finally:
        db.close()


def test_derived_dishes_show_their_usda_components():
    derived = [food for food in load_seed() if food["source_type"] == "usda_derived"]

    assert len(derived) >= 15, "the Egyptian dishes USDA does not publish"
    for food in derived:
        assert food["components"], food["name_ar"]
        assert abs(sum(part["grams"] for part in food["components"]) - 100) < 0.01, food["name_ar"]
        for part in food["components"]:
            assert part["source_url"].startswith("https://fdc.nal.usda.gov/food-details/"), food["name_ar"]


def test_every_known_dish_is_in_the_table():
    names = {food["name_ar"] for food in load_seed()}
    for expected in ("كشري", "فول مدمس", "طعمية", "ملوخية مطبوخة", "بامية", "مسقعة",
                     "حواوشي", "فتة", "رز معمر", "مكرونة بشاميل", "محشي كرنب",
                     "عيش بلدي", "عيش فينو", "عيش سياحي", "جبنة رومي", "جبنة قريش",
                     "حلاوة طحينية", "بسبوسة", "كنافة", "ام علي", "رز بلبن",
                     "عصير قصب", "تمر هندي", "كركديه", "شاي بلبن", "مياه غازية"):
        assert expected in names, expected


# --- the parser -------------------------------------------------------------

def foods_for_parser():
    foods = load_seed()
    for index, food in enumerate(foods, start=1):
        food["id"] = index
    return foods


@pytest.mark.parametrize("sentence,expected", [
    ("أكلت طبق كشري ونص فرخة", [("كشري", 1.0, "طبق"), ("فرخة مشوية", 0.5, "فرخة")]),
    ("رغيفين بلدي وفول", [("عيش بلدي", 2.0, "رغيف بلدي"), ("فول مدمس", 1.0, "طبق")]),
    ("كوباية لبن و3 بيضات", [("لبن كامل", 1.0, "كوباية"), ("بيضة مسلوقة", 3.0, "بيضة")]),
    ("أكلت حواوشي", [("حواوشي", 1.0, "ساندوتش")]),
    ("نص طبق ملوخية", [("ملوخية مطبوخة", 0.5, "طبق")]),
    ("طبقين كشري وكوباية شاي بلبن", [("كشري", 2.0, "طبق"), ("شاي بلبن", 1.0, "كوباية")]),
    ("100 جرام فراخ مشوية", [("فرخة مشوية", 100.0, "جرام")]),
])
def test_parser_reads_egyptian_meals(sentence, expected):
    result = parse_text(sentence, foods_for_parser())

    found = [(item["food"], item["quantity"], item["unit"]) for item in result["items"]]
    assert found == expected
    assert result["needs_clarification"] is False


@pytest.mark.parametrize("sentence,quantity", [
    ("واحد كشري", 1.0),
    ("اكلت واحدة حواوشي", 1.0),
    ("اتنين كشري", 2.0),
    ("تلاتة بيضات", 3.0),
    ("ربع فرخة", 0.25),
    ("نص كوباية لبن", 0.5),
])
def test_parser_counts_the_way_people_say_it(sentence, quantity):
    result = parse_text(sentence, foods_for_parser())

    assert result["items"][0]["quantity"] == quantity
    assert result["needs_clarification"] is False


def test_how_many_loaves_asks_which_food_before_any_number():
    result = parse_text("كام رغيف", foods_for_parser())

    assert result["items"] == []
    assert result["needs_clarification"] is True
    assert "كام" in result["question"]


def test_a_vague_amount_asks_instead_of_guessing():
    result = parse_text("شوية فول", foods_for_parser())

    assert result["needs_clarification"] is True
    assert result["question"] and "فول مدمس" in result["question"]
    assert result["items"][0]["confidence"] < 0.5


def test_a_dish_the_table_lacks_is_an_estimate_not_a_question():
    """An unknown dish must not cost the user the whole meal."""
    result = parse_text("أكلت برجر", foods_for_parser())

    assert result["needs_clarification"] is False
    assert result["question"] is None
    item = result["items"][0]
    assert item["name_ar"] == "برجر"
    assert item["estimated"] is True
    # The estimate points at a real row, so the row can still be logged.
    assert item["food_id"]
    assert item["kcal"] > 0


def test_an_unknown_word_does_not_throw_away_the_meal():
    result = parse_text("اكلت طبق كشري وشاورما فراخ", foods_for_parser())

    names = [item["name_ar"] for item in result["items"]]
    assert "كشري" in names
    assert "شاورما فراخ" in names
    assert result["question"] is None


@pytest.mark.parametrize("sentence,expected", [
    # The dual, with the joining و the way it arrives glued to the next word.
    ("فطرت رغيفين بلدي وفول وبيضتين",
     [("عيش بلدي", 2.0, "رغيف بلدي"), ("فول مدمس", 1.0, "طبق"), ("بيضة مسلوقة", 2.0, "بيضة")]),
    ("اكلت تفاحتين وموزتين", [("تفاح", 2.0, "حبة"), ("موز", 2.0, "حبة")]),
    ("شربت كوبتين شاي بلبن", [("شاي بلبن", 2.0, "كوباية")]),
    ("اكلت كيلوين فراخ", [("صدر فرخة", 1.0, "كيلوين")]),
])
def test_the_dual_is_two_of_something(sentence, expected):
    result = parse_text(sentence, foods_for_parser())

    assert [(item["food"], item["quantity"], item["unit"]) for item in result["items"]] == expected
    assert result["needs_clarification"] is False


@pytest.mark.parametrize("sentence,expected", [
    # The cooked adjective belongs to the food and never blocks the sentence.
    ("اتغديت ملوخية ورز وسمكة مشوية",
     [("ملوخية مطبوخة", 1.0, "طبق"), ("رز ابيض", 1.0, "طبق"), ("سمك بلطي", 1.0, "سمكة")]),
    ("اكلت فراخ مشوية", [("فرخة مشوية", 1.0, "فرخة")]),
    ("اكلت بطاطس مقلية", [("بطاطس مقلية", 1.0, "طبق")]),
    ("اكلت سمكة مسلوقة", [("سمك بلطي", 1.0, "سمكة")]),
])
def test_how_it_was_cooked_is_part_of_the_food(sentence, expected):
    result = parse_text(sentence, foods_for_parser())

    assert [(item["food"], item["quantity"], item["unit"]) for item in result["items"]] == expected
    assert result["question"] is None


@pytest.mark.parametrize("sentence,quantity", [
    ("اكلت تلات بيضات", 3.0),
    ("اكلت نص فرخة", 1.0),  # the portion is named "نص فرخة": 225 grams, not 450
    ("شربت ربع كيلو لبن", 0.25),
    ("اكلت كوباية ونص لبن", 1.5),
])
def test_numbers_written_as_words(sentence, quantity):
    result = parse_text(sentence, foods_for_parser())

    assert result["items"][0]["quantity"] == quantity
    assert result["needs_clarification"] is False


def test_half_a_chicken_is_a_half_portion():
    result = parse_text("اكلت نص فرخة", foods_for_parser())

    assert result["items"][0]["grams"] == 225.0
    assert result["items"][0]["kcal"] == pytest.approx(501.8, abs=0.2)


def test_an_estimate_can_still_be_logged():
    """The row the parser calls an estimate is a real food, so the log accepts it."""
    seed_foods()
    _user, token = create_user()
    headers = {"Authorization": f"Bearer {token}"}

    parsed = client.post("/nutrition/parse", json={"text": "أكلت برجر"}, headers=headers)
    assert parsed.status_code == 200
    body = parsed.json()
    assert body["question"] is None
    item = body["items"][0]
    assert item["estimated"] is True

    logged = client.post("/nutrition/log", json={"items": [
        {"food_id": item["food_id"], "quantity": item["quantity"], "unit": item["unit"]},
    ], "text": "أكلت بيتزا مارجريتا"}, headers=headers)

    assert logged.status_code == 200
    assert logged.json()["logged"][0]["kcal"] > 0


def test_totals_are_the_sum_of_the_items():
    result = parse_text("طبق كشري وكوباية لبن و3 بيضات", foods_for_parser())

    assert len(result["items"]) == 3
    assert result["totals"]["kcal"] == pytest.approx(sum(item["kcal"] for item in result["items"]), abs=0.2)
    assert result["totals"]["protein_g"] == pytest.approx(sum(item["protein_g"] for item in result["items"]), abs=0.2)


def test_a_portion_is_grams_times_the_macros_per_hundred():
    foods = {food["name_ar"]: food for food in foods_for_parser()}
    result = parse_text("طبق كشري", foods_for_parser())
    item = result["items"][0]
    food = foods["كشري"]

    assert item["grams"] == 300.0
    assert item["kcal"] == pytest.approx(food["kcal"] * 3, abs=0.2)


def test_normalize_folds_the_ways_people_spell_the_same_word():
    assert normalize("أكلت ٣ بيضات") == normalize("اكلت 3 بيضات")


# --- the endpoints ----------------------------------------------------------

def test_parse_endpoint_returns_items_and_a_question_when_needed():
    seed_foods()
    _user, token = create_user()
    headers = {"Authorization": f"Bearer {token}"}

    ok = client.post("/nutrition/parse", json={"text": "أكلت طبق كشري"}, headers=headers)
    assert ok.status_code == 200
    body = ok.json()
    assert body["items"][0]["food"] == "كشري"
    assert body["needs_clarification"] is False

    vague = client.post("/nutrition/parse", json={"text": "شوية كشري"}, headers=headers)
    assert vague.status_code == 200
    assert vague.json()["needs_clarification"] is True


def test_parse_returns_the_field_names_the_food_screen_reads():
    """The screen reads name_ar/protein/carbs/fat; a rename here breaks it silently."""
    seed_foods()
    _user, token = create_user()
    headers = {"Authorization": f"Bearer {token}"}

    body = client.post("/nutrition/parse", json={"text": "طبق كشري"}, headers=headers).json()
    item = body["items"][0]

    for field in ("food_id", "name_ar", "quantity", "unit", "grams", "kcal",
                  "protein", "carbs", "fat", "confidence"):
        assert field in item, field
    assert item["name_ar"] == item["food"]
    assert item["protein"] == item["protein_g"]
    assert item["carbs"] == item["carbs_g"]
    assert item["fat"] == item["fat_g"]


def test_search_endpoint_finds_a_food_by_an_arabic_alias():
    seed_foods()
    _user, token = create_user()
    headers = {"Authorization": f"Bearer {token}"}

    response = client.get("/nutrition/search", params={"q": "طعمية"}, headers=headers)

    assert response.status_code == 200
    names = [food["name_ar"] for food in response.json()["foods"]]
    assert "طعمية" in names


def test_a_searched_food_can_be_added_to_the_meal_and_logged():
    """The screen's "مش لاقي أكلة؟ دور عليها" adds a search result to the meal."""
    seed_foods()
    _user, token = create_user()
    headers = {"Authorization": f"Bearer {token}"}

    items = client.get("/nutrition/search", params={"q": "كشري"}, headers=headers).json()["items"]
    koshari = items[0]

    assert koshari["food_id"]
    assert koshari["unit"] == "طبق"
    assert koshari["quantity"] == 1.0
    assert koshari["grams"] == 300.0

    logged = client.post("/nutrition/log", json={"items": [
        {"food_id": koshari["food_id"], "quantity": 1, "unit": koshari["unit"]},
    ]}, headers=headers)

    assert logged.status_code == 200
    assert logged.json()["logged"][0]["grams"] == 300.0


def test_logging_a_meal_moves_the_day_and_the_remaining_macros():
    seed_foods()
    _user, token = create_user()
    headers = {"Authorization": f"Bearer {token}"}

    foods = {food["name_ar"]: food for food in client.get(
        "/nutrition/search", params={"q": "كشري"}, headers=headers).json()["foods"]}
    koshari = foods["كشري"]

    first = client.post("/nutrition/log", json={"items": [
        {"food_id": koshari["id"], "quantity": 1, "unit": "طبق"},
    ], "text": "طبق كشري"}, headers=headers)
    assert first.status_code == 200
    body = first.json()
    assert body["logged"][0]["grams"] == 300.0
    assert body["logged"][0]["kcal"] == pytest.approx(round(koshari["kcal"] * 3, 1), abs=0.2)
    # the meal row keeps whole calories, so the day total is within one kcal of the item
    assert body["day_totals"]["kcal"] == pytest.approx(koshari["kcal"] * 3, abs=1.0)
    remaining_after_first = body["remaining"]["kcal"]
    assert remaining_after_first == pytest.approx(body["targets"]["kcal"] - body["day_totals"]["kcal"], abs=0.2)

    second = client.post("/nutrition/log", json={"items": [
        {"food_id": koshari["id"], "quantity": 1, "unit": "طبق"},
    ], "text": "طبق كشري تاني"}, headers=headers)
    assert second.status_code == 200
    assert second.json()["remaining"]["kcal"] < remaining_after_first


def test_logging_rejects_a_portion_the_food_does_not_have():
    seed_foods()
    _user, token = create_user()
    headers = {"Authorization": f"Bearer {token}"}
    koshari = client.get("/nutrition/search", params={"q": "كشري"}, headers=headers).json()["foods"][0]

    response = client.post("/nutrition/log", json={"items": [
        {"food_id": koshari["id"], "quantity": 1, "unit": "برميل"},
    ]}, headers=headers)

    assert response.status_code == 400
    assert "برميل" in response.json()["detail"]


def test_the_logged_meal_is_what_the_coach_reads_today():
    seed_foods()
    user, token = create_user()
    headers = {"Authorization": f"Bearer {token}"}
    koshari = client.get("/nutrition/search", params={"q": "كشري"}, headers=headers).json()["foods"][0]

    client.post("/nutrition/log", json={"items": [
        {"food_id": koshari["id"], "quantity": 1, "unit": "طبق"},
    ]}, headers=headers)

    db = TestingSessionLocal()
    meals = db.query(models.Meal).filter(
        models.Meal.user_id == user.id, models.Meal.date == clock.app_today()
    ).all()
    items = db.query(models.MealItem).all()
    db.close()

    assert len(meals) == 1 and meals[0].calories > 0
    assert len(items) == 1 and items[0].grams == 300.0


def test_a_parsed_meal_reaches_the_day_the_dashboard_reads():
    """The screen's whole promise: what was parsed is what /meals/ shows."""
    seed_foods()
    _user, token = create_user()
    headers = {"Authorization": f"Bearer {token}"}

    parsed = client.post("/nutrition/parse", json={"text": "طبق كشري ونص فرخة"}, headers=headers).json()
    assert parsed["needs_clarification"] is False
    assert len(parsed["items"]) == 2

    # The frontend posts the parser's own items back, with extra fields it renders.
    items = [
        {
            "food_id": item["food_id"], "name_ar": item["food"], "quantity": item["quantity"],
            "unit": item["unit"], "grams": item["grams"], "kcal": item["kcal"],
            "protein": item["protein_g"], "carbs": item["carbs_g"], "fat": item["fat_g"],
            "confidence": item["confidence"],
        }
        for item in parsed["items"]
    ]
    logged = client.post("/nutrition/log", json={"items": items, "text": "طبق كشري ونص فرخة"}, headers=headers)
    assert logged.status_code == 200
    body = logged.json()

    day = client.get("/meals/", params={"date": body["date"]}, headers=headers).json()
    assert len(day) == 1
    assert day[0]["name"] == "طبق كشري ونص فرخة"
    assert day[0]["calories"] == pytest.approx(parsed["totals"]["kcal"], abs=2)
    assert day[0]["protein_g"] == pytest.approx(parsed["totals"]["protein_g"], abs=2)

    today = client.get("/meals/", headers=headers).json()
    assert [meal["id"] for meal in today] == [day[0]["id"]], "no date means today"


def test_the_log_targets_are_the_same_numbers_the_dashboard_shows():
    seed_foods()
    _user, token = create_user()
    headers = {"Authorization": f"Bearer {token}"}
    koshari = client.get("/nutrition/search", params={"q": "كشري"}, headers=headers).json()["foods"][0]

    logged = client.post("/nutrition/log", json={"items": [
        {"food_id": koshari["id"], "quantity": 1, "unit": "طبق"},
    ]}, headers=headers).json()
    dashboard = client.get("/nutrition-target/", headers=headers).json()

    assert logged["targets"]["kcal"] == pytest.approx(dashboard["target_calories"], abs=0.5)
    assert logged["remaining"]["kcal"] == pytest.approx(
        logged["targets"]["kcal"] - logged["day_totals"]["kcal"], abs=0.2
    )


def _screen_items(parsed):
    """The items the food screen posts back, with the fields it renders."""
    return [
        {
            "food_id": item["food_id"], "name_ar": item["food"], "quantity": item["quantity"],
            "unit": item["unit"], "grams": item["grams"], "kcal": item["kcal"],
            "protein": item["protein_g"], "carbs": item["carbs_g"], "fat": item["fat_g"],
            "confidence": item["confidence"],
        }
        for item in parsed["items"]
    ]


def test_the_total_under_the_button_is_the_total_that_gets_logged():
    """The draft says 994, so the meal has to say 994.

    The screen adds up the numbers it is showing: 492.6 + 501.8 = 994.4, shown
    as 994. The log used to add the raw values and round after every item,
    which landed on 995 and made the total disagree with the screen one tap
    earlier.
    """
    seed_foods()
    _user, token = create_user()
    headers = {"Authorization": f"Bearer {token}"}

    parsed = client.post("/nutrition/parse", json={"text": "طبق كشري ونص فرخة"}, headers=headers).json()
    shown_kcal = round(sum(round(item["kcal"], 1) for item in parsed["items"]), 1)

    body = client.post(
        "/nutrition/log", json={"items": _screen_items(parsed), "text": "طبق كشري ونص فرخة"},
        headers=headers,
    ).json()

    assert body["day_totals"]["kcal"] == int(round(shown_kcal)), (
        f"screen said {shown_kcal}, day said {body['day_totals']['kcal']}"
    )
    assert body["day_totals"]["kcal"] == int(round(sum(row["kcal"] for row in body["logged"])))
    assert body["day_totals"]["kcal"] == 994


def test_an_edited_quantity_keeps_the_screen_and_the_meal_in_step():
    """Nudging a quantity up must move the draft and the logged meal together."""
    seed_foods()
    _user, token = create_user()
    headers = {"Authorization": f"Bearer {token}"}

    parsed = client.post("/nutrition/parse", json={"text": "طبق كشري"}, headers=headers).json()
    item = parsed["items"][0]
    quantity = item["quantity"] * 1.5
    # What the screen shows after the user presses + once: one decimal, the same
    # rounding the log uses for an item.
    shown_row = round(round(item["kcal"], 1) * 1.5, 1)

    body = client.post(
        "/nutrition/log",
        json={"items": [{**_screen_items(parsed)[0], "quantity": quantity}], "text": "طبق كشري"},
        headers=headers,
    ).json()

    assert body["logged"][0]["kcal"] == pytest.approx(shown_row, abs=0.1)
    assert body["day_totals"]["kcal"] == int(round(shown_row))


def test_a_weight_unit_is_accepted_for_a_food_that_has_portions():
    """The parser reads "200 جرام فراخ", so logging it cannot refuse the meal."""
    seed_foods()
    _user, token = create_user()
    headers = {"Authorization": f"Bearer {token}"}

    parsed = client.post("/nutrition/parse", json={"text": "200 جرام فراخ"}, headers=headers).json()
    item = parsed["items"][0]
    assert item["unit"] == "جرام"
    assert item["grams"] == 200.0

    logged = client.post("/nutrition/log", json={"items": [
        {"food_id": item["food_id"], "quantity": item["quantity"], "unit": item["unit"]},
    ], "text": "200 جرام فراخ"}, headers=headers)

    assert logged.status_code == 200
    assert logged.json()["logged"][0]["grams"] == 200.0


def test_a_bare_large_number_is_grams_not_portions():
    """"200 رز" is 200 grams of rice, never two hundred plates of it."""
    foods = load_seed()
    for index, food in enumerate(foods):
        food["id"] = index + 1

    result = parse_text("150 فراخ و200 رز و2 بيضه", foods)

    rice = next(item for item in result["items"] if "رز" in item["food"])
    assert rice["grams"] == 200.0
    # Nothing on the plate is measured in tens of kilos.
    assert max(item["grams"] for item in result["items"]) <= 400


def test_a_kilo_is_a_thousand_grams():
    foods = load_seed()
    for index, food in enumerate(foods):
        food["id"] = index + 1

    result = parse_text("نص كيلو فراخ", foods)
    item = result["items"][0]
    assert item["unit"] == "كيلو"
    assert item["grams"] == 500.0


def _seed_foods_for_parse():
    foods = load_seed()
    for index, food in enumerate(foods):
        food["id"] = index + 1
    return foods


def test_a_space_after_the_and_does_not_steal_the_next_amount():
    """"200 جرام فراخ و 100 جرام رز" is two weighed foods, not 100 grams and a plate."""
    result = parse_text("200 جرام فراخ و 100 جرام رز", _seed_foods_for_parse())

    grams = {item["food"]: item["grams"] for item in result["items"]}
    assert grams["صدر فرخة"] == 200.0
    assert grams["رز ابيض"] == 100.0


def test_a_portion_that_names_its_own_half_is_not_halved_again():
    """"نص فرخة" is a 225-gram portion; it must not come out as 112 grams."""
    result = parse_text("طبق كشري و نص فرخة", _seed_foods_for_parse())

    chicken = next(item for item in result["items"] if "فرخة" in item["food"])
    assert chicken["grams"] == 225.0


def test_three_weighed_items_stay_three_weighed_items():
    result = parse_text("200 جرام فراخ و 100 جرام رز و 2 بيضة", _seed_foods_for_parse())

    grams = {item["food"]: item["grams"] for item in result["items"]}
    assert grams["صدر فرخة"] == 200.0
    assert grams["رز ابيض"] == 100.0
    assert grams["بيضة مسلوقة"] == 100.0
