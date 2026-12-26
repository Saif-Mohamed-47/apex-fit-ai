import re

EXERCISES = {
    # PUSH: 3 Chest + 1 Front Delt (Arnold Press) + 1 Side Delt + 2 Triceps (With Alternatives)
    "push": [
        {
            "exercise_name": "Bench Press",
            "target_muscle": "chest",
            "sets_reps": "3 sets x 8-12 reps",
            "tip": "ضم لوحي الكتف للخلف ولأسفل مع استقرار القدمين على الأرض.",
            "starting_weight_note": "Start with light dumbbells or empty barbell to master form / ابدأ بوزن خفيف لإتقان التكنيك ثم زد الأوزان تدريجياً.",
            "alternative": "Dumbbell Flat Bench Press (بنش بالدمبل - حرية أكبر لمفصل الكتف)"
        },
        {
            "exercise_name": "Incline Dumbbell Press",
            "target_muscle": "chest",
            "sets_reps": "3 sets x 10-12 reps",
            "tip": "اضبط الدكة بزاوية 30-45 درجة للتركيز على عضلات الصدر العلوي.",
            "starting_weight_note": "تحكم بالنزول ببطء لتحقيق استطالة كاملة للألياف العضلية.",
            "alternative": "Incline Barbell Press أو Smith Machine Incline Press"
        },
        {
            "exercise_name": "Cable Chest Flyes",
            "target_muscle": "chest",
            "sets_reps": "3 sets x 12-15 reps",
            "tip": "تفتيح مع ثني طفيف في الكوع وعصر قوي للصدر في المنتصف.",
            "starting_weight_note": "ركز على العصر والتوتر العضلي المستمر وليس الوزن الثقيل.",
            "alternative": "Pec Deck Machine Fly (جهاز الفراشة) أو تفتيح دمبل مستوي"
        },
        {
            "exercise_name": "Arnold Press",
            "target_muscle": "shoulders",
            "sets_reps": "3 sets x 10-12 reps",
            "tip": "ابدأ بلف الدمبلز أمام الصدر وادر معصمك للخارج أثناء الدفع للأعلى لاستهداف الكتف الأمامي والجانبي.",
            "starting_weight_note": "اختر وزناً متوسطاً للتحكم في مسار الدوران بسلاسة وأمان.",
            "alternative": "Overhead Barbell Press (دفع كتف بالبار) أو Dumbbell Shoulder Press"
        },
        {
            "exercise_name": "Lateral Raises",
            "target_muscle": "shoulders",
            "sets_reps": "3 sets x 12-15 reps",
            "tip": "ارفع الذراعين جانباً بقيادة الكوعين دون استخدام عزم القصور الذاتي.",
            "starting_weight_note": "أوزان خفيفة (2-5 كجم) مع تركيز تام وتكرار بطيء.",
            "alternative": "Cable Lateral Raises (رفرفة كابل مفرد لتوتر متواصل)"
        },
        {
            "exercise_name": "Triceps Pushdowns",
            "target_muscle": "triceps",
            "sets_reps": "3 sets x 12-15 reps",
            "tip": "ثبت الكوعين بجوار الجذع وافرد طرفي الحبل للخارج عند نهاية الحركة.",
            "starting_weight_note": "عزل تام للترايسبس دون مساعدة من الأكتاف أو الظهر.",
            "alternative": "Straight Bar Cable Pushdown (مسطرة كابل كلاسيكية)"
        },
        {
            "exercise_name": "Skull Crushers",
            "target_muscle": "triceps",
            "sets_reps": "3 sets x 10-12 reps",
            "tip": "انزل بالبار الزجزاج نحو الجبهة مع ثبات الكوعين موجهين للسقف تماماً.",
            "starting_weight_note": "استخدم بار خفيف لتجنب إجهاد أوتار الكوع.",
            "alternative": "Overhead Dumbbell Triceps Extension (ترايسبس دمبل خلف الرأس)"
        }
    ],

    # PULL: 3 Back + 1 Rear Delt + 2 Biceps (With Alternatives)
    "pull": [
        {
            "exercise_name": "Lat Pulldowns",
            "target_muscle": "back",
            "sets_reps": "3 sets x 10-12 reps",
            "tip": "اسحب البار نحو أعلى الصدر بتوجيه الكوعين للأسفل مع إبراز الصدر للأعلى.",
            "starting_weight_note": "تحكم في مرحلة الرجوع السلبي (Eccentric) لتحفيز عضلات اللاتس.",
            "alternative": "Pull-Ups (عقلة بوزن الجسم أو بأستك مقاومة)"
        },
        {
            "exercise_name": "Barbell Rows",
            "target_muscle": "back",
            "sets_reps": "3 sets x 8-12 reps",
            "tip": "انحنِ بجذعك بزاوية 45 درجة مع ظهر مستقيم واسحب البار نحو أسفل البطن.",
            "starting_weight_note": "ابدأ ببار فاضي أو أوزان خفيفة لإتقان ثبات أسفل الظهر.",
            "alternative": "T-Bar Rows (تجديف تي بار) أو تجديف دمبل فردي (One-Arm DB Row)"
        },
        {
            "exercise_name": "Seated Cable Rows",
            "target_muscle": "back",
            "sets_reps": "3 sets x 10-12 reps",
            "tip": "سحب أرضي بقبضة ضيقة مع اعتصار لوحي الكتف للخلف دون التأرجح بالعمود الفقري.",
            "starting_weight_note": "ثبت الجذع واعتمد كلياً على عضلات الظهر الوسطى.",
            "alternative": "Chest-Supported Machine Row (جهاز التجديف المسنود بالصدر)"
        },
        {
            "exercise_name": "Face Pulls",
            "target_muscle": "rear delts",
            "sets_reps": "3 sets x 12-15 reps",
            "tip": "اسحب الحبل نحو مستوى العينين وافتح يديك للخارج لتفعيل الكتف الخلفي والروتاتور كاف.",
            "starting_weight_note": "وزن خفيف إلى متوسط لضمان صحة الكتف وتناسق القوام.",
            "alternative": "Reverse Pec Deck Flyes (رفرفة خلفي على جهاز الفراشة)"
        },
        {
            "exercise_name": "Bicep Curls",
            "target_muscle": "biceps",
            "sets_reps": "3 sets x 10-12 reps",
            "tip": "ثبت الكوعين بجوار الخصر وادر الرسغ للخارج في القمة لتحقيق أقصى بيك للباي.",
            "starting_weight_note": "تحكم في النزول السلبي الكامل دون تأرجح بالجذع.",
            "alternative": "Incline Dumbbell Curls (تبادل دكة مائلة) أو Barbell EZ Curl"
        },
        {
            "exercise_name": "Hammer Curls",
            "target_muscle": "biceps & brachialis",
            "sets_reps": "3 sets x 10-12 reps",
            "tip": "امسك الدمبلز بوضعية الشاكوش (راحة اليدين متقابلتين) لزيادة سمك الذراع والساعد.",
            "starting_weight_note": "تمرين جبار لبناء عضلة البراكياليس وتوسيع الذراع جانبياً.",
            "alternative": "Cable Rope Hammer Curls (شاكوش بالحبل على الكابل)"
        }
    ],

    # LEGS: Optimal Complete Routine (6 Exercises with Alternatives)
    "legs": [
        {
            "exercise_name": "Squats",
            "target_muscle": "quads",
            "sets_reps": "3 sets x 6-10 reps",
            "tip": "انزل بمؤخرتك للخلف وافتح الركبتين باتجاه أطراف القدمين وادفع بكعبي قدميك.",
            "starting_weight_note": "أتقن السكوات بوزن الجسم والبار الفاضي قبل زيادة الحِمل.",
            "alternative": "Leg Press (مكبس الأرجل) أو Hack Squat"
        },
        {
            "exercise_name": "Bulgarian Split Squats",
            "target_muscle": "quads & glutes",
            "sets_reps": "3 sets x 10-12 reps",
            "tip": "ضع مشط القدم الخلفية على دكة وامل بجذعك قليلاً للأمام لتركيز الحمل على الأرداف والفخذ.",
            "starting_weight_note": "ابدأ بوزن الجسم للتوازن، ثم احمل دمبلز خفيفة.",
            "alternative": "Walking Dumbbell Lunges (طعنات المشي بالدمبلز)"
        },
        {
            "exercise_name": "Romanian Deadlifts",
            "target_muscle": "hamstrings",
            "sets_reps": "3 sets x 8-12 reps",
            "tip": "ادفع الحوض للخلف كأنك تغلق باباً واحتفظ بالبار ملاصقاً لساقيك وظهرك مستقيماً كالمسطرة.",
            "starting_weight_note": "استشعر إطالة أوتار الركبة وتوقف عند منتصف الساق قبل تقوس الظهر.",
            "alternative": "Dumbbell Romanian Deadlift (ديدليفت روماني بالدمبلز)"
        },
        {
            "exercise_name": "Lying Leg Curls",
            "target_muscle": "hamstrings",
            "sets_reps": "3 sets x 12-15 reps",
            "tip": "عزل مباشر لأوتار الركبة مع ثبات الحوض ملتصقاً بالبادة دون رفعه.",
            "starting_weight_note": "ثانية ثبات في أقصى انقباض وتحكم كامل في فرد الساق.",
            "alternative": "Seated Leg Curls (ثني الأرجل جالساً على الجهاز)"
        },
        {
            "exercise_name": "Calf Raises",
            "target_muscle": "calves",
            "sets_reps": "4 sets x 15-20 reps",
            "tip": "قف على مشطي القدمين واعتصر السمانة لثانيتين في القمة واهبط لإطالة عميقة.",
            "starting_weight_note": "التوقف ثانية في القاع وثانيتين في القمة سر تضخيم السمانة.",
            "alternative": "Seated Calf Raises (سمانة جالس لاستهداف عضلة السوليوس)"
        },
        {
            "exercise_name": "Hanging Leg Raises",
            "target_muscle": "abs & core",
            "sets_reps": "3 sets x 12-15 reps",
            "tip": "ارفع الحوض للأعلى وليس الأرجل فقط لعصر عضلات البطن السفلية بالكامل.",
            "starting_weight_note": "يمكنك ثني الركبتين إذا كنت مبتدئاً لتقليل الحمل على الحوض.",
            "alternative": "Cable Woodchoppers أو Ab Wheel Rollouts"
        }
    ],

    # Backward compatibility mappings
    "chest": [
        {"exercise_name": "Bench Press", "target_muscle": "chest", "sets_reps": "3 sets x 8-12 reps", "tip": "ضم لوحي الكتف للخلف ولأسفل.", "starting_weight_note": "ابدأ بوزن خفيف لإتقان التكنيك.", "alternative": "Dumbbell Flat Bench Press"},
        {"exercise_name": "Incline Dumbbell Press", "target_muscle": "chest", "sets_reps": "3 sets x 10-12 reps", "tip": "زاوية 30-45 درجة للصدر العلوي.", "starting_weight_note": "تحكم بالنزول.", "alternative": "Incline Barbell Press"},
        {"exercise_name": "Cable Chest Flyes", "target_muscle": "chest", "sets_reps": "3 sets x 12-15 reps", "tip": "عصر قوي للصدر في المنتصف.", "starting_weight_note": "ركز على العصر المستمر.", "alternative": "Pec Deck Machine Fly"}
    ],
    "back": [
        {"exercise_name": "Lat Pulldowns", "target_muscle": "back", "sets_reps": "3 sets x 10-12 reps", "tip": "اسحب البار نحو أعلى الصدر.", "starting_weight_note": "تحكم بالرجوع السلبي.", "alternative": "Pull-Ups"},
        {"exercise_name": "Barbell Rows", "target_muscle": "back", "sets_reps": "3 sets x 8-12 reps", "tip": "انحنِ بجذعك 45 درجة مع ظهر مستقيم.", "starting_weight_note": "ابدأ بأوزان خفيفة.", "alternative": "T-Bar Rows"},
        {"exercise_name": "Seated Cable Rows", "target_muscle": "back", "sets_reps": "3 sets x 10-12 reps", "tip": "سحب أرضي ضيق مع اعتصار لوحي الكتف.", "starting_weight_note": "ثبت الجذع.", "alternative": "Chest-Supported Machine Row"}
    ],
    "shoulders_arms": [
        {"exercise_name": "Arnold Press", "target_muscle": "shoulders", "sets_reps": "3 sets x 10-12 reps", "tip": "دوران المعصم للخارج أثناء الدفع للأعلى.", "starting_weight_note": "وزن متوسط لتحكم كامل.", "alternative": "Overhead Barbell Press"},
        {"exercise_name": "Lateral Raises", "target_muscle": "shoulders", "sets_reps": "3 sets x 12-15 reps", "tip": "ارفع جانباً بقيادة الكوعين.", "starting_weight_note": "أوزان خفيفة مع عزل نقي.", "alternative": "Cable Lateral Raises"},
        {"exercise_name": "Bicep Curls", "target_muscle": "biceps", "sets_reps": "3 sets x 10-12 reps", "tip": "ثبت الكوعين بجانب الخصر.", "starting_weight_note": "تحكم في النزول السلبي.", "alternative": "Hammer Curls"},
        {"exercise_name": "Triceps Pushdowns", "target_muscle": "triceps", "sets_reps": "3 sets x 12-15 reps", "tip": "ثبت الكوعين وافرد الحبل لأسفل.", "starting_weight_note": "عزل تام للترايسبس.", "alternative": "Skull Crushers"}
    ],
    "full_body": [
        {"exercise_name": "Squats", "target_muscle": "quads", "sets_reps": "3 sets x 8-12 reps", "tip": "Drive through heels.", "starting_weight_note": "Master bodyweight squats before adding weight.", "alternative": "Leg Press"},
        {"exercise_name": "Bench Press", "target_muscle": "chest", "sets_reps": "3 sets x 8-12 reps", "tip": "Control the descent.", "starting_weight_note": "Start with light dumbbells to master form.", "alternative": "Incline Dumbbell Press"},
        {"exercise_name": "Lat Pulldowns", "target_muscle": "back", "sets_reps": "3 sets x 8-12 reps", "tip": "Squeeze shoulder blades.", "starting_weight_note": "Moderate resistance.", "alternative": "Barbell Rows"},
        {"exercise_name": "Arnold Press", "target_muscle": "shoulders", "sets_reps": "3 sets x 10-12 reps", "tip": "Rotate dumbbells overhead smoothly.", "starting_weight_note": "Light to moderate weights.", "alternative": "Lateral Raises"}
    ],

    # Female specific plans
    "female_full_body": [
        {"exercise_name": "Hip Thrusts", "target_muscle": "glutes", "sets_reps": "3 sets x 12-15 reps", "tip": "اعصر عضلة الأرداف في القمة لثانيتين كاملتين.", "starting_weight_note": "ابدأ بوزن الجسم أو دمبل خفيف على الحوض.", "alternative": "جسور الأرداف (Glute Bridges) على الأرض"},
        {"exercise_name": "Romanian Deadlifts", "target_muscle": "hamstrings & glutes", "sets_reps": "3 sets x 10-12 reps", "tip": "Push hips back and feel hamstring stretch.", "starting_weight_note": "Use light dumbbells to master hip hinge.", "alternative": "Dumbbell RDL"},
        {"exercise_name": "Lat Pulldowns", "target_muscle": "back & posture", "sets_reps": "3 sets x 10-12 reps", "tip": "Pull elbows down towards waist.", "starting_weight_note": "Choose moderate resistance to maintain upright posture.", "alternative": "Seated Cable Rows"},
        {"exercise_name": "Lateral Raises", "target_muscle": "shoulders sculpt", "sets_reps": "3 sets x 12-15 reps", "tip": "Lead with elbows with strict form.", "starting_weight_note": "Use 2-4kg dumbbells for shoulder sculpting.", "alternative": "Arnold Press"},
        {"exercise_name": "Hanging Leg Raises", "target_muscle": "core & waist", "sets_reps": "3 sets x 12-15 reps", "tip": "Controlled reps without swinging.", "starting_weight_note": "Focus on abdominal breathing and stability.", "alternative": "Core Planks"}
    ],
    "female_glutes_lower": [
        {"exercise_name": "Hip Thrusts", "target_muscle": "glutes", "sets_reps": "4 sets x 10-12 reps", "tip": "Drive through heels with chin tucked.", "starting_weight_note": "Use barbell pad for comfort and progressive overload.", "alternative": "جسور الأرداف (Glute Bridges) على الأرض"},
        {"exercise_name": "Bulgarian Split Squats", "target_muscle": "glutes & quads", "sets_reps": "3 sets x 10-12 reps", "tip": "Lean torso slightly forward to bias glutes.", "starting_weight_note": "Master bodyweight balance before adding dumbbells.", "alternative": "Walking Lunges"},
        {"exercise_name": "Romanian Deadlifts", "target_muscle": "hamstrings & glutes", "sets_reps": "3 sets x 10-12 reps", "tip": "Keep knees soft, push hips back.", "starting_weight_note": "Focus on stretch and slow eccentric tempo.", "alternative": "Dumbbell RDL"},
        {"exercise_name": "Lying Leg Curls", "target_muscle": "hamstrings", "sets_reps": "3 sets x 12-15 reps", "tip": "Slow and controlled.", "starting_weight_note": "Focus on peak contraction.", "alternative": "Seated Leg Curls"},
        {"exercise_name": "Calf Raises", "target_muscle": "calves & ankles", "sets_reps": "3 sets x 15-20 reps", "tip": "Full stretch at bottom and squeeze at top.", "starting_weight_note": "Bodyweight or light dumbbell.", "alternative": "Seated Calf Raises"}
    ],
    "female_upper_tone": [
        {"exercise_name": "Lat Pulldowns", "target_muscle": "upper back", "sets_reps": "3 sets x 10-12 reps", "tip": "Squeeze lats to support posture.", "starting_weight_note": "Moderate cable weight with smooth control.", "alternative": "Seated Cable Rows"},
        {"exercise_name": "Incline Dumbbell Press", "target_muscle": "upper chest & posture", "sets_reps": "3 sets x 10-12 reps", "tip": "Controlled tempo.", "starting_weight_note": "Light dumbbells.", "alternative": "Cable Chest Flyes"},
        {"exercise_name": "Lateral Raises", "target_muscle": "deltoids sculpt", "sets_reps": "3 sets x 12-15 reps", "tip": "Slight forward lean.", "starting_weight_note": "Light dumbbells.", "alternative": "Arnold Press"},
        {"exercise_name": "Triceps Pushdowns", "target_muscle": "triceps tone", "sets_reps": "3 sets x 12-15 reps", "tip": "Spread the rope at bottom.", "starting_weight_note": "Isolate triceps without moving elbows.", "alternative": "Skull Crushers"},
        {"exercise_name": "Hanging Leg Raises", "target_muscle": "lower abs", "sets_reps": "3 sets x 12-15 reps", "tip": "Curl pelvis upwards.", "starting_weight_note": "Controlled reps without swinging.", "alternative": "Plank Holds"}
    ],
    "female_lower_quads": [
        {"exercise_name": "Squats", "target_muscle": "quads & glutes", "sets_reps": "3 sets x 10-12 reps", "tip": "Keep chest tall, sink deep.", "starting_weight_note": "Hold dumbbell or barbell.", "alternative": "Leg Press"},
        {"exercise_name": "Bulgarian Split Squats", "target_muscle": "quads & glutes", "sets_reps": "3 sets x 12 reps per leg", "tip": "Maintain upright posture.", "starting_weight_note": "Bodyweight or light dumbbells.", "alternative": "Walking Lunges"},
        {"exercise_name": "Lying Leg Curls", "target_muscle": "hamstrings", "sets_reps": "3 sets x 12-15 reps", "tip": "Pause 1 sec at peak.", "starting_weight_note": "Controlled isolation.", "alternative": "Romanian Deadlifts"},
        {"exercise_name": "Hip Thrusts", "target_muscle": "glutes", "sets_reps": "3 sets x 20 reps", "tip": "High metabolic burnout.", "starting_weight_note": "Continuous tension.", "alternative": "جسور الأرداف (Glute Bridges) على الأرض"}
    ],
    # Bodyweight work: the push-up, the pull-up and their neighbours.
    #
    # The library was barbells and machines only, so a plan built from it had
    # nothing for a trainee without a gym, and nothing that trains a movement
    # pattern with no load at all. These groups are appended to a day as
    # accessories: they are chosen by what the day already trains, and they are
    # the reason a session can be finished at home.
    "bodyweight_push": [
        {
            "exercise_name": "Push-Ups",
            "target_muscle": "chest",
            "sets_reps": "3 sets x 10-20 reps",
            "tip": "جسمك زي المسطرة من الكتف للكعب، وانزل بصدرك ناحية الأرض مع شد الكور.",
            "starting_weight_note": "لو التكرارات قليلة، ابدأ على ركبتيك أو بإيديك على دكة عالية.",
            "alternative": "Incline Push-Ups (ضغط على مستوى أعلى) أو Bench Dips",
        },
        {
            "exercise_name": "Bench Dips",
            "target_muscle": "triceps",
            "sets_reps": "3 sets x 10-15 reps",
            "tip": "حط إيديك على حرف الدكة وانزل بجسمك لفوق مع ثبات الكوع للخلف مش للجوانب.",
            "starting_weight_note": "كل ما تبعد رجليك للأمام الحمل يزيد؛ ابدأ قريب من الدكة.",
            "alternative": "Chair Dips أو Diamond Push-Ups (ضغط مثلث للترايسبس)",
        },
    ],
    "bodyweight_pull": [
        {
            "exercise_name": "Pull-Ups",
            "target_muscle": "back",
            "sets_reps": "3 sets x 5-10 reps",
            "tip": "ابدأ من تعليق كامل وشد لوحي الكتف لأسفل قبل ما تسحب جسمك لفوق.",
            "starting_weight_note": "استخدم أستك مقاومة أو مساعدة تحت رجلك لحد ما تقدر تعمل 5 عدات.",
            "alternative": "Lat Pulldowns أو Assisted Pull-Ups",
        },
        {
            "exercise_name": "Inverted Rows",
            "target_muscle": "back",
            "sets_reps": "3 sets x 8-12 reps",
            "tip": "امسك بار منخفض أو حرف طاولة واسحب صدرك ناحيته وجسمك مشدود زي المسطرة.",
            "starting_weight_note": "كل ما جسمك يبقى أفقي أكتر الحمل يزيد؛ ابدأ بزاوية أعلى.",
            "alternative": "Seated Cable Rows أو Dumbbell Rows",
        },
    ],
    "bodyweight_legs": [
        {
            "exercise_name": "Bodyweight Squats",
            "target_muscle": "quads & glutes",
            "sets_reps": "3 sets x 15-20 reps",
            "tip": "انزل بمؤخرتك للخلف وافتح ركبتيك للجوانب، وخلي صدرك مرفوع طول الحركة.",
            "starting_weight_note": "لو التوازن صعب، امسك حاجة ثابتة بإيدك في الأول.",
            "alternative": "Goblet Squats (سكوات بدمبل) أو Leg Press",
        },
        {
            "exercise_name": "Glute Bridges",
            "target_muscle": "glutes",
            "sets_reps": "3 sets x 15-20 reps",
            "tip": "ارفع حوضك لفوق واعصر الأرداف ثانيتين في القمة مع ثبات الكور.",
            "starting_weight_note": "ابدأ بوزن الجسم، وبعدها اعملها على رجل واحدة.",
            "alternative": "Hip Thrusts أو Single-Leg Glute Bridge",
        },
    ],
    "bodyweight_upper": [
        {
            "exercise_name": "Push-Ups",
            "target_muscle": "chest",
            "sets_reps": "3 sets x 10-15 reps",
            "tip": "جسمك زي المسطرة من الكتف للكعب، وانزل بصدرك ناحية الأرض مع شد الكور.",
            "starting_weight_note": "ابدأ على ركبتيك أو بإيديك على دكة عالية لو التكرارات قليلة.",
            "alternative": "Incline Push-Ups أو Bench Dips",
        },
        {
            "exercise_name": "Inverted Rows",
            "target_muscle": "back",
            "sets_reps": "3 sets x 8-12 reps",
            "tip": "اسحب صدرك ناحية البار وجسمك مشدود، واعصر لوحي الكتف في النهاية.",
            "starting_weight_note": "ابدأ بزاوية أعلى لجسمك وزود الميل تدريجياً.",
            "alternative": "Seated Cable Rows أو Pull-Ups",
        },
    ],
    "bodyweight_full_body": [
        {
            "exercise_name": "Push-Ups",
            "target_muscle": "chest",
            "sets_reps": "3 sets x 10-15 reps",
            "tip": "جسمك زي المسطرة من الكتف للكعب، وانزل بصدرك ناحية الأرض مع شد الكور.",
            "starting_weight_note": "ابدأ على ركبتيك أو بإيديك على دكة عالية لو التكرارات قليلة.",
            "alternative": "Incline Push-Ups أو Bench Dips",
        },
        {
            "exercise_name": "Pull-Ups",
            "target_muscle": "back",
            "sets_reps": "3 sets x 5-10 reps",
            "tip": "شد لوحي الكتف لأسفل قبل السحب، وانزل لحد التعليق الكامل.",
            "starting_weight_note": "استخدم أستك مقاومة لحد ما تقدر تعمل 5 عدات.",
            "alternative": "Lat Pulldowns أو Inverted Rows",
        },
        {
            "exercise_name": "Bodyweight Squats",
            "target_muscle": "quads & glutes",
            "sets_reps": "3 sets x 15-20 reps",
            "tip": "انزل بمؤخرتك للخلف وافتح ركبتيك، وخلي صدرك مرفوع.",
            "starting_weight_note": "ابدأ بوزن الجسم وأتقن الحركة قبل أي حمل.",
            "alternative": "Goblet Squats أو Leg Press",
        },
    ],
}


