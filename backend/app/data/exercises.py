"""The exercise library: movements, the kit each one needs, and real swaps.

Every entry says two things the planner reads:

* ``equipment``: the kit the movement cannot be done without. A barbell bench
  press needs a barbell and a bench; a push-up needs nothing but the body.
* ``alternatives``: movements that train the same muscle, in the order a coach
  would reach for them. The planner replaces an unavailable movement with the
  first alternative whose kit the trainee actually has.

The groups at the bottom are the day templates the split picks from. The
library is bigger than the templates on purpose: the extra movements are what
the swaps are made of, and they are what a trainee sees when they tap
"البدائل". ``core`` is the abs and trunk block that now closes every session.

A movement's display name is English and its ``name_ar`` is what the Arabic
screens show. Arabic tips and starting-weight notes live next to the movement
so no screen has to translate a library at render time.
"""


def _ex(name, name_ar, muscle, sets_reps, equipment, alternatives, tip, weight):
    return {
        "exercise_name": name,
        "name_ar": name_ar,
        "target_muscle": muscle,
        "sets_reps": sets_reps,
        "equipment": list(equipment),
        "alternatives": list(alternatives),
        "tip": tip,
        "starting_weight_note": weight,
    }


# ---------------------------------------------------------------------------
# The library. One entry per movement, so a movement that appears in two day
# templates is the same object with the same sets and the same kit.
# ---------------------------------------------------------------------------

