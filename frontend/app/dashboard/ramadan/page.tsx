'use client';

import { useCallback, useEffect, useState } from 'react';
import Link from 'next/link';
import { arabicDate } from '@/lib/ar';
import '@/app/dashboard/dashboard.css';
import ApexMark from '@/components/ApexMark';

type Share = { kcal: number; protein_g: number; carbs_g: number; fat_g: number };
type PlanPart = Share & { share: number };
type Plan = { iftar: PlanPart; between: PlanPart; suhoor: PlanPart; total: Share };

type NextWindow = { kind: string; label: string; at: string; minutes_until: number };

type Status = {
  fasting_today: boolean;
  fasting_now: boolean;
  can_eat_now: boolean;
  window: string;
  hours_to_iftar: number | null;
  suhoor_time: string;
  fajr_time: string;
  iftar_time: string;
  fasting_hours: number;
  training_timing: string;
  training_advice: string;
  now: string;
  next_window: NextWindow;
  food_rule: string;
};

type Settings = {
  enabled: boolean;
  fasting: boolean;
  suhoor_time: string;
  fajr_time: string;
  iftar_time: string;
  training_timing: string;
};

type Ramadan = {
  enabled: boolean;
  settings: Settings | null;
  status: Status | null;
  plan: Plan | null;
  today?: string | null;
};

const TRAINING = [
  { value: 'before_iftar', label: 'قبل الفطار' },
  { value: 'after_iftar', label: 'بعد الفطار' },
];

/** A number a person can read: no data is said out loud, never shown as zero. */
function num(value: number | null | undefined, unit: string): string {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return 'مفيش داتا';
  return `${Math.round(Number(value))} ${unit}`;
}

/** Minutes between two "HH:MM" clock times, wrapping past midnight. */
function minutesBetween(from: string, to: string): number | null {
  const parse = (value: string) => {
    const [h, m] = value.split(':').map(Number);
    return Number.isNaN(h) || Number.isNaN(m) ? null : h * 60 + m;
  };
  const start = parse(from);
  const end = parse(to);
  if (start === null || end === null) return null;
  return (((end - start) % 1440) + 1440) % 1440;
}

/** "فاضل ساعتين و20 دقيقة" instead of "140". */
function untilText(minutes: number): string {
  const safe = Math.max(Math.round(minutes), 0);
  const hours = Math.floor(safe / 60);
  const rest = safe % 60;
  if (hours === 0) return `${rest} دقيقة`;
  if (rest === 0) return `${hours} ساعة`;
  return `${hours} ساعة و${rest} دقيقة`;
}

function Switch({
  on,
  onClick,
  label,
}: {
  on: boolean;
  onClick: () => void;
  label: string;
}) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={on}
      aria-label={label}
      onClick={onClick}
      className="apx-switch"
      data-on={on ? '1' : '0'}
    >
      <i />
    </button>
  );
}

