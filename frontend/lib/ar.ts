// Arabic display labels for content that is stored in English in the backend.
// The dashboard is Arabic-only, so every string that reaches the screen goes
// through one of these maps.

const EXERCISE_AR: Record<string, string> = {
  'Bench Press': 'بنش برس',
  'Incline Dumbbell Press': 'بنش دمبل عالي',
  'Cable Chest Flyes': 'تفتيح صدر كابل',
  'Arnold Press': 'أرنولد برس',
  'Lateral Raises': 'رفرفة جانبي',
  'Triceps Pushdowns': 'ترايسبس كابل',
  'Skull Crushers': 'سكل كراشر',
  'Lat Pulldowns': 'سحب أمامي',
  'Barbell Rows': 'تجديف بالبار',
  'Seated Cable Rows': 'تجديف كابل جلوس',
  'Face Pulls': 'فيس بول',
  'Bicep Curls': 'بايسبس بالبار',
  'Hammer Curls': 'هامر كيرل',
  'Squats': 'سكوات',
  'Bulgarian Split Squats': 'سكوات بلغاري',
  'Romanian Deadlifts': 'رومانيان ديدليفت',
  'Lying Leg Curls': 'خلفية فخذ مستلقي',
  'Calf Raises': 'رفع سمانة',
  'Hanging Leg Raises': 'رفع أرجل معلق',
  'Hip Thrusts': 'هب ثرست',
  // Singular aliases: the same movements sometimes arrive without the plural
  // "s" (a custom plan, an edited log). Same Arabic label either way.
  'Squat': 'سكوات',
  'Deadlift': 'ديدليفت',
  'Romanian Deadlift': 'رومانيان ديدليفت',
  'Hip Thrust': 'هب ثرست',
  'Cable Flyes': 'تفتيح صدر كابل',
  'Lateral Raise': 'رفرفة جانبي',
  'Bicep Curl': 'بايسبس بالبار',
  'Calf Raise': 'رفع سمانة',
  'Bench Press (Barbell)': 'بنش برس',
  // Bodyweight work: these close a session and appear in every plan.
  'Push-Ups': 'ضغط',
  'Bench Dips': 'غطس على الدكة',
  'Pull-Ups': 'عقلة',
  'Inverted Rows': 'تجديف مقلوب',
  'Bodyweight Squats': 'سكوات بوزن الجسم',
  'Glute Bridges': 'جسر الأرداف',
};

const MUSCLE_AR: Record<string, string> = {
  'abs & core': 'بطن وكور',
  'back & posture': 'ظهر ووضعية',
  back: 'ظهر',
  'biceps & brachialis': 'بايسبس وعضد',
  biceps: 'بايسبس',
  'calves & ankles': 'سمانة وكاحل',
  calves: 'سمانة',
  chest: 'صدر',
  'core & waist': 'كور ووسط',
  'deltoids sculpt': 'كتف',
  'glutes & quads': 'أرداف وفخذ أمامي',
  glutes: 'أرداف',
  'hamstrings & glutes': 'خلفية الفخذ وأرداف',
  hamstrings: 'خلفية الفخذ',
  'lower abs': 'بطن سفلي',
  'quads & glutes': 'فخذ أمامي وأرداف',
  quads: 'فخذ أمامي',
  'rear delts': 'كتف خلفي',
  'shoulders sculpt': 'كتف',
  shoulders: 'كتف',
  'triceps tone': 'ترايسبس',
  triceps: 'ترايسبس',
  'upper back': 'أعلى الظهر',
  'upper chest & posture': 'أعلى الصدر والوضعية',
};