LIBRARY = {
    # --- Chest -------------------------------------------------------------
    "Bench Press": _ex(
        "Bench Press", "بنش بار", "chest", "3 sets x 8-12 reps",
        ["barbell", "bench"],
        ["Dumbbell Bench Press", "Machine Chest Press", "Push-Ups"],
        "ضم لوحي الكتف للخلف ولأسفل مع استقرار القدمين على الأرض.",
        "ابدأ ببار فاضي أو دمبلز خفيفة لإتقان التكنيك ثم زد الوزن تدريجياً.",
    ),
    "Incline Dumbbell Press": _ex(
        "Incline Dumbbell Press", "بنش دمبل عالي", "chest", "3 sets x 10-12 reps",
        ["dumbbell", "bench"],
        ["Incline Barbell Press", "Machine Chest Press", "Push-Ups"],
        "اضبط الدكة بزاوية 30-45 درجة للتركيز على عضلات الصدر العلوي.",
        "تحكم بالنزول ببطء لتحقيق استطالة كاملة للألياف العضلية.",
    ),
    "Cable Chest Flyes": _ex(
        "Cable Chest Flyes", "تفتيح صدر كابل", "chest", "3 sets x 12-15 reps",
        ["cable"],
        ["Pec Deck Machine Fly", "Dumbbell Flyes", "Push-Ups"],
        "تفتيح مع ثني طفيف في الكوع وعصر قوي للصدر في المنتصف.",
        "ركز على العصر والتوتر العضلي المستمر وليس الوزن الثقيل.",
    ),
    "Machine Chest Press": _ex(
        "Machine Chest Press", "بنش ماشين", "chest", "3 sets x 10-12 reps",
        ["machine"],
        ["Bench Press", "Dumbbell Bench Press", "Push-Ups"],
        "اضبط الكرسي عشان المقابض تيجي في مستوى وسط صدرك.",
        "ابدأ بأخف وزن وشوف مسار الجهاز قبل ما تزود.",
    ),
    "Dumbbell Bench Press": _ex(
        "Dumbbell Bench Press", "بنش دمبل", "chest", "3 sets x 8-12 reps",
        ["dumbbell", "bench"],
        ["Machine Chest Press", "Push-Ups", "Dumbbell Flyes"],
        "نزّل الدمبلز على جانبي صدرك والكوع بزاوية 45 درجة، مش مفرود للجوانب.",
        "ابدأ بدمبلز خفيفة تقدر تتحكم في نزولها.",
    ),
    "Dumbbell Flyes": _ex(
        "Dumbbell Flyes", "تفتيح دمبل", "chest", "3 sets x 12-15 reps",
        ["dumbbell", "bench"],
        ["Cable Chest Flyes", "Pec Deck Machine Fly", "Push-Ups"],
        "ثني بسيط ثابت في الكوع وافتح لحد ما تحس بإطالة في الصدر، من غير ما تنزل زيادة.",
        "أوزان خفيفة: الحركة دي للعزل مش للقوة.",
    ),
    "Incline Barbell Press": _ex(
        "Incline Barbell Press", "بنش عالي بار", "chest", "3 sets x 8-10 reps",
        ["barbell", "bench"],
        ["Incline Dumbbell Press", "Machine Chest Press", "Push-Ups"],
        "زاوية 30 درجة، والبار ينزل على أعلى الصدر مش على الرقبة.",
        "ابدأ ببار فاضي واتأكد من مسار البار.",
    ),
    "Pec Deck Machine Fly": _ex(
        "Pec Deck Machine Fly", "جهاز الفراشة", "chest", "3 sets x 12-15 reps",
        ["machine"],
        ["Cable Chest Flyes", "Dumbbell Flyes", "Push-Ups"],
        "اضبط المقعد عشان الكوع في مستوى الكتف، واعصر الصدر في الآخر.",
        "ابدأ بوزن خفيف وثبت ضهرك على المسند.",
    ),
    "Push-Ups": _ex(
        "Push-Ups", "ضغط", "chest", "3 sets x 10-15 reps",
        ["bodyweight"],
        ["Incline Push-Ups", "Bench Dips", "Dumbbell Bench Press"],
        "جسمك زي المسطرة من الكتف للكعب، وانزل بصدرك ناحية الأرض مع شد الكور.",
        "لو التكرارات قليلة، ابدأ على ركبتيك أو بإيديك على دكة عالية.",
    ),
    "Incline Push-Ups": _ex(
        "Incline Push-Ups", "ضغط على مستوى أعلى", "chest", "3 sets x 10-15 reps",
        ["bodyweight"],
        ["Push-Ups", "Diamond Push-Ups", "Bench Dips"],
        "حط إيديك على دكة أو حرف سرير، وكل ما المستوى يعلى الحمل يقل.",
        "ابدأ بمستوى عالي وانزل بمستوى الإيد كل أسبوع.",
    ),

    "Wide Push-Ups": _ex(
        "Wide Push-Ups", "ضغط واسع", "chest", "3 sets x 10-15 reps",
        ["bodyweight"],
        ["Push-Ups", "Incline Push-Ups", "Diamond Push-Ups"],
        "إيديك أوسع من الكتف بشوية، وانزل بصدرك مع ثبات الكور.",
        "بوزن الجسم؛ لو صعب ابدأ بإيديك على دكة.",
    ),
    "Decline Push-Ups": _ex(
        "Decline Push-Ups", "ضغط مائل لأعلى", "chest", "3 sets x 8-12 reps",
        ["bodyweight"],
        ["Push-Ups", "Incline Push-Ups", "Pike Push-Ups"],
        "ارفع رجليك على دكة عشان الحمل يزيد على أعلى الصدر.",
        "ابدأ بمستوى منخفض وارفع رجليك تدريجياً.",
    ),

    # --- Shoulders ---------------------------------------------------------
    "Arnold Press": _ex(
        "Arnold Press", "أرنولد برس", "shoulders", "3 sets x 10-12 reps",
        ["dumbbell"],
        ["Dumbbell Shoulder Press", "Machine Shoulder Press", "Overhead Barbell Press", "Pike Push-Ups"],
        "ابدأ بلف الدمبلز أمام الصدر وادر معصمك للخارج أثناء الدفع للأعلى لاستهداف الكتف الأمامي والجانبي.",
        "اختر وزناً متوسطاً للتحكم في مسار الدوران بسلاسة وأمان.",
    ),
    "Dumbbell Shoulder Press": _ex(
        "Dumbbell Shoulder Press", "دفع كتف دمبل", "shoulders", "3 sets x 10-12 reps",
        ["dumbbell"],
        ["Machine Shoulder Press", "Arnold Press", "Pike Push-Ups"],
        "ابدأ بالدمبلز عند مستوى الأذن وادفع لفوق من غير ما تقوس ضهرك.",
        "دمبلز خفيفة في الأول؛ الكتف بيتعب بسرعة.",
    ),
    "Overhead Barbell Press": _ex(
        "Overhead Barbell Press", "دفع كتف بار", "shoulders", "3 sets x 8-10 reps",
        ["barbell"],
        ["Dumbbell Shoulder Press", "Machine Shoulder Press", "Pike Push-Ups"],
        "شد الكور واضغط بمؤخرتك، والبار يمشي في خط مستقيم فوق راسك.",
        "بار فاضي الأول؛ لو ضهرك بيتقوس زوّد شد الكور.",
    ),
    "Machine Shoulder Press": _ex(
        "Machine Shoulder Press", "دفع كتف ماشين", "shoulders", "3 sets x 10-12 reps",
        ["machine"],
        ["Dumbbell Shoulder Press", "Overhead Barbell Press", "Pike Push-Ups"],
        "اضبط المقعد عشان المقابض تبدأ في مستوى الكتف.",
        "أخف وزن، والجهاز بيحدد المسار فممكن تزود أسرع.",
    ),
    "Lateral Raises": _ex(
        "Lateral Raises", "رفرفة جانبي", "shoulders", "3 sets x 12-15 reps",
        ["dumbbell"],
        ["Cable Lateral Raises", "Machine Lateral Raise", "Band Lateral Raises"],
        "ارفع الذراعين جانباً بقيادة الكوعين دون استخدام عزم القصور الذاتي.",
        "أوزان خفيفة (2-5 كجم) مع تركيز تام وتكرار بطيء.",
    ),
    "Cable Lateral Raises": _ex(
        "Cable Lateral Raises", "رفرفة جانبي كابل", "shoulders", "3 sets x 12-15 reps",
        ["cable"],
        ["Lateral Raises", "Machine Lateral Raise", "Band Lateral Raises"],
        "قف بجنب الجهاز واسحب الكابل من أمام جسمك للجانب بقيادة الكوع.",
        "وزن خفيف وتوتر مستمر طول الحركة.",
    ),
    "Machine Lateral Raise": _ex(
        "Machine Lateral Raise", "رفرفة جانبي ماشين", "shoulders", "3 sets x 12-15 reps",
        ["machine"],
        ["Lateral Raises", "Cable Lateral Raises", "Band Lateral Raises"],
        "اضبط المقعد عشان الكوع في مستوى الكتف.",
        "وزن خفيف؛ الرفرفة عضلة صغيرة.",
    ),
    "Band Lateral Raises": _ex(
        "Band Lateral Raises", "رفرفة جانبي أستك", "shoulders", "3 sets x 15-20 reps",
        ["bands"],
        ["Lateral Raises", "Cable Lateral Raises"],
        "قف على الأستك واسحب من الجانب بقيادة الكوع.",
        "اختار أستك تقدر تعمل بيه 15 تكرار بتحكم.",
    ),
    "Pike Push-Ups": _ex(
        "Pike Push-Ups", "ضغط بايك للكتف", "shoulders", "3 sets x 8-12 reps",
        ["bodyweight"],
        ["Dumbbell Shoulder Press", "Machine Shoulder Press", "Push-Ups"],
        "ارفع حوضك لفوق زي حرف V وانزل براسك ناحية الأرض.",
        "ابدأ برجلين مثنيين، وافردهم تدريجياً.",
    ),

    "Shoulder Taps": _ex(
        "Shoulder Taps", "لمس الكتف في وضع الضغط", "shoulders", "3 sets x 20-30 reps",
        ["bodyweight"],
        ["Pike Push-Ups", "Plank", "Wall Walks"],
        "من وضع الضغط، المس كتفك بإيدك العكسية بالتبادل مع ثبات الحوض.",
        "بوزن الجسم؛ خلي حوضك ثابت من غير ما يتلوي.",
    ),
    "Wall Walks": _ex(
        "Wall Walks", "مشي على الحيطة", "shoulders", "3 sets x 5-8 reps",
        ["bodyweight"],
        ["Pike Push-Ups", "Shoulder Taps", "Push-Ups"],
        "ابدأ من وضع الضغط وحط رجليك على الحيطة واطلع ببطء لحد ما تقرب من الوقوف.",
        "ابدأ بخطوتين بس وزود لما تقوى.",
    ),

    # --- Triceps -----------------------------------------------------------
    "Triceps Pushdowns": _ex(
        "Triceps Pushdowns", "ترايسبس كابل", "triceps", "3 sets x 12-15 reps",
        ["cable"],
        ["Overhead Dumbbell Triceps Extension", "Bench Dips", "Diamond Push-Ups"],
        "ثبت الكوعين بجوار الجذع وافرد طرفي الحبل للخارج عند نهاية الحركة.",
        "عزل تام للترايسبس دون مساعدة من الأكتاف أو الظهر.",
    ),
    "Skull Crushers": _ex(
        "Skull Crushers", "سكل كراشر", "triceps", "3 sets x 10-12 reps",
        ["barbell", "bench"],
        ["Overhead Dumbbell Triceps Extension", "Cable Overhead Triceps Extension", "Bench Dips"],
        "انزل بالبار الزجزاج نحو الجبهة مع ثبات الكوعين موجهين للسقف تماماً.",
        "استخدم بار خفيف لتجنب إجهاد أوتار الكوع.",
    ),
    "Close-Grip Bench Press": _ex(
        "Close-Grip Bench Press", "بنش قبضة ضيقة", "triceps", "3 sets x 8-10 reps",
        ["barbell", "bench"],
        ["Triceps Pushdowns", "Diamond Push-Ups", "Bench Dips"],
        "قبضة أضيق من الكتف بشوية، والكوع قريب من الجسم.",
        "بار خفيف؛ الرسغ والكوع حساسين للحركة دي.",
    ),
    "Overhead Dumbbell Triceps Extension": _ex(
        "Overhead Dumbbell Triceps Extension", "ترايسبس دمبل خلف الرأس", "triceps", "3 sets x 10-12 reps",
        ["dumbbell"],
        ["Cable Overhead Triceps Extension", "Triceps Pushdowns", "Bench Dips"],
        "امسك دمبل واحد بإيدين وانزل بيه خلف راسك مع ثبات الكوع.",
        "وزن متوسط؛ مدى الحركة كبير.",
    ),
    "Cable Overhead Triceps Extension": _ex(
        "Cable Overhead Triceps Extension", "ترايسبس كابل خلف الرأس", "triceps", "3 sets x 12-15 reps",
        ["cable"],
        ["Overhead Dumbbell Triceps Extension", "Triceps Pushdowns", "Bench Dips"],
        "قف بضهرك للجهاز واسحب الحبل من خلف راسك لفوق.",
        "وزن خفيف وتحكم كامل.",
    ),
    "Bench Dips": _ex(
        "Bench Dips", "غطس على الدكة", "triceps", "3 sets x 10-15 reps",
        ["bodyweight"],
        ["Diamond Push-Ups", "Triceps Pushdowns", "Push-Ups"],
        "حط إيديك على حرف الدكة وانزل بجسمك لفوق مع ثبات الكوع للخلف مش للجوانب.",
        "كل ما تبعد رجليك للأمام الحمل يزيد؛ ابدأ قريب من الدكة.",
    ),
    "Diamond Push-Ups": _ex(
        "Diamond Push-Ups", "ضغط مثلث", "triceps", "3 sets x 10-15 reps",
        ["bodyweight"],
        ["Bench Dips", "Push-Ups", "Close-Grip Bench Press"],
        "ضم إيديك تحت صدرك وشكل بيهم مثلث، وانزل بجسمك مشدود.",
        "لو صعب، ابدأ على ركبتيك أو بإيديك على دكة.",
    ),

    "Chair Dips": _ex(
        "Chair Dips", "غطس على كرسي", "triceps", "3 sets x 10-15 reps",
        ["bodyweight"],
        ["Bench Dips", "Diamond Push-Ups", "Close-Grip Push-Ups"],
        "حط إيديك على حرف كرسي ثابت وانزل بجسمك مع ثبات الكوع.",
        "ابدأ قريب من الكرسي وزود البعد تدريجياً.",
    ),
    "Close-Grip Push-Ups": _ex(
        "Close-Grip Push-Ups", "ضغط قبضة ضيقة", "triceps", "3 sets x 10-15 reps",
        ["bodyweight"],
        ["Diamond Push-Ups", "Bench Dips", "Chair Dips"],
        "إيديك تحت كتفك بعرض ضيق والكوع ملزوق جنب جسمك.",
        "لو صعب، ابدأ على ركبتيك.",
    ),

    # --- Back --------------------------------------------------------------
    "Lat Pulldowns": _ex(
        "Lat Pulldowns", "سحب أمامي", "back", "3 sets x 10-12 reps",
        ["machine"],
        ["Pull-Ups", "Straight-Arm Pulldown", "Resistance Band Row"],
        "اسحب البار نحو أعلى الصدر بتوجيه الكوعين للأسفل مع إبراز الصدر للأعلى.",
        "تحكم في مرحلة الرجوع السلبي (Eccentric) لتحفيز عضلات اللاتس.",
    ),
    "Barbell Rows": _ex(
        "Barbell Rows", "تجديف بالبار", "back", "3 sets x 8-12 reps",
        ["barbell"],
        ["One-Arm Dumbbell Row", "T-Bar Rows", "Inverted Rows"],
        "انحنِ بجذعك بزاوية 45 درجة مع ظهر مستقيم واسحب البار نحو أسفل البطن.",
        "ابدأ ببار فاضي أو أوزان خفيفة لإتقان ثبات أسفل الظهر.",
    ),
    "Seated Cable Rows": _ex(
        "Seated Cable Rows", "تجديف كابل جلوس", "back", "3 sets x 10-12 reps",
        ["cable"],
        ["Chest-Supported Machine Row", "One-Arm Dumbbell Row", "Inverted Rows"],
        "سحب أرضي بقبضة ضيقة مع اعتصار لوحي الكتف للخلف دون التأرجح بالعمود الفقري.",
        "ثبت الجذع واعتمد كلياً على عضلات الظهر الوسطى.",
    ),
    "One-Arm Dumbbell Row": _ex(
        "One-Arm Dumbbell Row", "تجديف دمبل فردي", "back", "3 sets x 10-12 reps",
        ["dumbbell", "bench"],
        ["Barbell Rows", "Chest-Supported Machine Row", "Inverted Rows"],
        "حط إيدك وركبتك على الدكة واسحب الدمبل ناحية وسطك بضهر مستقيم.",
        "ابدأ بدمبل متوسط وثبت الجذع.",
    ),
    "T-Bar Rows": _ex(
        "T-Bar Rows", "تجديف تي بار", "back", "3 sets x 8-12 reps",
        ["barbell"],
        ["Barbell Rows", "One-Arm Dumbbell Row", "Inverted Rows"],
        "اسحب البار ناحية صدرك واعصر لوحي الكتف من غير ما ترفع جذعك.",
        "بار خفيف الأول؛ التكنيك أهم من الوزن.",
    ),
    "Chest-Supported Machine Row": _ex(
        "Chest-Supported Machine Row", "تجديف جهاز مسنود بالصدر", "back", "3 sets x 10-12 reps",
        ["machine"],
        ["Seated Cable Rows", "One-Arm Dumbbell Row", "Inverted Rows"],
        "خلي صدرك مسنود على الوسادة واسحب الكوع للخلف.",
        "ابدأ بوزن متوسط وشوف المدى الكامل.",
    ),
    "Straight-Arm Pulldown": _ex(
        "Straight-Arm Pulldown", "سحب بذراع مفرود", "back", "3 sets x 12-15 reps",
        ["cable"],
        ["Lat Pulldowns", "Resistance Band Row", "Inverted Rows"],
        "ثبت الكوع مفرود واسحب البار من فوق لتحت بضهرك.",
        "وزن خفيف؛ الحركة للعزل.",
    ),
    "Resistance Band Row": _ex(
        "Resistance Band Row", "تجديف بأستك", "back", "3 sets x 12-15 reps",
        ["bands"],
        ["Seated Cable Rows", "Inverted Rows", "One-Arm Dumbbell Row"],
        "ثبت الأستك قدامك واسحب ناحية بطنك مع عصر لوحي الكتف.",
        "اختار أستك يسمح بـ12 تكرار بتحكم.",
    ),
    "Pull-Ups": _ex(
        "Pull-Ups", "عقلة", "back", "3 sets x 5-10 reps",
        ["pullup_bar"],
        ["Lat Pulldowns", "Inverted Rows", "Chin-Ups"],
        "ابدأ من تعليق كامل وشد لوحي الكتف لأسفل قبل ما تسحب جسمك لفوق.",
        "استخدم أستك مقاومة أو مساعدة تحت رجلك لحد ما تقدر تعمل 5 عدات.",
    ),
    "Inverted Rows": _ex(
        "Inverted Rows", "تجديف مقلوب", "back", "3 sets x 8-12 reps",
        ["bodyweight"],
        ["Seated Cable Rows", "Resistance Band Row", "One-Arm Dumbbell Row"],
        "امسك بار منخفض أو حرف طاولة واسحب صدرك ناحيته وجسمك مشدود زي المسطرة.",
        "كل ما جسمك يبقى أفقي أكتر الحمل يزيد؛ ابدأ بزاوية أعلى.",
    ),

    "Towel Rows": _ex(
        "Towel Rows", "تجديف بالمنشفة", "back", "3 sets x 10-15 reps",
        ["bodyweight"],
        ["Inverted Rows", "Resistance Band Row", "Superman Holds"],
        "لف منشفة حوالين حاجة ثابتة واسحب صدرك ناحيتها وجسمك مشدود.",
        "كل ما تميل لورا أكتر الحمل يزيد.",
    ),
    "Superman Holds": _ex(
        "Superman Holds", "سوبرمان ثابت", "back", "3 sets x 20-30 sec",
        ["bodyweight"],
        ["Towel Rows", "Inverted Rows", "Prone Y-T-W Raises"],
        "نام على بطنك وارفع إيديك ورجليك عن الأرض مع شد أسفل الضهر.",
        "ابدأ 10-15 ثانية وزود تدريجياً.",
    ),

    # --- Rear delts --------------------------------------------------------
    "Face Pulls": _ex(
        "Face Pulls", "فيس بول", "rear delts", "3 sets x 12-15 reps",
        ["cable"],
        ["Reverse Pec Deck Flyes", "Band Face Pulls", "Dumbbell Rear Delt Flyes"],
        "اسحب الحبل نحو مستوى العينين وافتح يديك للخارج لتفعيل الكتف الخلفي والروتاتور كاف.",
        "وزن خفيف إلى متوسط لضمان صحة الكتف وتناسق القوام.",
    ),
    "Reverse Pec Deck Flyes": _ex(
        "Reverse Pec Deck Flyes", "رفرفة خلفي على جهاز الفراشة", "rear delts", "3 sets x 12-15 reps",
        ["machine"],
        ["Face Pulls", "Band Face Pulls", "Dumbbell Rear Delt Flyes"],
        "اقعد بوشك للجهاز واسحب الذراعين للخارج بمستوى الكتف.",
        "وزن خفيف؛ الكتف الخلفي صغير.",
    ),
    "Band Face Pulls": _ex(
        "Band Face Pulls", "فيس بول بأستك", "rear delts", "3 sets x 15-20 reps",
        ["bands"],
        ["Face Pulls", "Reverse Pec Deck Flyes", "Dumbbell Rear Delt Flyes"],
        "ثبت الأستك في مستوى الوش واسحب ناحية عينيك مع فتح اليدين.",
        "أستك متوسط وحركة بطيئة.",
    ),
    "Dumbbell Rear Delt Flyes": _ex(
        "Dumbbell Rear Delt Flyes", "رفرفة خلفي بالدمبل", "rear delts", "3 sets x 12-15 reps",
        ["dumbbell"],
        ["Reverse Pec Deck Flyes", "Band Face Pulls", "Face Pulls"],
        "ميل بجذعك لقدام وارفع الدمبلز للجوانب بقيادة الكوع.",
        "دمبلز خفيفة جداً؛ الحركة بتخدع بسهولة.",
    ),

    "Prone Y-T-W Raises": _ex(
        "Prone Y-T-W Raises", "رفرفة خلفي على الأرض", "rear delts", "3 sets x 12-15 reps",
        ["bodyweight"],
        ["Band Face Pulls", "Dumbbell Rear Delt Flyes", "Face Pulls"],
        "نام على بطنك وارفع إيديك على شكل Y وبعدين T وبعدين W من غير ما ترفع راسك.",
        "بوزن الجسم؛ الحركة صغيرة والبطء هو كل حاجة.",
    ),

    # --- Biceps ------------------------------------------------------------
    "Bicep Curls": _ex(
        "Bicep Curls", "بايسبس بالبار", "biceps", "3 sets x 10-12 reps",
        ["dumbbell"],
        ["EZ-Bar Curls", "Incline Dumbbell Curls", "Cable Rope Hammer Curls"],
        "ثبت الكوعين بجوار الخصر وادر الرسغ للخارج في القمة لتحقيق أقصى بيك للباي.",
        "تحكم في النزول السلبي الكامل دون تأرجح بالجذع.",
    ),
    "Hammer Curls": _ex(
        "Hammer Curls", "هامر كيرل", "biceps & brachialis", "3 sets x 10-12 reps",
        ["dumbbell"],
        ["Cable Rope Hammer Curls", "EZ-Bar Curls", "Incline Dumbbell Curls"],
        "امسك الدمبلز بوضعية الشاكوش (راحة اليدين متقابلتين) لزيادة سمك الذراع والساعد.",
        "تمرين جبار لبناء عضلة البراكياليس وتوسيع الذراع جانبياً.",
    ),
    "Incline Dumbbell Curls": _ex(
        "Incline Dumbbell Curls", "بايسبس دمبل على دكة مائلة", "biceps", "3 sets x 10-12 reps",
        ["dumbbell", "bench"],
        ["Bicep Curls", "EZ-Bar Curls", "Cable Rope Hammer Curls"],
        "اتكئ على دكة مائلة واسحب الدمبلز مع ثبات الكوع.",
        "دمبلز خفيفة؛ الوضعية بتزود الشد.",
    ),
    "EZ-Bar Curls": _ex(
        "EZ-Bar Curls", "بايسبس بار زجزاج", "biceps", "3 sets x 10-12 reps",
        ["barbell"],
        ["Bicep Curls", "Incline Dumbbell Curls", "Cable Rope Hammer Curls"],
        "امسك البار الزجزاج من المنتصف وثبت الكوع جنب جسمك.",
        "بار خفيف وتحكم كامل في النزول.",
    ),
    "Cable Rope Hammer Curls": _ex(
        "Cable Rope Hammer Curls", "هامر كيرل بالحبل", "biceps", "3 sets x 12-15 reps",
        ["cable"],
        ["Hammer Curls", "Bicep Curls", "EZ-Bar Curls"],
        "امسك الحبل بقبضة شاكوش واسحب لفوق مع ثبات الكوع.",
        "وزن خفيف وتوتر مستمر.",
    ),
    "Chin-Ups": _ex(
        "Chin-Ups", "عقلة قبضة تحت", "biceps & back", "3 sets x 5-10 reps",
        ["pullup_bar"],
        ["Pull-Ups", "Inverted Rows", "Bicep Curls"],
        "قبضة تحت بعرض الكتف، واسحب صدرك ناحية البار.",
        "استخدم أستك مساعد لحد ما تقدر تعمل 5 عدات.",
    ),

    "Towel Curls": _ex(
        "Towel Curls", "بايسبس بالمنشفة", "biceps", "3 sets x 10-15 reps",
        ["bodyweight"],
        ["Inverted Rows", "Chin-Ups", "Bicep Curls"],
        "حط رجلك على منشفة ممسوكة بإيديك واسحب بجسمك لفوق بثبات الكوع.",
        "بوزن الجسم؛ خلي المنشفة قصيرة عشان تتحكم.",
    ),

    # --- Quads -------------------------------------------------------------
    "Squats": _ex(
        "Squats", "سكوات", "quads", "3 sets x 6-10 reps",
        ["barbell"],
        ["Goblet Squats", "Leg Press", "Bodyweight Squats"],
        "انزل بمؤخرتك للخلف وافتح الركبتين باتجاه أطراف القدمين وادفع بكعبي قدميك.",
        "أتقن السكوات بوزن الجسم والبار الفاضي قبل زيادة الحِمل.",
    ),
    "Bulgarian Split Squats": _ex(
        "Bulgarian Split Squats", "سكوات بلغاري", "quads & glutes", "3 sets x 10-12 reps",
        ["dumbbell", "bench"],
        ["Walking Lunges", "Step-Ups", "Bodyweight Squats"],
        "ضع مشط القدم الخلفية على دكة وامل بجذعك قليلاً للأمام لتركيز الحمل على الأرداف والفخذ.",
        "ابدأ بوزن الجسم للتوازن، ثم احمل دمبلز خفيفة.",
    ),
    "Leg Press": _ex(
        "Leg Press", "مكبس الأرجل", "quads", "3 sets x 10-12 reps",
        ["machine"],
        ["Hack Squat", "Goblet Squats", "Bodyweight Squats"],
        "حط رجليك بعرض الحوض وادفع من غير ما تقفل الركبة بعنف.",
        "ابدأ بوزن متوسط وشوف مدى الحركة المريح.",
    ),
    "Goblet Squats": _ex(
        "Goblet Squats", "سكوات بدمبل", "quads & glutes", "3 sets x 12-15 reps",
        ["dumbbell"],
        ["Bodyweight Squats", "Leg Press", "Walking Lunges"],
        "امسك دمبل واحد قدام صدرك وانزل بعمق مع صدر مرفوع.",
        "دمبل متوسط؛ الوزن قدام الجسم بيساعد التوازن.",
    ),
    "Hack Squat": _ex(
        "Hack Squat", "هاك سكوات", "quads", "3 sets x 8-12 reps",
        ["machine"],
        ["Leg Press", "Goblet Squats", "Bodyweight Squats"],
        "ضهرك ملزوق في المسند والركبة في اتجاه أطراف القدم.",
        "ابدأ خفيف؛ الجهاز بيثبت المسار.",
    ),
    "Walking Lunges": _ex(
        "Walking Lunges", "طعنات مشي", "quads & glutes", "3 sets x 10-12 reps per leg",
        ["dumbbell"],
        ["Bulgarian Split Squats", "Step-Ups", "Bodyweight Squats"],
        "خطوة واسعة وانزل لحد ما الركبة الخلفية تقرب من الأرض.",
        "ابدأ بوزن الجسم أو دمبلز خفيفة.",
    ),
    "Leg Extensions": _ex(
        "Leg Extensions", "فرد أرجل على الجهاز", "quads", "3 sets x 12-15 reps",
        ["machine"],
        ["Leg Press", "Goblet Squats", "Bodyweight Squats"],
        "ثبت الحوض وافرد الساق ببطء مع وقفة في القمة.",
        "وزن خفيف؛ الركبة حساسة.",
    ),
    "Step-Ups": _ex(
        "Step-Ups", "طلوع على الدكة", "quads & glutes", "3 sets x 10-12 reps per leg",
        ["dumbbell", "bench"],
        ["Walking Lunges", "Bulgarian Split Squats", "Bodyweight Squats"],
        "اطلع على الدكة بقوة من الرجل الأمامية من غير ما تدفع بالخلفية.",
        "ابدأ بوزن الجسم، وبعدها دمبلز خفيفة.",
    ),
    "Bodyweight Squats": _ex(
        "Bodyweight Squats", "سكوات بوزن الجسم", "quads & glutes", "3 sets x 15-20 reps",
        ["bodyweight"],
        ["Goblet Squats", "Walking Lunges", "Leg Press"],
        "انزل بمؤخرتك للخلف وافتح ركبتيك للجوانب، وخلي صدرك مرفوع طول الحركة.",
        "لو التوازن صعب، امسك حاجة ثابتة بإيدك في الأول.",
    ),

    "Reverse Lunges": _ex(
        "Reverse Lunges", "طعنات للخلف", "quads & glutes", "3 sets x 10-12 reps per leg",
        ["bodyweight"],
        ["Bodyweight Squats", "Walking Lunges", "Step-Ups"],
        "خطوة لورا وانزل لحد ما الركبة الخلفية تقرب من الأرض.",
        "بوزن الجسم؛ امسك حاجة ثابتة لو التوازن صعب.",
    ),
    "Wall Sit": _ex(
        "Wall Sit", "قعدة على الحيطة", "quads", "3 sets x 30-45 sec",
        ["bodyweight"],
        ["Bodyweight Squats", "Reverse Lunges", "Leg Press"],
        "اسند ضهرك على الحيطة وانزل لحد ما فخذك يبقى موازي للأرض.",
        "ابدأ 20-30 ثانية وزود 5 ثواني كل أسبوع.",
    ),

    # --- Hamstrings --------------------------------------------------------
    "Romanian Deadlifts": _ex(
        "Romanian Deadlifts", "رومانيان ديدليفت", "hamstrings", "3 sets x 8-12 reps",
        ["barbell"],
        ["Dumbbell Romanian Deadlift", "Seated Leg Curls", "Single-Leg Glute Bridge"],
        "ادفع الحوض للخلف كأنك تغلق باباً واحتفظ بالبار ملاصقاً لساقيك وظهرك مستقيماً كالمسطرة.",
        "استشعر إطالة أوتار الركبة وتوقف عند منتصف الساق قبل تقوس الظهر.",
    ),
    "Lying Leg Curls": _ex(
        "Lying Leg Curls", "خلفية فخذ مستلقي", "hamstrings", "3 sets x 12-15 reps",
        ["machine"],
        ["Seated Leg Curls", "Dumbbell Romanian Deadlift", "Single-Leg Glute Bridge"],
        "عزل مباشر لأوتار الركبة مع ثبات الحوض ملتصقاً بالبادة دون رفعه.",
        "ثانية ثبات في أقصى انقباض وتحكم كامل في فرد الساق.",
    ),
    "Dumbbell Romanian Deadlift": _ex(
        "Dumbbell Romanian Deadlift", "رومانيان ديدليفت بالدمبل", "hamstrings", "3 sets x 10-12 reps",
        ["dumbbell"],
        ["Romanian Deadlifts", "Seated Leg Curls", "Single-Leg Glute Bridge"],
        "ادفع الحوض للخلف والدمبلز ملاصقة لساقيك.",
        "دمبلز خفيفة لإتقان حركة الحوض.",
    ),
    "Seated Leg Curls": _ex(
        "Seated Leg Curls", "ثني أرجل جالس", "hamstrings", "3 sets x 12-15 reps",
        ["machine"],
        ["Lying Leg Curls", "Dumbbell Romanian Deadlift", "Single-Leg Glute Bridge"],
        "اسحب الكعب ناحية المؤخرة مع ثبات الفخذ على المسند.",
        "وزن متوسط وتحكم في الرجوع.",
    ),
    "Single-Leg Glute Bridge": _ex(
        "Single-Leg Glute Bridge", "جسر أرداف برجل واحدة", "hamstrings & glutes", "3 sets x 10-12 reps per leg",
        ["bodyweight"],
        ["Glute Bridges", "Hip Thrusts", "Dumbbell Romanian Deadlift"],
        "ارفع حوضك برجل واحدة واعصر الأرداف في القمة.",
        "ابدأ بوزن الجسم، ولو ظهرك بيتقوس قلل المدى.",
    ),
    "Glute Bridges": _ex(
        "Glute Bridges", "جسر الأرداف", "glutes", "3 sets x 15-20 reps",
        ["bodyweight"],
        ["Hip Thrusts", "Single-Leg Glute Bridge", "Cable Kickbacks"],
        "ارفع حوضك لفوق واعصر الأرداف ثانيتين في القمة مع ثبات الكور.",
        "ابدأ بوزن الجسم، وبعدها اعملها على رجل واحدة.",
    ),

    "Frog Pumps": _ex(
        "Frog Pumps", "فروج بامبس", "glutes", "3 sets x 15-20 reps",
        ["bodyweight"],
        ["Glute Bridges", "Single-Leg Glute Bridge", "Hip Thrusts"],
        "نام على ضهرك وضم باطن رجليك لبعض وارفع حوضك مع عصر الأرداف.",
        "بوزن الجسم؛ ثانية عصر في القمة.",
    ),

    # --- Glutes ------------------------------------------------------------
    "Hip Thrusts": _ex(
        "Hip Thrusts", "هب ثرست", "glutes", "3 sets x 10-12 reps",
        ["barbell", "bench"],
        ["Glute Bridges", "Single-Leg Glute Bridge", "Cable Kickbacks"],
        "اسند أعلى ضهرك على الدكة وادفع الحوض لفوق مع عصر الأرداف ثانيتين.",
        "ابدأ بوزن الجسم أو دمبل خفيف على الحوض.",
    ),
    "Cable Kickbacks": _ex(
        "Cable Kickbacks", "رفع رجل كابل للخلف", "glutes", "3 sets x 12-15 reps",
        ["cable"],
        ["Glute Bridges", "Single-Leg Glute Bridge", "Hip Thrusts"],
        "ثبت جسمك على الجهاز وارفع الرجل للخلف من غير تقوس أسفل الضهر.",
        "وزن خفيف وحركة بطيئة.",
    ),

    # --- Calves ------------------------------------------------------------
    "Calf Raises": _ex(
        "Calf Raises", "رفع سمانة", "calves", "4 sets x 15-20 reps",
        ["machine"],
        ["Standing Calf Raises", "Dumbbell Calf Raises", "Seated Calf Raises"],
        "قف على مشطي القدمين واعتصر السمانة لثانيتين في القمة واهبط لإطالة عميقة.",
        "التوقف ثانية في القاع وثانيتين في القمة سر تضخيم السمانة.",
    ),
    "Seated Calf Raises": _ex(
        "Seated Calf Raises", "سمانة جالس", "calves", "4 sets x 15-20 reps",
        ["machine"],
        ["Calf Raises", "Dumbbell Calf Raises", "Standing Calf Raises"],
        "اقعد والوسادة على ركبك وارفع الكعب لأقصى نقطة.",
        "وزن متوسط ووقفة ثانية في القمة.",
    ),
    "Dumbbell Calf Raises": _ex(
        "Dumbbell Calf Raises", "سمانة بالدمبل", "calves", "4 sets x 15-20 reps",
        ["dumbbell"],
        ["Standing Calf Raises", "Calf Raises", "Seated Calf Raises"],
        "قف على درجة وامسك دمبل في إيد واحدة، وارفع الكعب.",
        "دمبل متوسط ومدى كامل.",
    ),
    "Standing Calf Raises": _ex(
        "Standing Calf Raises", "سمانة واقف بوزن الجسم", "calves", "4 sets x 20-25 reps",
        ["bodyweight"],
        ["Dumbbell Calf Raises", "Calf Raises", "Seated Calf Raises"],
        "قف على مشط قدمك على درجة وانزل بكعبك لتحت.",
        "بوزن الجسم، وزود دمبل لما يبقى سهل.",
    ),

    "Single-Leg Calf Raises": _ex(
        "Single-Leg Calf Raises", "سمانة على رجل واحدة", "calves", "4 sets x 15-20 reps per leg",
        ["bodyweight"],
        ["Standing Calf Raises", "Dumbbell Calf Raises", "Calf Raises"],
        "قف على رجل واحدة على درجة وارفع الكعب لأقصى نقطة.",
        "بوزن الجسم؛ امسك حاجة ثابتة للتوازن.",
    ),

    # --- Core --------------------------------------------------------------
    "Plank": _ex(
        "Plank", "بلانك", "abs & core", "3 sets x 30-45 sec",
        ["bodyweight"],
        ["Side Plank", "Dead Bug", "Mountain Climbers"],
        "شد الكور والمؤخرة وخلي جسمك خط مستقيم من الكتف للكعب.",
        "ابدأ 20-30 ثانية وزود 5 ثواني كل أسبوع.",
    ),
    "Side Plank": _ex(
        "Side Plank", "بلانك جانبي", "abs & core", "3 sets x 20-30 sec per side",
        ["bodyweight"],
        ["Plank", "Dead Bug", "Russian Twist"],
        "اتكئ على ساعدك وارفع حوضك، وجسمك خط مستقيم.",
        "ابدأ على ركبتك لو صعب.",
    ),
    "Dead Bug": _ex(
        "Dead Bug", "ديد باج للكور", "abs & core", "3 sets x 10 reps per side",
        ["bodyweight"],
        ["Plank", "Reverse Crunches", "Bicycle Crunches"],
        "نام على ضهرك وافرد إيد ورجل عكس بعض ببطء مع ضهر ملزوق بالأرض.",
        "بوزن الجسم؛ البطء أهم من العدد.",
    ),
    "Bicycle Crunches": _ex(
        "Bicycle Crunches", "دراجة للبطن", "abs & core", "3 sets x 15-20 reps",
        ["bodyweight"],
        ["Reverse Crunches", "Russian Twist", "Mountain Climbers"],
        "لمس كوعك للركبة العكسية ببطء من غير شد رقبتك.",
        "بوزن الجسم؛ خلي الحركة من البطن مش من الرقبة.",
    ),
    "Reverse Crunches": _ex(
        "Reverse Crunches", "كرنش عكسي", "abs & core", "3 sets x 12-15 reps",
        ["bodyweight"],
        ["Bicycle Crunches", "Hanging Leg Raises", "Dead Bug"],
        "ارفع حوضك ناحية صدرك مش رجليك بس.",
        "بوزن الجسم؛ لو ظهرك بيتقوس قلل المدى.",
    ),
    "Mountain Climbers": _ex(
        "Mountain Climbers", "ماونتن كلايمبر", "abs & core", "3 sets x 30-40 sec",
        ["bodyweight"],
        ["Plank", "Bicycle Crunches", "Burpees"],
        "من وضع الضغط، بدّل الرجلين بسرعة مع ثبات الكور.",
        "ابدأ ببطء وزود السرعة.",
    ),
    "Russian Twist": _ex(
        "Russian Twist", "روسيان تويست", "abs & core", "3 sets x 15-20 reps",
        ["bodyweight"],
        ["Bicycle Crunches", "Side Plank", "Dead Bug"],
        "اقعد بميل بسيط لورا ولف جذعك يمين وشمال.",
        "بوزن الجسم أو دمبل خفيف.",
    ),
    "Ab Wheel Rollout": _ex(
        "Ab Wheel Rollout", "عجلة بطن", "abs & core", "3 sets x 8-12 reps",
        ["ab_wheel"],
        ["Plank", "Dead Bug", "Reverse Crunches"],
        "ابدأ من ركبتك ولف العجلة لقدام لحد ما تحس بشد الكور، من غير ما تقوس ضهرك.",
        "ابدأ بمدى قصير وزوده تدريجياً.",
    ),
    "Cable Crunch": _ex(
        "Cable Crunch", "كرنش كابل", "abs & core", "3 sets x 12-15 reps",
        ["cable"],
        ["Plank", "Reverse Crunches", "Machine Crunch"],
        "اقعد على ركبتك واسحب الحبل لفوق بجذعك مع ثبات الحوض.",
        "وزن متوسط؛ الحركة من الكور مش من الإيد.",
    ),
    "Machine Crunch": _ex(
        "Machine Crunch", "كرنش ماشين", "abs & core", "3 sets x 12-15 reps",
        ["machine"],
        ["Cable Crunch", "Reverse Crunches", "Plank"],
        "اضبط المقعد واسحب بجذعك مع ثبات الحوض.",
        "ابدأ بوزن خفيف.",
    ),
    "Hanging Leg Raises": _ex(
        "Hanging Leg Raises", "رفع أرجل معلق", "abs & core", "3 sets x 12-15 reps",
        ["pullup_bar"],
        ["Reverse Crunches", "Cable Crunch", "Plank"],
        "ارفع الحوض للأعلى وليس الأرجل فقط لعصر عضلات البطن السفلية بالكامل.",
        "يمكنك ثني الركبتين إذا كنت مبتدئاً لتقليل الحمل على الحوض.",
    ),
    "Burpees": _ex(
        "Burpees", "بيربي", "full body", "3 sets x 10-15 reps",
        ["bodyweight"],
        ["Mountain Climbers", "Jumping Jacks", "Bodyweight Squats"],
        "انزل لوضع الضغط، اعمل ضغطة، واقفز لفوق مع رفع الإيدين.",
        "ابدأ ببطء من غير قفزة لو الركبة بتزعجك.",
    ),
    "Jumping Jacks": _ex(
        "Jumping Jacks", "نطة جانبية", "full body", "3 sets x 30-40 sec",
        ["bodyweight"],
        ["Mountain Climbers", "Burpees", "Bodyweight Squats"],
        "افتح رجليك وارفع إيديك لفوق في نفس الوقت، وارجع بسرعة منتظمة.",
        "بوزن الجسم؛ خليك على مشط القدم.",
    ),
}