# ---------------------------------------------------------------------------
# Arabic for the fields the dashboard shows.
#
# The library was written in English and only part of it was translated, so the
# workout cards showed "تكنيك:" and "الوزن المناسب:" with nothing after them.
# Every English-only string is translated here once, at import, instead of the
# screen silently dropping it. A string that is already Arabic is left alone.
# ---------------------------------------------------------------------------

ARABIC_TEXT = {
    # tips
    "Drive through heels.": "ادفع بكعبي قدميك.",
    "Drive through heels with chin tucked.": "ادفع بكعبي قدميك مع ضم الذقن.",
    "Control the descent.": "تحكم في النزول ببطء.",
    "Controlled isolation.": "عزل تام للعضلة بحركة مضبوطة.",
    "Controlled tempo.": "إيقاع بطيء ومضبوط.",
    "Controlled reps without swinging.": "تكرارات مضبوطة من غير تأرجح.",
    "Continuous tension.": "توتر مستمر على العضلة من غير راحة.",
    "Curl pelvis upwards.": "لُف الحوض لأعلى.",
    "Focus on abdominal breathing and stability.": "ركز على تنفس البطن وثبات الجذع.",
    "Focus on peak contraction.": "ركز على الانقباض في القمة.",
    "Focus on stretch and slow eccentric tempo.": "ركز على الإطالة والنزول البطيء.",
    "Full stretch at bottom and squeeze at top.": "إطالة كاملة تحت واعتصر فوق.",
    "High metabolic burnout.": "حرق أيضي عالي في آخر التمرين.",
    "Hold dumbbell or barbell.": "امسك دمبل أو بار.",
    "Isolate triceps without moving elbows.": "اعزل الترايسبس من غير تحريك الكوعين.",
    "Keep chest tall, sink deep.": "حافظ على صدر مرفوع وانزل بعمق.",
    "Keep knees soft, push hips back.": "خلي الركبة مرنة وادفع الحوض للخلف.",
    "Lead with elbows with strict form.": "قُد الحركة بالكوعين بتكنيك صارم.",
    "Lean torso slightly forward to bias glutes.": "ميل الجذع قليلاً للأمام لتركيز الحمل على الأرداف.",
    "Maintain upright posture.": "حافظ على وضعية جسم مستقيمة.",
    "Master bodyweight balance before adding dumbbells.": "اتقن التوازن بوزن الجسم قبل إضافة الدمبلز.",
    "Master bodyweight squats before adding weight.": "اتقن السكوات بوزن الجسم قبل زيادة الوزن.",
    "Moderate cable weight with smooth control.": "وزن كابل متوسط بتحكم سلس.",
    "Moderate resistance.": "مقاومة متوسطة.",
    "Pause 1 sec at peak.": "وقفة ثانية في القمة.",
    "Pull elbows down towards waist.": "اسحب الكوعين لأسفل ناحية الوسط.",
    "Push hips back and feel hamstring stretch.": "ادفع الحوض للخلف واستشعر إطالة خلفية الفخذ.",
    "Rotate dumbbells overhead smoothly.": "لُف الدمبلز فوق الرأس بسلاسة.",
    "Slight forward lean.": "ميل بسيط للأمام.",
    "Slow and controlled.": "بطيء ومضبوط.",
    "Spread the rope at bottom.": "افتح الحبل في نهاية الحركة.",
    "Squeeze lats to support posture.": "اعصر اللاتس لدعم الوضعية.",
    "Squeeze shoulder blades.": "اعصر لوحي الكتف.",
    "Start with light dumbbells to master form.": "ابدأ بدمبلز خفيفة لإتقان الحركة.",
    # starting weight notes
    "Bodyweight or light dumbbell.": "بوزن الجسم أو دمبل خفيف.",
    "Bodyweight or light dumbbells.": "بوزن الجسم أو دمبلز خفيفة.",
    "Choose moderate resistance to maintain upright posture.": "اختار مقاومة متوسطة تحافظ على وضعية الجسم.",
    "Light dumbbells.": "دمبلز خفيفة.",
    "Light to moderate weights.": "أوزان من خفيفة لمتوسطة.",
    "Use 2-4kg dumbbells for shoulder sculpting.": "دمبلز 2-4 كجم لنحت الكتف.",
    "Use barbell pad for comfort and progressive overload.": "استخدم وسادة البار للراحة والزيادة التدريجية.",
    "Use light dumbbells to master hip hinge.": "دمبلز خفيفة لإتقان حركة مفصل الحوض.",
    # alternative exercises
    "Arnold Press": "أرنولد برس (Arnold Press)",
    "Barbell Rows": "تجديف بالبار (Barbell Rows)",
    "Cable Chest Flyes": "تفتيح صدر كابل (Cable Chest Flyes)",
    "Cable Lateral Raises": "رفرفة جانبي كابل (Cable Lateral Raises)",
    "Chest-Supported Machine Row": "تجديف جهاز مسنود بالصدر (Chest-Supported Row)",
    "Core Planks": "بلانك للكور (Plank)",
    "Dumbbell Flat Bench Press": "بنش مستوي بالدمبلز (Dumbbell Bench Press)",
    "Dumbbell RDL": "ديدليفت روماني بالدمبلز (Dumbbell RDL)",
    "Hammer Curls": "هامر كيرل (Hammer Curls)",
    "Incline Barbell Press": "بنش عالي بالبار (Incline Barbell Press)",
    "Incline Dumbbell Press": "بنش عالي بالدمبلز (Incline Dumbbell Press)",
    "Lateral Raises": "رفرفة جانبي (Lateral Raises)",
    "Leg Press": "مكبس الأرجل (Leg Press)",
    "Overhead Barbell Press": "دفع كتف بالبار (Overhead Press)",
    "Pec Deck Machine Fly": "جهاز الفراشة (Pec Deck)",
    "Plank Holds": "ثبات بلانك (Plank)",
    "Pull-Ups": "عقلة (Pull-Ups)",
    "Romanian Deadlifts": "رومانيان ديدليفت (RDL)",
    "Seated Cable Rows": "تجديف كابل جلوس (Seated Cable Rows)",
    "Seated Calf Raises": "سمانة جالس (Seated Calf Raises)",
    "Seated Leg Curls": "ثني أرجل جالس (Seated Leg Curls)",
    "Skull Crushers": "سكل كراشر (Skull Crushers)",
    "Squats": "سكوات (Squats)",
    "T-Bar Rows": "تجديف تي بار (T-Bar Rows)",
    "Walking Lunges": "طعنات مشي (Walking Lunges)",
}

# Which bodyweight group closes a day, by what that day already trains.
BODYWEIGHT_FOR_FOCUS = {
    "push": "bodyweight_push",
    "pull": "bodyweight_pull",
    "upper": "bodyweight_upper",
    "legs": "bodyweight_legs",
    "lower": "bodyweight_legs",
    "full_body": "bodyweight_full_body",
}


_ARABIC_RANGE = re.compile(r"[\u0600-\u06FF]")


def arabic_text(value):
    """The Arabic version of one library string, or the string itself."""
    text = str(value or "").strip()
    if not text:
        return value
    if _ARABIC_RANGE.search(text):
        return value
    return ARABIC_TEXT.get(text, value)


for _group in EXERCISES.values():
    for _exercise in _group:
        for _field in ("tip", "starting_weight_note", "alternative"):
            if _field in _exercise:
                _exercise[_field] = arabic_text(_exercise[_field])