const DAY_AR: Record<string, { title: string; muscles: string }> = {
  'Push (Chest/Shoulders/Triceps)': { title: 'دفع', muscles: 'صدر · كتف · ترايسبس' },
  'Pull (Back/Rear Delts/Biceps)': { title: 'سحب', muscles: 'ظهر · كتف خلفي · بايسبس' },
  'Legs & Core': { title: 'أرجل وكور', muscles: 'فخذ · سمانة · كور' },
  'Full Body': { title: 'جسم كامل', muscles: 'تمرينة لكل الجسم' },
  'Full Body A': { title: 'جسم كامل أ', muscles: 'تمرينة لكل الجسم' },
  'Full Body B': { title: 'جسم كامل ب', muscles: 'تمرينة لكل الجسم' },
  'Full Body C': { title: 'جسم كامل ج', muscles: 'تمرينة لكل الجسم' },
  'Full Body D': { title: 'جسم كامل د', muscles: 'تمرينة لكل الجسم' },
  'Chest & Back (Antagonist Focus)': { title: 'صدر وظهر', muscles: 'صدر · ظهر' },
  'Shoulders & Arms (Arnold Press Focus)': { title: 'كتف وذراع', muscles: 'كتف · بايسبس · ترايسبس' },
  'Glute & Hamstring Focus': { title: 'أرداف وخلفية الفخذ', muscles: 'أرداف · خلفية الفخذ' },
  'Glute & Hamstring Heavy': { title: 'أرداف وخلفية الفخذ', muscles: 'أرداف · خلفية الفخذ' },
  'Glute & Quad Focus': { title: 'أرداف وفخذ أمامي', muscles: 'أرداف · فخذ أمامي' },
  'Glute & Quad Shaping': { title: 'نحت أرداف وفخذ', muscles: 'أرداف · فخذ أمامي' },
  'Glute Activation & Full Body Tone': { title: 'تنشيط أرداف وجسم كامل', muscles: 'أرداف · جسم كامل' },
  'Full Body Sculpt & Glute Activation': { title: 'نحت جسم كامل وأرداف', muscles: 'جسم كامل · أرداف' },
  'Full Body Athletic Tone': { title: 'شد رياضي لجسم كامل', muscles: 'تمرينة لكل الجسم' },
  'Upper Body & Core Sculpt': { title: 'نحت أعلى الجسم والكور', muscles: 'صدر · ظهر · كور' },
  'Upper Body & Posture': { title: 'أعلى الجسم والوضعية', muscles: 'ظهر · كتف' },
  'Upper Tone & Core': { title: 'شد أعلى الجسم والكور', muscles: 'كتف · بايسبس · كور' },
};

const SPLIT_AR: Record<string, string> = {
  'Arnold Split (Pro)': 'سبليت أرنولد',
  'Female Full Body Sculpt': 'نحت جسم كامل',
  'Female Glute & Sculpt 3-Day Split': 'أرداف ونحت — 3 أيام',
  'Full Body': 'جسم كامل',
  'Full Body (3-Day)': 'جسم كامل — 3 أيام',
  'Full Body (4-Day)': 'جسم كامل — 4 أيام',
  'Glute Hypertrophy & Sculpt Split (Female 5-Day)': 'تضخيم أرداف ونحت — 5 أيام',
  'Glutes, Lower & Upper Tone (Female Focus)': 'أرداف ونحت أعلى وأسفل الجسم',
  'Push / Pull / Legs': 'دفع / سحب / أرجل',
  'Push/Pull/Legs': 'دفع / سحب / أرجل',
  'Push/Pull/Legs (Advanced)': 'دفع · سحب · أرجل (متقدم)',
  'Push/Pull/Legs (Intermediate)': 'دفع · سحب · أرجل (متوسط)',
};

export function exerciseAr(name: string): string {
  return EXERCISE_AR[name] ?? name;
}

export function muscleAr(name?: string | null): string {
  const key = String(name || '').trim().toLowerCase();
  return MUSCLE_AR[key] ?? String(name || '');
}

export function dayAr(name: string): { title: string; muscles: string } {
  return DAY_AR[name] ?? { title: name, muscles: '' };
}

export function splitAr(name: string): string {
  return SPLIT_AR[name] ?? 'برنامجك التدريبي';
}