# A movement name that is in the library but not in any day template still
# needs an Arabic label for the swap text; this is that lookup.
EXERCISE_BY_NAME = LIBRARY


def _label(name):
    entry = LIBRARY.get(name)
    return entry["name_ar"] if entry else name


for _entry in LIBRARY.values():
    # The default swap line the dashboard shows before the kit is considered.
    # workout.py rewrites it with only the swaps this trainee can actually do.
    _entry["alternative"] = "، ".join(_label(name) for name in _entry["alternatives"][:4])


# ---------------------------------------------------------------------------
# Day templates. Each split picks from these; the extra library movements are
# reached through swaps, not by lengthening every session.
# ---------------------------------------------------------------------------

GROUP_NAMES = {
    "push": ["Bench Press", "Incline Dumbbell Press", "Cable Chest Flyes",
             "Arnold Press", "Lateral Raises", "Triceps Pushdowns", "Skull Crushers"],
    "pull": ["Lat Pulldowns", "Barbell Rows", "Seated Cable Rows",
             "Face Pulls", "Bicep Curls", "Hammer Curls"],
    "legs": ["Squats", "Bulgarian Split Squats", "Romanian Deadlifts",
             "Lying Leg Curls", "Calf Raises", "Hanging Leg Raises"],
    "full_body": ["Squats", "Bench Press", "Lat Pulldowns", "Arnold Press"],
    "chest": ["Bench Press", "Incline Dumbbell Press", "Cable Chest Flyes"],
    "back": ["Lat Pulldowns", "Barbell Rows", "Seated Cable Rows"],
    "shoulders_arms": ["Arnold Press", "Lateral Raises", "Bicep Curls", "Triceps Pushdowns"],
    "female_full_body": ["Hip Thrusts", "Romanian Deadlifts", "Lat Pulldowns",
                         "Lateral Raises", "Hanging Leg Raises"],
    "female_glutes_lower": ["Hip Thrusts", "Bulgarian Split Squats", "Romanian Deadlifts",
                            "Lying Leg Curls", "Calf Raises"],
    "female_upper_tone": ["Lat Pulldowns", "Incline Dumbbell Press", "Lateral Raises",
                          "Triceps Pushdowns", "Hanging Leg Raises"],
    "female_lower_quads": ["Squats", "Bulgarian Split Squats", "Lying Leg Curls", "Hip Thrusts"],
    "bodyweight_push": ["Push-Ups", "Bench Dips"],
    "bodyweight_pull": ["Pull-Ups", "Inverted Rows"],
    "bodyweight_legs": ["Bodyweight Squats", "Glute Bridges"],
    "bodyweight_upper": ["Push-Ups", "Inverted Rows"],
    "bodyweight_full_body": ["Push-Ups", "Pull-Ups", "Bodyweight Squats"],
    "core": ["Plank", "Side Plank", "Dead Bug", "Bicycle Crunches", "Reverse Crunches",
             "Mountain Climbers", "Russian Twist", "Ab Wheel Rollout", "Cable Crunch",
             "Machine Crunch", "Hanging Leg Raises"],
}

