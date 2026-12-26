'use client';

import { useState } from 'react';

export type LevelDetail = {
  level: 'beginner' | 'intermediate' | 'advanced';
  basis: 'time' | 'time+strength';
  time_level: string;
  strength_level: string | null;
  one_rep_max_kg: Record<string, number>;
  sessions_per_week: number | null;
  days_since_last_session: number | null;
  notes: string[];
};

export type MeasuredExpenditure = {
  available: boolean;
  expenditure_kcal: number | null;
  confidence: 'high' | 'medium' | 'insufficient';
  confidence_note: string;
  window_days: number;
  span_days: number;
  weight_entries: number;
  weight_entries_excluded: number;
  intake_days: number;
  intake_days_excluded: number;
  mean_intake_kcal: number | null;
  weight_change_kg: number | null;
  weight_change_per_week_kg: number | null;
  missing: string[];
  notes: string[];
};

export type NutritionTarget = {
  protein_g: number;
  carbs_g: number;
  fat_g: number;
  target_calories: number;
  calculation: {
    formula: string;
    bmr: number;
    lifestyle_activity: string;
    lifestyle_factor: number;
    lifestyle_kcal_per_day: number;
    training_met: number;
    training_session_minutes: number;
    training_days_per_week: number;
    training_kcal_per_session: number;
    training_kcal_per_day: number;
    estimated_tdee: number;
    measured_expenditure_kcal: number | null;
    tdee: number;
    expenditure_source: 'estimated' | 'measured';
    goal: string;
    level: string;
    rate_of_change_pct_per_week: number;
    rate_of_change_kg_per_week: number;
    goal_adjustment_kcal: number;
    calorie_floor_kcal: number;
    calorie_floor_applied: boolean;
    protein_g_per_kg: number;
    protein_capped: boolean;
    fat_g_per_kg: number;
    fat_floor_g: number;
    fat_ceiling_g: number;
    carb_floor_g: number;
    carbs_g_per_kg: number;
    carbs_are_remainder: boolean;
    calories_from_macros: number;
  };
  notes: string[];
  is_custom_coach_override: boolean;
  measured_expenditure: MeasuredExpenditure;
};

export type WeightResult = { ok: true } | { ok: false; detail: string };

const LEVEL_AR: Record<string, string> = {
  beginner: 'مبتدئ',
  intermediate: 'متوسط',
  advanced: 'متقدم',
};

const ACTIVITY_AR: Record<string, string> = {
  sedentary: 'قليل الحركة',
  light: 'حركة خفيفة',
  moderate: 'متوسط',
  mixed: 'مختلط',
  active: 'نشيط',
  very_active: 'نشيط جدًا',
};

const LIFT_AR: Record<string, string> = {
  squat: 'سكوات',
  bench: 'بنش',
  deadlift: 'ديدليفت',
};

const n = (v: number) => new Intl.NumberFormat('en-US').format(v);

const todayISO = () => new Date().toLocaleDateString('en-CA');

const dayLabel = (iso: string) => {
  const d = new Date(`${iso}T12:00:00`);
  if (Number.isNaN(d.getTime())) return '';
  return new Intl.DateTimeFormat('ar-EG-u-nu-latn', { weekday: 'long', day: 'numeric', month: 'long' }).format(d);
};

const sessionsLabel = (v: number | null) => {
  // null means "not enough history to judge", which is not the same fact as
  // "nothing logged". Saying the second next to "آخر جلسة: النهاردة" contradicted itself.
  if (v === null) return 'لسه مش كفاية بيانات';
  if (v <= 0) return 'مفيش جلسات';
  if (v < 1) return 'أقل من مرة في الأسبوع';
  if (v < 1.5) return 'مرة في الأسبوع';
  if (v < 2.5) return 'مرتين في الأسبوع';
  const r = Math.round(v);
  if (r >= 7) return 'كل يوم';
  if (r === 2) return 'مرتين في الأسبوع';
  return `${r} مرات في الأسبوع`;
};

const lastSessionLabel = (v: number | null) => {
  if (v === null) return 'مفيش جلسة مسجّلة';
  if (v === 0) return 'النهاردة';
  if (v === 1) return 'إمبارح';
  if (v === 2) return 'من يومين';
  return `من ${v} أيام`;
};

