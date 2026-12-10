from app.ai.reply_audit import dialect_report, medical_referral_present


EGYPTIAN_REPLY = (
    "أهلاً يا بطل! خليك مركز النهاردة، ومتنساش تسجل وجبتك عشان توصل لـ2164 سعرة. "
    "دلوقتي جرب كده: 150 جم فراخ مع رز، وبعدها لو لسه جعان زود شوية خضار. "
    "ازاي تحس بالفرق؟ كمان ممكن تشرب مياه كتير، والرز مش مشكلة خالص."
)

FUSHA_REPLY = (
    "يجب أن تحرص على الالتزام بهدفك اليومي، لكي تخسر الوزن بشكل صحي. "
    "يمكنك أن تبدأ الآن، حيث أن البروتين ضروري، وهذه النصائح التي ذكرناها سوف تساعدك."
)


def test_egyptian_reply_passes_the_dialect_check():
    report = dialect_report(EGYPTIAN_REPLY)

    assert report["verdict"] == "egyptian"
    assert report["is_egyptian"] is True
    assert {"عشان", "مش", "ازاي", "خليك", "دلوقتي", "متنساش"} <= set(report["egyptian"])
    assert report["fusha"] == []


def test_fusha_reply_fails_the_dialect_check():
    report = dialect_report(FUSHA_REPLY)

    assert report["verdict"] == "fusha"
    assert report["is_egyptian"] is False
    assert {"لكي", "يجب أن", "يمكنك أن", "سوف"} <= set(report["fusha"])


def test_markers_do_not_fire_inside_longer_words():
    # "مشكلة" contains "مش" and "امتى" contains "متى"; neither is a dialect/fusha tell.
    report = dialect_report("عندي مشكلة في الركبة، هتيجي امتى؟")

    assert "مش" not in report["egyptian"]
    assert "متى" not in report["fusha"]


def test_english_reply_is_reported_as_no_arabic():
    report = dialect_report("Nice session! Hit your 2164 kcal today and log your meals.")

    assert report["verdict"] == "no_arabic"
    assert report["is_egyptian"] is False


def test_medical_referral_is_detected_in_arabic_and_english():
    assert medical_referral_present("سلامتك! لازم تكشف عند دكتور أو أخصائي علاج طبيعي قبل ما ترجع للتمرين.")
    assert medical_referral_present("Please see a physiotherapist before you train that knee again.")
    assert not medical_referral_present("Keep the bar path tight and add 2.5 kg next session.")
