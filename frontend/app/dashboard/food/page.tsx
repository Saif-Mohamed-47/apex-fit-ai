'use client';

import { useCallback, useEffect, useState } from 'react';
import Link from 'next/link';
import { toast } from 'react-hot-toast';
import '@/app/dashboard/dashboard.css';

// What the backend's /nutrition/parse returns for one food.
type ParsedItem = {
  food_id: number | string | null;
  name_ar: string;
  quantity: number;
  unit: string;
  grams: number;
  kcal: number;
  protein: number;
  carbs: number;
  fat: number;
  confidence: number;
};

// A parsed item plus the quantity the user is currently looking at. The parsed
// numbers stay as the base so editing the quantity scales from the original
// estimate instead of compounding rounding.
type ParsedRow = ParsedItem & { qty: number; base: ParsedItem };

type MealRow = {
  id?: number;
  name?: string | null;
  calories?: number | null;
  protein_g?: number | null;
};

type Targets = {
  target_calories?: number | null;
  protein_g?: number | null;
  today?: string | null;
};

const EXAMPLES = [
  'طبق كشري ونص فرخة',
  'فول وطعمية ورغيف بلدي',
  'شاورما فراخ وكوباية عصير',
  'كوباية شاي بلبن',
];

// The backend answers a rejection with `detail`, either a sentence or a
// validation list. Show the sentence as it came, never a rewritten version.
function readableError(data: unknown, fallback: string): string {
  if (data && typeof data === 'object') {
    const detail = (data as { detail?: unknown }).detail;
    if (typeof detail === 'string' && detail.trim()) return detail;
    if (Array.isArray(detail)) {
      const parts = detail
        .map((item) => (item && typeof item === 'object' ? (item as { msg?: unknown }).msg : null))
        .filter((msg): msg is string => typeof msg === 'string' && msg.trim().length > 0);
      if (parts.length) return parts.join(' · ');
    }
    const error = (data as { error?: unknown }).error;
    if (typeof error === 'string' && error.trim()) return error;
  }
  return fallback;
}

function today(): string {
  return new Date().toLocaleDateString('en-CA');
}

// "أكلة واحدة" / "أكلتين" / "5 أكلات" - counting the way a person says it.
function mealsCount(count: number): string {
  if (count === 1) return 'أكلة واحدة';
  if (count === 2) return 'أكلتين';
  if (count <= 10) return `${count} أكلات`;
  return `${count} أكلة`;
}

function num(value: unknown): number {
  const n = Number(value);
  return Number.isFinite(n) ? n : 0;
}

function scaled(row: ParsedRow, qty: number): ParsedRow {
  const safeQty = Number.isFinite(qty) && qty > 0 ? qty : row.base.quantity;
  const factor = row.base.quantity > 0 ? safeQty / row.base.quantity : 1;
  return {
    ...row,
    qty: safeQty,
    grams: Math.round(row.base.grams * factor),
    kcal: Math.round(row.base.kcal * factor),
    protein: Math.round(row.base.protein * factor),
    carbs: Math.round(row.base.carbs * factor),
    fat: Math.round(row.base.fat * factor),
  };
}