export default function RamadanPage() {
  const [data, setData] = useState<Ramadan | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [form, setForm] = useState<Settings>({
    enabled: false,
    fasting: true,
    suhoor_time: '03:30',
    fajr_time: '04:00',
    iftar_time: '18:00',
    training_timing: 'after_iftar',
  });

  const apply = useCallback((payload: Ramadan) => {
    setData(payload);
    if (payload.settings) {
      setForm({
        enabled: payload.settings.enabled,
        fasting: payload.settings.fasting,
        suhoor_time: payload.settings.suhoor_time,
        fajr_time: payload.settings.fajr_time,
        iftar_time: payload.settings.iftar_time,
        training_timing: payload.settings.training_timing,
      });
    }
  }, []);

  const load = useCallback(async () => {
    try {
      const res = await fetch('/api/ramadan', { cache: 'no-store' });
      if (!res.ok) throw new Error('failed');
      apply((await res.json()) as Ramadan);
    } catch {
      setError('مش قادرين نحمل وضع رمضان دلوقتي. جرّب تحدّث الصفحة.');
    } finally {
      setLoading(false);
    }
  }, [apply]);

  useEffect(() => {
    // Next tick: the first paint should not be interrupted by a state write.
    const timer = setTimeout(load, 0);
    return () => clearTimeout(timer);
  }, [load]);

  const save = async (next: Settings) => {
    setSaving(true);
    setError(null);
    try {
      const res = await fetch('/api/ramadan', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          enabled: next.enabled,
          fasting: next.fasting,
          suhoor_time: next.suhoor_time,
          fajr_time: next.fajr_time,
          iftar_time: next.iftar_time,
          training_timing: next.training_timing,
        }),
      });
      const body = await res.json().catch(() => ({}));
      if (!res.ok) {
        setError(body?.detail || 'مش قادرين نحفظ. جرّب تاني.');
        return;
      }
      apply(body as Ramadan);
    } catch {
      setError('مش قادرين نحفظ. جرّب تاني.');
    } finally {
      setSaving(false);
    }
  };

  const status = data?.status ?? null;
  const plan = data?.plan ?? null;
  const on = Boolean(data?.enabled);
  const fastingMinutes = status ? minutesBetween(status.fajr_time, status.iftar_time) : null;

  return (
    <div className="apx" dir="rtl" lang="ar">
      <div className="mx-auto w-full max-w-[520px] px-[18px] lg:max-w-[900px]">
        <div className="flex items-center justify-between gap-3 py-5">
          <Link href="/dashboard" className="apx-link" style={{ textDecoration: 'none' }}>
            رجوع للوحة
          </Link>
          <div className="apx-brand" style={{ padding: 0 }}>
            <ApexMark size={22} />
            أبيكس فيت
          </div>
        </div>

        <h1 className="apx-h1">وضع رمضان</h1>
        <p className="apx-sub">
          {arabicDate(new Date())} · مواعيد صيامك، وتوزيع أكل النهاردة عليها.
        </p>

        {loading && <p className="apx-sub mt-4">بنحمّل...</p>}

        {!loading && (
          <div className="mt-5 grid gap-4 lg:grid-cols-2 lg:items-start">
            <div className="apx-card">
              <div className="apx-row">
                <div>
                  <b className="text-[15px] text-[#131316]">شغّل وضع رمضان</b>
                  <p className="apx-sub mt-0.5">بيوقف تنبيهات الأكل في وقت الصيام ويقسّم سعراتك.</p>
                </div>
                <Switch
                  on={form.enabled}
                  label="تشغيل وضع رمضان"
                  onClick={() => save({ ...form, enabled: !form.enabled })}
                />
              </div>

              {form.enabled && (
                <>
                  <div className="apx-row mt-4 border-t border-[#E9E9EB] pt-4">
                    <div>
                      <b className="text-[14px] text-[#131316]">صايم النهاردة</b>
                      <p className="apx-sub mt-0.5">لو مفطر، مفيش تقسيم ولا منع أكل.</p>
                    </div>
                    <Switch
                      on={form.fasting}
                      label="صايم النهاردة"
                      onClick={() => save({ ...form, fasting: !form.fasting })}
                    />
                  </div>

                  <div className="mt-4 grid grid-cols-3 gap-2">
                    {[
                      { id: 'suhoor', label: 'السحور', key: 'suhoor_time' as const },
                      { id: 'fajr', label: 'الفجر', key: 'fajr_time' as const },
                      { id: 'iftar', label: 'الفطار', key: 'iftar_time' as const },
                    ].map((field) => (
                      <div key={field.id}>
                        <label className="apx-label" htmlFor={field.id}>{field.label}</label>
                        <input
                          id={field.id}
                          type="text"
                          inputMode="numeric"
                          dir="ltr"
                          placeholder="04:30"
                          maxLength={5}
                          className="apx-input text-center"
                          value={form[field.key]}
                          onChange={(e) => setForm({ ...form, [field.key]: e.target.value })}
                        />
                      </div>
                    ))}
                  </div>
                  <p className="mt-1.5 text-[11px] text-[#6B6B74]">
                    الساعة بنظام 24 ساعة، زي 04:30 و17:20.
                  </p>

                  <div className="mt-4">
                    <span className="apx-label">تمرينك إمتى؟</span>
                    <div className="apx-seg">
                      {TRAINING.map((option) => (
                        <button
                          key={option.value}
                          type="button"
                          data-on={form.training_timing === option.value ? '1' : '0'}
                          onClick={() => save({ ...form, training_timing: option.value })}
                        >
                          {option.label}
                        </button>
                      ))}
                    </div>
                  </div>

                  <button
                    type="button"
                    className="apx-btn mt-4"
                    disabled={saving}
                    onClick={() => save(form)}
                  >
                    {saving ? 'بنحفظ...' : 'احفظ المواعيد'}
                  </button>
                </>
              )}

              {!form.enabled && (
                <p className="apx-sub mt-3">
                  الوضع مقفول. أول ما تشغّله هنسألك مواعيد السحور والفجر والفطار، ونقسّم سعراتك
                  على الفطار واللي بينهم والسحور.
                </p>
              )}

              {error && (
                <p
                  role="alert"
                  className="mt-3 rounded-xl px-3 py-2.5 text-[12.5px] leading-[1.7] text-[#131316]"
                  style={{ background: '#FFF0E9', border: '1px solid rgba(240,83,27,0.25)' }}
                >
                  {error}
                </p>
              )}
            </div>

            {on && status && (
              <div className="apx-card">
                <div className="flex items-baseline justify-between gap-2">
                  <b className="text-[15px] text-[#131316]">النهاردة</b>
                  <span className="text-[11.5px] text-[#6B6B74]">
                    صيام {fastingMinutes === null ? 'مفيش داتا' : untilText(fastingMinutes)}
                  </span>
                </div>

                <p className="mt-2 text-[15px] font-extrabold text-[#131316]">
                  {status.fasting_now
                    ? `صايم دلوقتي · فاضل ${untilText(
                        status.next_window.minutes_until
                      )} على الفطار`
                    : status.can_eat_now
                      ? 'مش صايم دلوقتي'
                      : 'مش صايم النهاردة'}
                </p>

                <div className="mt-3 rounded-2xl bg-[#F4F4F5] px-3.5 py-3">
                  <p className="text-[12.5px] text-[#131316]">{status.food_rule}</p>
                  <p className="mt-1.5 text-[11.5px] text-[#6B6B74]">
                    {status.next_window.label} {status.next_window.at} · فاضل{' '}
                    {untilText(status.next_window.minutes_until)}
                  </p>
                </div>

                <div className="mt-3 flex items-baseline justify-between gap-2 text-[12px] text-[#6B6B74]">
                  <span>سحور {status.suhoor_time}</span>
                  <span>فجر {status.fajr_time}</span>
                  <span>فطار {status.iftar_time}</span>
                </div>

                <div className="mt-3 border-t border-[#E9E9EB] pt-3">
                  <b className="text-[13px] text-[#131316]">نصيحة التمرين</b>
                  <p className="mt-1 text-[12.5px] leading-[1.8] text-[#131316]">
                    {status.training_advice}
                  </p>
                </div>
              </div>
            )}

            {on && plan && (
              <div className="apx-card lg:col-span-2">
                <div className="flex items-baseline justify-between gap-2">
                  <b className="text-[15px] text-[#131316]">توزيع النهاردة</b>
                  <span className="text-[11.5px] text-[#6B6B74]">
                    الهدف {num(plan.total.kcal, 'سعرة')}
                  </span>
                </div>

                <div className="mt-3 grid gap-2 sm:grid-cols-3">
                  {[
                    { key: 'iftar', title: 'الفطار', part: plan.iftar },
                    { key: 'between', title: 'بين الفطار والسحور', part: plan.between },
                    { key: 'suhoor', title: 'السحور', part: plan.suhoor },
                  ].map(({ key, title, part }) => (
                    <div key={key} className="rounded-2xl bg-[#F4F4F5] px-3.5 py-3">
                      <div className="flex items-baseline justify-between gap-2">
                        <b className="text-[13.5px] text-[#131316]">{title}</b>
                        <span className="text-[11px] text-[#6B6B74]">
                          {Math.round(part.share * 100)}%
                        </span>
                      </div>
                      <p className="mt-1.5 text-[19px] font-extrabold leading-none text-[#131316]">
                        {num(part.kcal, 'سعرة')}
                      </p>
                      <p className="mt-2 text-[11.5px] text-[#6B6B74]">
                        بروتين {num(part.protein_g, 'جم')} · كارب {num(part.carbs_g, 'جم')} · دهون{' '}
                        {num(part.fat_g, 'جم')}
                      </p>
                    </div>
                  ))}
                </div>

                <div className="mt-3 flex items-baseline justify-between border-t border-[#E9E9EB] pt-3">
                  <span className="text-[12px] text-[#6B6B74]">المجموع</span>
                  <span className="text-[13px] font-extrabold text-[#131316]">
                    {num(plan.total.kcal, 'سعرة')} · بروتين {num(plan.total.protein_g, 'جم')} ·
                    كارب {num(plan.total.carbs_g, 'جم')} · دهون {num(plan.total.fat_g, 'جم')}
                  </span>
                </div>
              </div>
            )}

            {on && !plan && (
              <div className="apx-card">
                <b className="text-[15px] text-[#131316]">توزيع النهاردة</b>
                <p className="apx-sub mt-1.5">
                  محتاجين هدف السعرات بتاعك الأول عشان نقسّمه على الفطار والسحور. كمّل بياناتك
                  في اللوحة.
                </p>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