EXERCISES = {group: [LIBRARY[name] for name in names] for group, names in GROUP_NAMES.items()}

# Which bodyweight group closes a day, by what that day already trains.
BODYWEIGHT_FOR_FOCUS = {
    "push": "bodyweight_push",
    "pull": "bodyweight_pull",
    "upper": "bodyweight_upper",
    "legs": "bodyweight_legs",
    "lower": "bodyweight_legs",
    "full_body": "bodyweight_full_body",
}

# The abs and trunk work every session closes with, in order of preference. The
# planner takes the first two the trainee can do that the day is not already
# training.
CORE_BY_FOCUS = {
    "push": ["Plank", "Cable Crunch", "Dead Bug", "Bicycle Crunches"],
    "pull": ["Hanging Leg Raises", "Reverse Crunches", "Side Plank", "Russian Twist"],
    "legs": ["Bicycle Crunches", "Plank", "Mountain Climbers", "Reverse Crunches"],
    "upper": ["Plank", "Russian Twist", "Dead Bug", "Side Plank"],
    "lower": ["Bicycle Crunches", "Reverse Crunches", "Plank", "Side Plank"],
    "full_body": ["Mountain Climbers", "Plank", "Bicycle Crunches", "Dead Bug"],
}

# When no listed alternative is available either, the muscle still has to be
# trained: these are the movements that need nothing but a body.
FALLBACK_BY_MUSCLE = {
    "chest": ("Push-Ups", "Incline Push-Ups", "Wide Push-Ups", "Decline Push-Ups", "Diamond Push-Ups"),
    "shoulders": ("Pike Push-Ups", "Shoulder Taps", "Wall Walks"),
    "triceps": ("Bench Dips", "Chair Dips", "Diamond Push-Ups", "Close-Grip Push-Ups"),
    "back": ("Inverted Rows", "Towel Rows", "Superman Holds", "Prone Y-T-W Raises"),
    "rear delts": ("Prone Y-T-W Raises", "Band Face Pulls", "Dumbbell Rear Delt Flyes"),
    "biceps": ("Towel Curls", "Chin-Ups", "Inverted Rows"),
    "biceps & brachialis": ("Towel Curls", "Inverted Rows", "Chin-Ups"),
    "biceps & back": ("Towel Curls", "Inverted Rows", "Chin-Ups"),
    "quads": ("Bodyweight Squats", "Reverse Lunges", "Wall Sit"),
    "quads & glutes": ("Bodyweight Squats", "Reverse Lunges", "Wall Sit"),
    "hamstrings": ("Single-Leg Glute Bridge", "Glute Bridges", "Frog Pumps"),
    "hamstrings & glutes": ("Single-Leg Glute Bridge", "Glute Bridges", "Frog Pumps"),
    "glutes": ("Glute Bridges", "Single-Leg Glute Bridge", "Frog Pumps"),
    "calves": ("Standing Calf Raises", "Single-Leg Calf Raises"),
    "abs & core": ("Plank", "Dead Bug", "Bicycle Crunches", "Reverse Crunches"),
    "full body": ("Burpees", "Mountain Climbers", "Jumping Jacks"),
}