export default function FoodLogPage() {
  const [text, setText] = useState('');
  const [parsing, setParsing] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [rows, setRows] = useState<ParsedRow[]>([]);
  const [question, setQuestion] = useState<string | null>(null);

  const [meals, setMeals] = useState<MealRow[]>([]);
  const [targets, setTargets] = useState<Targets | null>(null);

  const loadToday = useCallback(async () => {
    try {
      // The server's day, not the device's: a phone on another timezone must not
      // ask for a different date than the one the meal was saved into.
      const targetsRes = await fetch('/api/nutrition-target');
      const targetsData = targetsRes.ok ? await targetsRes.json() : null;
      const day =
        targetsData && typeof targetsData.today === 'string' && targetsData.today
          ? targetsData.today
          : today();

      const mealsRes = await fetch(`/api/meals?date=${day}`);
      const mealsData = mealsRes.ok ? await mealsRes.json() : null;

      setMeals(Array.isArray(mealsData) ? mealsData : []);
      setTargets(targetsData && typeof targetsData === 'object' ? targetsData : null);
    } catch {
      // The day's numbers stay as they were; the parse and save flows still work.
    }
  }, []);

  useEffect(() => {
    queueMicrotask(() => {
      loadToday();
    });
  }, [loadToday]);

  async function handleParse() {
    const trimmed = text.trim();
    if (!trimmed) {
      setError('اكتب أكلت إيه الأول.');
      return;
    }

    setParsing(true);
    setError(null);

    try {
      const res = await fetch('/api/nutrition/parse', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: trimmed }),
      });
      const data = await res.json().catch(() => null);

      if (!res.ok) {
        setRows([]);
        setQuestion(null);
        setError(readableError(data, 'مش قادرين نحلّل الكلام دلوقتي. جرّب تاني.'));
        return;
      }

      const items: ParsedItem[] = Array.isArray(data?.items) ? data.items : [];
      const nextQuestion =
        typeof data?.question === 'string' && data.question.trim() ? data.question.trim() : null;

      setQuestion(nextQuestion);

      if (nextQuestion) {
        setRows([]);
        return;
      }

      if (items.length === 0) {
        setRows([]);
        setError('مافهمناش أكل في الكلام ده. زوّد تفاصيل أو اكتبها بطريقة تانية.');
        return;
      }

      setRows(
        items.map((item) => {
          const base: ParsedItem = {
            food_id: item.food_id ?? null,
            name_ar: item.name_ar,
            quantity: num(item.quantity),
            unit: item.unit,
            grams: num(item.grams),
            kcal: num(item.kcal),
            protein: num(item.protein),
            carbs: num(item.carbs),
            fat: num(item.fat),
            confidence: num(item.confidence),
          };
          return { ...base, qty: base.quantity, base };
        }),
      );
    } catch {
      setError('في مشكلة في الاتصال. جرّب تاني.');
    } finally {
      setParsing(false);
    }
  }

  function setQuantity(index: number, value: number) {
    setRows((current) =>
      current.map((row, i) => (i === index ? scaled(row, Math.round(value * 2) / 2) : row)),
    );
  }

  function removeRow(index: number) {
    setRows((current) => current.filter((_, i) => i !== index));
  }

  async function handleSave() {
    if (rows.length === 0) return;

    setSaving(true);
    setError(null);

    try {
      const res = await fetch('/api/nutrition/log', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          text: text.trim() || null,
          items: rows.map((row) => ({
            food_id: row.food_id,
            name_ar: row.name_ar,
            quantity: row.qty,
            unit: row.unit,
            grams: row.grams,
            kcal: row.kcal,
            protein: row.protein,
            carbs: row.carbs,
            fat: row.fat,
            confidence: row.confidence,
          })),
        }),
      });
      const data = await res.json().catch(() => null);

      if (!res.ok) {
        setError(readableError(data, 'مش قادرين نسجّل الأكل دلوقتي. جرّب تاني.'));
        return;
      }

      setRows([]);
      setQuestion(null);
      setText('');
      toast.success('اتسجل. حسبنا الباقي من النهاردة.');
      await loadToday();
    } catch {
      setError('في مشكلة في الاتصال. جرّب تاني.');
    } finally {
      setSaving(false);
    }
  }

  const consumed = meals.reduce((sum, meal) => sum + num(meal.calories), 0);
  const target = num(targets?.target_calories);
  const remaining = Math.max(target - consumed, 0);
  const consumedPercent = target > 0 ? Math.min((consumed / target) * 100, 100) : 0;

  const proteinTarget = num(targets?.protein_g);
  const proteinConsumed = meals.reduce((sum, meal) => sum + num(meal.protein_g), 0);
  const proteinLeft = Math.max(proteinTarget - proteinConsumed, 0);

  const draftKcal = rows.reduce((sum, row) => sum + row.kcal, 0);
  const draftProtein = rows.reduce((sum, row) => sum + row.protein, 0);
  const hasDraft = rows.length > 0;

  return (
    <div className="apx" dir="rtl" lang="ar">
      <div className="mx-auto w-full max-w-[520px] px-[18px] lg:max-w-[1000px]">
        <div className="flex items-center justify-between gap-3 py-5">
          <Link
            href="/dashboard"
            className="apx-link inline-flex items-center gap-1.5 no-underline"
          >
            <svg
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
              className="h-3.5 w-3.5"
              aria-hidden="true"
            >
              <path d="m9 6 6 6-6 6" />
            </svg>
            رجوع للوحة
          </Link>
          <div className="apx-brand" style={{ padding: 0 }}>
            <span className="apx-brand-dot" />
            أبيكس فيت
          </div>
        </div>

        <h1 className="apx-h1">اكلت إيه النهاردة؟</h1>
        <p className="apx-sub">اكتبها بالمصري زي ما بتتكلم، وإحنا نحوّلها لسعرات وبروتين.</p>

        <div className="mt-5 grid gap-4 lg:grid-cols-[1.1fr_0.9fr] lg:items-start">
          <div className="min-w-0">
            <div className="apx-card">
              <label className="apx-label" htmlFor="food-text">
                اللي أكلته
              </label>
              <textarea
                id="food-text"
                rows={3}
                value={text}
                onChange={(event) => setText(event.target.value)}
                placeholder="مثال: أكلت طبق كشري ونص فرخة وكوباية شاي بلبن"
                className="apx-input"
                style={{ resize: 'vertical', lineHeight: 1.8 }}
              />

              <div className="mt-3">
                <span className="text-[11px] font-bold text-[#7B7B84]">أمثلة</span>
                <div className="mt-1.5 flex w-full min-w-0 gap-2 overflow-x-auto pb-1 lg:flex-wrap lg:overflow-visible">
                  {EXAMPLES.map((example) => (
                    <button
                      key={example}
                      type="button"
                      onClick={() => setText(example)}
                      className="shrink-0 whitespace-nowrap rounded-full border border-[#E9E9EB] bg-white px-3 py-1.5 text-[11.5px] font-bold text-[#4A4A52] transition-colors hover:border-[#F0531B]/40 hover:text-[#F0531B]"
                    >
                      {example}
                    </button>
                  ))}
                </div>
              </div>

              {error && (
                <p
                  role="alert"
                  className="mt-3 rounded-xl px-3 py-2.5 text-[12.5px] leading-[1.7] text-[#131316]"
                  style={{ background: '#FFF0E9', border: '1px solid rgba(240,83,27,0.25)' }}
                >
                  {error}
                </p>
              )}

              <button
                type="button"
                onClick={handleParse}
                disabled={parsing}
                className={`apx-btn mt-3${hasDraft || question ? ' apx-btn-ghost' : ''}`}
              >
                {parsing ? 'بنحلّل...' : hasDraft || question ? 'حلّل الكلام الجديد' : 'حلّل'}
              </button>
            </div>

            {question && (
              <div
                className="mt-3 rounded-[20px] p-4"
                style={{ background: '#FFF0E9', border: '1px solid rgba(240,83,27,0.25)' }}
              >
                <div className="flex items-center gap-2 text-[12px] font-extrabold text-[#F0531B]">
                  <svg
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="1.8"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    className="h-4 w-4"
                    aria-hidden="true"
                  >
                    <circle cx="12" cy="12" r="9" />
                    <path d="M9.5 9.2a2.6 2.6 0 1 1 3.6 2.4c-.7.3-1.1 1-1.1 1.8v.3" />
                    <path d="M12 17.2h.01" />
                  </svg>
                  محتاجين توضيح
                </div>
                <p className="mt-1.5 text-[14.5px] leading-[1.8] text-[#131316]">{question}</p>
                <p className="mt-2 text-[11.5px] leading-[1.7] text-[#7B7B84]">
                  زوّد التفاصيل في الكلام فوق واضغط «حلّل» تاني.
                </p>
              </div>
            )}

            {hasDraft && (
              <div className="apx-card mt-3">
                <div className="flex items-baseline justify-between gap-2">
                  <b className="text-[15px] text-[#131316]">اللي فهمناه</b>
                  <span className="text-[11.5px] text-[#7B7B84]">عدّل الكمية لو مش مظبوطة</span>
                </div>

                <div className="mt-3 flex flex-col gap-2">
                  {rows.map((row, index) => (
                    <div key={`${row.food_id ?? row.name_ar}-${index}`} className="rounded-2xl bg-[#F4F4F5] p-3">
                      <div className="flex items-start justify-between gap-2">
                        <div className="min-w-0">
                          <p className="text-[14.5px] font-bold text-[#131316]">{row.name_ar}</p>
                          <p className="mt-0.5 text-[11.5px] text-[#7B7B84]">
                            {row.unit} · {row.grams} جم
                            {row.confidence > 0 && row.confidence < 0.7 ? ' · تقدير' : ''}
                          </p>
                        </div>

                        <div className="flex shrink-0 items-center gap-2">
                          <div>
                            <span className="text-[15px] font-extrabold text-[#131316]">{row.kcal}</span>
                            <span className="text-[11px] text-[#7B7B84]"> سعرة</span>
                          </div>
                          <button
                            type="button"
                            onClick={() => removeRow(index)}
                            aria-label={`شيل ${row.name_ar}`}
                            className="flex h-7 w-7 items-center justify-center rounded-lg bg-white text-[#9A9AA2] transition-colors hover:text-[#F0531B]"
                          >
                            <svg
                              viewBox="0 0 24 24"
                              fill="none"
                              stroke="currentColor"
                              strokeWidth="2"
                              strokeLinecap="round"
                              strokeLinejoin="round"
                              className="h-3.5 w-3.5"
                              aria-hidden="true"
                            >
                              <path d="M18 6 6 18M6 6l12 12" />
                            </svg>
                          </button>
                        </div>
                      </div>

                      <div className="mt-2.5 flex flex-wrap items-center justify-between gap-2">
                        <div className="flex items-center gap-1.5">
                          <button
                            type="button"
                            onClick={() => setQuantity(index, row.qty - 0.5)}
                            aria-label={`قلّل كمية ${row.name_ar}`}
                            className="flex h-8 w-8 items-center justify-center rounded-xl border border-[#E4E4E7] bg-white text-[#131316] transition-colors hover:border-[#F0531B]/40 hover:text-[#F0531B]"
                          >
                            <svg
                              viewBox="0 0 24 24"
                              fill="none"
                              stroke="currentColor"
                              strokeWidth="2"
                              strokeLinecap="round"
                              className="h-3.5 w-3.5"
                              aria-hidden="true"
                            >
                              <path d="M5 12h14" />
                            </svg>
                          </button>
                          <input
                            type="number"
                            inputMode="decimal"
                            step="0.5"
                            min="0.5"
                            dir="ltr"
                            aria-label={`كمية ${row.name_ar}`}
                            value={row.qty}
                            onChange={(event) => setQuantity(index, Number(event.target.value))}
                            className="h-8 w-[58px] rounded-xl border border-[#E4E4E7] bg-white text-center text-[13px] font-bold text-[#131316] outline-none focus:border-[#F0531B]"
                          />
                          <button
                            type="button"
                            onClick={() => setQuantity(index, row.qty + 0.5)}
                            aria-label={`زوّد كمية ${row.name_ar}`}
                            className="flex h-8 w-8 items-center justify-center rounded-xl border border-[#E4E4E7] bg-white text-[#131316] transition-colors hover:border-[#F0531B]/40 hover:text-[#F0531B]"
                          >
                            <svg
                              viewBox="0 0 24 24"
                              fill="none"
                              stroke="currentColor"
                              strokeWidth="2"
                              strokeLinecap="round"
                              className="h-3.5 w-3.5"
                              aria-hidden="true"
                            >
                              <path d="M12 5v14M5 12h14" />
                            </svg>
                          </button>
                          <span className="text-[11.5px] text-[#7B7B84]">{row.unit}</span>
                        </div>

                        <div className="text-[11.5px] text-[#7B7B84]">
                          بروتين {row.protein} · كارب {row.carbs} · دهون {row.fat}
                        </div>
                      </div>
                    </div>
                  ))}
                </div>

                <div className="mt-3 flex items-baseline justify-between border-t border-[#E9E9EB] pt-3">
                  <span className="text-[12px] text-[#7B7B84]">المجموع</span>
                  <span className="text-[13px] font-extrabold text-[#131316]">
                    {draftKcal} سعرة · بروتين {draftProtein} جم
                  </span>
                </div>

                <button type="button" onClick={handleSave} disabled={saving} className="apx-btn mt-3">
                  {saving ? 'بنسجّل...' : 'سجّل'}
                </button>
              </div>
            )}
          </div>

          <div className="min-w-0">
            <div className="apx-card">
              <div className="flex items-baseline justify-between gap-2">
                <b className="text-[15px] text-[#131316]">باقي النهاردة</b>
                {target > 0 && (
                  <span className="text-[11.5px] text-[#7B7B84]">الهدف {target} سعرة</span>
                )}
              </div>

              {target > 0 ? (
                <>
                  <div className="mt-2 flex items-baseline gap-1.5">
                    <span className="text-[30px] font-extrabold leading-none text-[#131316]">{remaining}</span>
                    <span className="text-[12.5px] text-[#7B7B84]">سعرة</span>
                  </div>

                  <div className="mt-3 h-2 w-full overflow-hidden rounded-full bg-[#F4F4F5]">
                    <i
                      className="block h-full rounded-full"
                      style={{ width: `${consumedPercent}%`, background: '#F0531B' }}
                    />
                  </div>

                  <div className="mt-2 flex justify-between text-[11.5px] text-[#7B7B84]">
                    <span>اتاكل {consumed} سعرة</span>
                    <span>من {target}</span>
                  </div>

                  {proteinTarget > 0 && (
                    <p className="mt-3 text-[12.5px] text-[#131316]">
                      باقي بروتين <b>{proteinLeft} جم</b> من {proteinTarget}
                    </p>
                  )}
                </>
              ) : (
                <p className="apx-sub mt-2">هدف السعرات مش متاح دلوقتي، فمش قادرين نحسب الباقي.</p>
              )}
            </div>

            <div className="mt-4">
              <div className="mb-2 flex items-baseline justify-between px-0.5">
                <b className="text-[13.5px] text-[#131316]">اتسجل النهاردة</b>
                {meals.length > 0 && (
                  <span className="text-[11.5px] text-[#7B7B84]">{mealsCount(meals.length)}</span>
                )}
              </div>

              {meals.length === 0 ? (
                <div className="apx-card">
                  <p className="apx-sub">لسه مفيش حاجة مسجلة النهاردة.</p>
                </div>
              ) : (
                <div className="flex flex-col gap-2">
                  {meals.map((meal, index) => (
                    <div
                      key={meal.id ?? index}
                      className="flex items-center justify-between gap-2 rounded-2xl border border-[#E9E9EB] bg-white px-3.5 py-3"
                    >
                      <span className="min-w-0 truncate text-[13.5px] font-bold text-[#131316]">
                        {meal.name && meal.name.trim() ? meal.name : 'أكلة مسجلة'}
                      </span>
                      <span className="shrink-0 text-[12.5px] text-[#7B7B84]">
                        {Math.round(num(meal.calories))} سعرة
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