// "3 sets x 8-12 reps" / "3 sets x 12 reps per leg" -> Arabic
export function setsRepsAr(value: string): string {
  const text = String(value || '');
  const match = text.match(/(\d+)\s*sets?\s*x\s*([\d]+\s*[-–]\s*[\d]+|[\d]+)\s*reps?/i);
  if (!match) return text;
  const perLeg = /per\s+leg/i.test(text) ? ' لكل رجل' : '';
  const range = match[2].split(/\s*[-–]\s*/);
  const reps = range.length > 1 ? `من ${range[0]} إلى ${range[1]}` : range[0];
  return `${match[1]} مجموعات × ${reps} تكرار${perLeg}`;
}

export function arabicDate(date: Date = new Date()): string {
  return new Intl.DateTimeFormat('ar-EG-u-nu-latn', {
    weekday: 'long',
    day: 'numeric',
    month: 'long',
  }).format(date);
}

// "2026-12-09" -> "9 ديسمبر". A stored date is a machine value: the screen
// shows the day and month the way a person says them. Anything that is not a
// plain date comes back untouched, so a server string is never rewritten.
export function shortDateAr(value?: string | null): string {
  const raw = String(value ?? '').trim();
  const match = raw.match(/^(\d{4})-(\d{2})-(\d{2})/);
  if (!match) return raw;
  const parsed = new Date(Date.UTC(Number(match[1]), Number(match[2]) - 1, Number(match[3])));
  if (Number.isNaN(parsed.getTime())) return raw;
  return new Intl.DateTimeFormat('ar-EG-u-nu-latn', { day: 'numeric', month: 'long' }).format(parsed);
}

// Quantities the way a person says them: "0.5 فرخة" is "نص فرخة".
export function qtyAr(qty: number, name: string): string {
  if (!Number.isFinite(qty) || qty <= 0) return name;
  if (qty === 0.5) return `نص ${name}`;
  if (Number.isInteger(qty)) return qty === 1 ? name : `${name} × ${qty}`;
  const whole = Math.floor(qty);
  const fraction = Math.round((qty - whole) * 100) / 100;
  if (fraction === 0.5) {
    if (whole === 0) return `نص ${name}`;
    if (whole === 1) return `${name} ونص`;
    return `${name} × ${whole} ونص`;
  }
  return `${name} × ${qty}`;
}

export function firstName(fullName?: string | null, email?: string | null): string {
  const clean = (fullName || '').trim();
  if (clean) return clean.split(/\s+/)[0];
  const fromEmail = (email || '').split('@')[0].replace(/[._-]+/g, ' ').trim();
  return fromEmail.split(/\s+/)[0] || 'صاحبي';
}

// The exercise library stores a few fields as "English / عربي" or with an
// English name followed by an Arabic gloss. Keep only the Arabic part so the
// dashboard never mixes two languages on one screen.
export function arabicOnly(text?: string | null): string {
  const value = String(text ?? '').trim();
  if (!value) return '';
  const segments = value.split(/\s+\/\s+/);
  const arabicSegment = segments.find((segment) => /[\u0600-\u06FF]/.test(segment));
  let result = (arabicSegment ?? value).trim();
  if (/[A-Za-z]/.test(result)) {
    const parenthesised = result.match(/\(([^)]*[\u0600-\u06FF][^)]*)\)/);
    if (parenthesised) {
      result = parenthesised[1].trim();
    } else {
      result = result
        .replace(/[A-Za-z][A-Za-z0-9&'\-\.]*/g, ' ')
        .replace(/\s{2,}/g, ' ')
        .replace(/^[\s\-–—·,،]+|[\s\-–—·,،]+$/g, '')
        .trim();
      if (/^(أو|و|من|إلى|او)$/.test(result)) result = '';
    }
  }
  // Stripping the Latin part can leave empty brackets behind: "بنش برس ( )".
  return result
    .replace(/\(\s*\)/g, '')
    .replace(/\[\s*\]/g, '')
    .replace(/\s{2,}/g, ' ')
    .replace(/\s+([،,.])/g, '$1')
    .trim();
}