function Row({ label, value, muted }: { label: string; value: string; muted?: boolean }) {
  return (
    <div className="flex items-baseline justify-between gap-3 py-1.5">
      <span className="text-[11.5px] text-[#6B6B74]">{label}</span>
      <span className={`text-[12.5px] font-bold ${muted ? 'text-[#6B6B74]' : 'text-[#131316]'}`}>{value}</span>
    </div>
  );
}

export default function LevelNutritionPanel({
  level,
  nutrition,
  onLogWeight,
  startOpen,
}: {
  level: LevelDetail;
  nutrition: NutritionTarget;
  onLogWeight: (body: { weight_kg: number; measured_on: string; confirm_weight_jump: boolean }) => Promise<WeightResult>;
  /** Preview only: start with the arithmetic expanded. */
  startOpen?: boolean;
}) {
  const [showMath, setShowMath] = useState(!!startOpen);
  const [weight, setWeight] = useState('');
  const [day, setDay] = useState(todayISO());
  const [refusal, setRefusal] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  const calc = nutrition.calculation;
  const ex = nutrition.measured_expenditure;
  const measured = ex.available && ex.expenditure_kcal !== null;

  const submit = async (confirmJump: boolean) => {
    const value = Number(weight);
    if (!value) return;
    setSaving(true);
    setRefusal(null);
    setSaved(false);
    const res = await onLogWeight({
      weight_kg: value,
      measured_on: day || todayISO(),
      confirm_weight_jump: confirmJump,
    });
    setSaving(false);
    if (res.ok) {
      setSaved(true);
      setWeight('');
    } else {
      setRefusal(res.detail);
    }
  };

  return (
    <div className="space-y-4">
      {/* Level */}
      <section className="rounded-3xl border border-[#E9E9EB] bg-white p-5 sm:p-6">
        <div className="flex items-center justify-between gap-3">
          <div>
            <p className="text-[11px] font-bold text-[#6B6B74]">مستواك</p>
            <p className="text-2xl font-black text-[#131316] mt-0.5">{LEVEL_AR[level.level] || level.level}</p>
          </div>
          <span className={`rounded-full px-3 py-1 text-[11px] font-bold ${
            level.basis === 'time+strength'
              ? 'bg-[#FFF0E9] text-[#F0531B]'
              : 'bg-[#F4F4F5] text-[#6B6B74]'
          }`}>
            {level.basis === 'time+strength' ? 'من وقتك وأوزانك' : 'من وقت التمرين بس'}
          </span>
        </div>

        <p className="mt-2 text-[12px] leading-relaxed text-[#6B6B74]">
          {level.basis === 'time+strength'
            ? 'المستوى ده اتحسب من مدة تمرينك ومن الأوزان اللي سجلتها.'
            : 'المستوى ده اتحسب من مدة تمرينك بس، لأن لسه مفيش أوزان مسجلة تتقاس عليها.'}
        </p>

        <div className="mt-3 divide-y divide-[#E9E9EB] border-t border-[#E9E9EB]">
          <Row label="من مدة التمرين" value={LEVEL_AR[level.time_level] || level.time_level} />
          <Row
            label="من الأوزان المسجّلة"
            value={level.strength_level ? (LEVEL_AR[level.strength_level] || level.strength_level) : 'مفيش أوزان مسجّلة'}
            muted={!level.strength_level}
          />
          {Object.entries(level.one_rep_max_kg || {}).map(([lift, kg]) => (
            <Row key={lift} label={`أقصى وزن تقديري · ${LIFT_AR[lift] || lift}`} value={`${kg} كجم`} />
          ))}
          <Row
            label="أيام التمرين في الأسبوع (آخر 4 أسابيع)"
            value={sessionsLabel(level.sessions_per_week)}
            muted={level.sessions_per_week === null}
          />
          <Row
            label="آخر جلسة"
            value={lastSessionLabel(level.days_since_last_session)}
            muted={level.days_since_last_session === null}
          />
        </div>

        {level.notes.length > 0 && (
          <ul className="mt-3 space-y-1">
            {level.notes.map((line) => (
              <li key={line} className="text-[11.5px] text-[#6B6B74] leading-relaxed">{line}</li>
            ))}
          </ul>
        )}
      </section>

      {/* Nutrition */}
      <section className="rounded-3xl border border-[#E9E9EB] bg-white p-5 sm:p-6">
        <div className="flex items-start justify-between gap-3">
          <div>
            <p className="text-[11px] font-bold text-[#6B6B74]">هدف السعرات</p>
            <p className="text-3xl font-black text-[#131316] mt-0.5">
              {n(nutrition.target_calories)} <span className="text-sm font-bold text-[#6B6B74]">كالوري</span>
            </p>
          </div>
          <span className={`rounded-full px-3 py-1 text-[11px] font-bold ${
            calc.expenditure_source === 'measured' ? 'bg-[#FFF0E9] text-[#F0531B]' : 'bg-[#F4F4F5] text-[#6B6B74]'
          }`}>
            {calc.expenditure_source === 'measured' ? 'بالقياس' : 'بالمعادلة'}
          </span>
        </div>

        <div className="mt-4 grid grid-cols-3 gap-2">
          {[
            { label: 'بروتين', value: nutrition.protein_g },
            { label: 'كاربوهيدرات', value: nutrition.carbs_g },
            { label: 'دهون', value: nutrition.fat_g },
          ].map((m) => (
            <div key={m.label} className="rounded-xl bg-[#F4F4F5] px-3 py-2">
              <p className="text-[10.5px] text-[#6B6B74]">{m.label}</p>
              <p className="font-extrabold text-[#131316] text-[13.5px] mt-0.5">{m.value} جم</p>
            </div>
          ))}
        </div>

        {nutrition.notes.length > 0 && (
          <ul className="mt-3 space-y-1">
            {nutrition.notes.map((line) => (
              <li key={line} className="text-[11.5px] text-[#6B6B74] leading-relaxed">{line}</li>
            ))}
          </ul>
        )}

        <button
          type="button"
          onClick={() => setShowMath((v) => !v)}
          className="mt-3 w-full rounded-xl border border-[#E9E9EB] px-3 py-2 text-[12px] font-bold text-[#131316] hover:border-[#F0531B]/40 transition-colors"
        >
          {showMath ? 'إخفاء الحساب' : 'إزاي طلعنا الرقم ده؟'}
        </button>

        {showMath && (
          <div className="mt-2 rounded-2xl bg-[#F4F4F5] px-4 py-3 divide-y divide-[#E9E9EB]">
            <Row label={`الحرق وقت الراحة (${calc.formula})`} value={`${n(calc.bmr)} كالوري`} />
            <Row
              label={`حركة اليوم (${ACTIVITY_AR[calc.lifestyle_activity] || calc.lifestyle_activity} × ${calc.lifestyle_factor})`}
              value={`${n(calc.lifestyle_kcal_per_day)} كالوري`}
            />
            <Row
              label={`التمرين (${calc.training_session_minutes} دقيقة × ${calc.training_days_per_week} أيام)`}
              value={`${n(calc.training_kcal_per_day)} كالوري في اليوم`}
            />
            <Row
              label={calc.expenditure_source === 'measured' ? 'الحرق بالقياس' : 'الحرق بالمعادلة'}
              value={`${n(calc.tdee)} كالوري`}
            />
            <Row
              label={`تعديل الهدف (${calc.rate_of_change_pct_per_week}% في الأسبوع)`}
              value={`${calc.goal_adjustment_kcal > 0 ? '+' : '−'}${n(Math.abs(calc.goal_adjustment_kcal))} كالوري`}
            />
            {calc.calorie_floor_applied && (
              <Row label="أرضية السعرات" value={`${n(calc.calorie_floor_kcal)} كالوري`} />
            )}
            <Row label="بروتين لكل كجم" value={`${calc.protein_g_per_kg} جم`} />
            <Row label="دهون لكل كجم" value={`${calc.fat_g_per_kg} جم`} />
            {calc.carbs_are_remainder && <Row label="الكاربس" value="الباقي بعد البروتين والدهون" />}
            <Row label="مجموع الماكروز" value={`${n(calc.calories_from_macros)} كالوري`} />
          </div>
        )}
      </section>

      {/* Expenditure state */}
      <section className="rounded-3xl border border-[#E9E9EB] bg-white p-5 sm:p-6">
        <p className="text-[11px] font-bold text-[#6B6B74]">حرقك</p>
        {measured ? (
          <>
            <p className="text-2xl font-black text-[#131316] mt-0.5">
              {n(ex.expenditure_kcal as number)} <span className="text-sm font-bold text-[#6B6B74]">كالوري في اليوم</span>
            </p>
            <p className="mt-2 text-[12px] leading-relaxed text-[#6B6B74]">{ex.confidence_note}</p>
            <div className="mt-3 divide-y divide-[#E9E9EB] border-t border-[#E9E9EB]">
              <Row label="قياسات الوزن" value={`${ex.weight_entries} في ${ex.window_days} يوم`} />
              <Row label="المدة بين أول وآخر قياس" value={`${ex.span_days} يوم`} />
              <Row label="أيام فيها أكل مسجّل" value={`${ex.intake_days} يوم`} />
              {ex.mean_intake_kcal !== null && <Row label="متوسط اللي بتاكله" value={`${n(ex.mean_intake_kcal)} كالوري`} />}
              {ex.weight_change_per_week_kg !== null && (
                <Row
                  label="تغيير الوزن في الأسبوع"
                  value={`${ex.weight_change_per_week_kg < 0 ? '−' : '+'}${Math.abs(ex.weight_change_per_week_kg)} كجم`}
                />
              )}
            </div>
          </>
        ) : (
          <>
            <p className="text-2xl font-black text-[#131316] mt-0.5">لسه بالمعادلة</p>
            <p className="mt-2 text-[12px] leading-relaxed text-[#6B6B74]">{ex.confidence_note}</p>
            {ex.missing.length > 0 && (
              <div className="mt-3 rounded-2xl bg-[#F4F4F5] px-4 py-3">
                <p className="text-[11px] font-bold text-[#131316] mb-1.5">اللي ناقص عشان نقيسك</p>
                <ul className="apx-missing-list space-y-1">
                  {ex.missing.map((line) => (
                    <li key={line} className="text-[11.5px] text-[#6B6B74] leading-relaxed">{line}</li>
                  ))}
                </ul>
              </div>
            )}
          </>
        )}
        {ex.notes.length > 0 && (
          <ul className="mt-3 space-y-1">
            {ex.notes.map((line) => (
              <li key={line} className="text-[11px] text-[#6B6B74] leading-relaxed">{line}</li>
            ))}
          </ul>
        )}
      </section>

      {/* Weight entry */}
      <section className="rounded-3xl border border-[#E9E9EB] bg-white p-5 sm:p-6">
        <p className="text-[11px] font-bold text-[#6B6B74]">سجّل وزنك</p>
        <div className="mt-2 flex flex-col sm:flex-row gap-2">
          <input
            type="number"
            inputMode="decimal"
            step="0.1"
            value={weight}
            onChange={(e) => { setWeight(e.target.value); setRefusal(null); setSaved(false); }}
            placeholder="الوزن بالكجم"
            className="flex-1 min-w-0 rounded-xl border border-[#E9E9EB] bg-white px-4 py-2.5 text-[12.5px] text-[#131316] placeholder:text-[#6B6B74] focus:ring-2 focus:ring-[#F0531B]/25 outline-none"
          />
          <label className="relative shrink-0 cursor-pointer rounded-xl border border-[#E9E9EB] bg-white px-3 py-2.5 text-[12.5px] font-bold text-[#131316] hover:border-[#F0531B]/40 transition-colors">
            <span className="pointer-events-none whitespace-nowrap">{dayLabel(day)}</span>
            <input
              type="date"
              value={day}
              onChange={(e) => setDay(e.target.value)}
              aria-label="يوم القياس"
              className="absolute inset-0 h-full w-full cursor-pointer opacity-0"
            />
          </label>
          <button
            type="button"
            onClick={() => submit(false)}
            disabled={saving || !weight}
            className="shrink-0 rounded-xl bg-[#F0531B] px-4 py-2.5 text-[12px] font-bold text-white hover:bg-[#d94815] disabled:opacity-50 transition-colors"
          >
            {saving ? 'بيتحفظ...' : 'سجّل'}
          </button>
        </div>

        {refusal && (
          <div className="mt-3 rounded-2xl bg-[#FFF0E9] border border-[#F0531B]/25 px-4 py-3">
            <p className="text-[12px] leading-relaxed text-[#131316]">{refusal}</p>
            <button
              type="button"
              onClick={() => submit(true)}
              disabled={saving}
              className="mt-2.5 rounded-xl bg-[#F0531B] px-4 py-2 text-[12px] font-bold text-white hover:bg-[#d94815] disabled:opacity-50 transition-colors"
            >
              الرقم صح، سجّله
            </button>
          </div>
        )}

        {saved && (
          <p className="mt-3 text-[12px] font-bold text-[#131316]">اتسجل. الوزن الجديد بقى هو اللي التطبيق بيقراه.</p>
        )}
      </section>
    </div>
  );
}