// Cardio: the closing block of every session. The API is the source of truth
// for the catalogue; these maps are the first-paint fallback and the labels the
// older screens still read.
export const CARDIO_KIND_AR: Record<string, string> = {
  walk: 'مشي سريع',
  jog: 'جري خفيف',
  run: 'جري',
  treadmill_walk: 'مشي على التريد ميل',
  treadmill_run: 'جري على التريد ميل',
  stair_climber: 'ستيبر / طلوع درج',
  stationary_bike: 'دراجة ثابتة',
  cycle: 'دراجة هوائية',
  elliptical: 'إليبتكال',
  row: 'تجديف',
  jump_rope: 'نطة حبل',
  battle_ropes: 'حبل معركة',
  burpees: 'بيربي',
  bodyweight_circuit: 'دايرة وزن الجسم',
  hiit: 'HIIT',
  aerobics: 'إيروبيك / زومبا',
  boxing: 'ملاكمة / كيس',
  swim: 'سباحة',
};

// Only the activities that are measured in kilometres ask for a distance.
export const CARDIO_KIND_HAS_DISTANCE: Record<string, boolean> = {
  walk: true,
  jog: true,
  run: true,
  treadmill_walk: true,
  treadmill_run: true,
  stair_climber: false,
  stationary_bike: true,
  cycle: true,
  elliptical: false,
  row: false,
  jump_rope: false,
  battle_ropes: false,
  burpees: false,
  bodyweight_circuit: false,
  hiit: false,
  aerobics: false,
  boxing: false,
  swim: false,
};

export const CARDIO_GROUP_AR: Record<string, string> = {
  machine: 'أجهزة الجيم',
  outdoor: 'برة الجيم',
  body: 'من غير أجهزة',
  class: 'كلاسات',
};

// The fallback catalogue, grouped the way the logging screen shows it. The API
// replaces this as soon as it answers.
export const CARDIO_KIND_GROUPS: {
  key: string;
  name_ar: string;
  items: { kind: string; name_ar: string; has_distance: boolean }[];
}[] = [
  {
    key: 'machine',
    name_ar: CARDIO_GROUP_AR.machine,
    items: ['treadmill_walk', 'treadmill_run', 'stair_climber', 'stationary_bike', 'elliptical', 'row'].map(
      (kind) => ({ kind, name_ar: CARDIO_KIND_AR[kind], has_distance: CARDIO_KIND_HAS_DISTANCE[kind] })
    ),
  },
  {
    key: 'outdoor',
    name_ar: CARDIO_GROUP_AR.outdoor,
    items: ['walk', 'jog', 'run', 'cycle'].map((kind) => ({
      kind,
      name_ar: CARDIO_KIND_AR[kind],
      has_distance: CARDIO_KIND_HAS_DISTANCE[kind],
    })),
  },
  {
    key: 'body',
    name_ar: CARDIO_GROUP_AR.body,
    items: ['jump_rope', 'battle_ropes', 'burpees', 'bodyweight_circuit', 'hiit'].map((kind) => ({
      kind,
      name_ar: CARDIO_KIND_AR[kind],
      has_distance: CARDIO_KIND_HAS_DISTANCE[kind],
    })),
  },
  {
    key: 'class',
    name_ar: CARDIO_GROUP_AR.class,
    items: ['aerobics', 'boxing', 'swim'].map((kind) => ({
      kind,
      name_ar: CARDIO_KIND_AR[kind],
      has_distance: CARDIO_KIND_HAS_DISTANCE[kind],
    })),
  },
];

export const INTENSITY_AR: Record<string, string> = {
  light: 'خفيف',
  moderate: 'متوسط',
  high: 'عالي',
};
