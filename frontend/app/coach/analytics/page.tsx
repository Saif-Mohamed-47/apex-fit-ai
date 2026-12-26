'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';
import { firstName, shortDateAr } from '@/lib/ar';
import '@/app/dashboard/dashboard.css';
import ApexMark from '@/components/ApexMark';

type Weight = {
  current_kg: number | null;
  as_of: string | null;
  source: string | null;
  change_kg: number | null;
  readings_in_window: number;
};

type Client = {
  client_id: number;
  email: string;
  full_name: string | null;
  goal: string;
  weight: Weight;
  workouts: { days_trained: number; sets_logged: number; last_trained_on: string | null };
  meals: { days_logged: number; days_in_window: number; ratio: number; last_logged_on: string | null };
  last_check_in: {
    logged_at: string;
    weight_kg: number;
    sleep_hours: number | null;
    energy_rating: number | null;
    soreness_rating: number | null;
    notes: string | null;
  } | null;
};

type Analytics = {
  coach_id: number;
  generated_at: string;
  window: Record<string, number>;
  count: number;
  summary?: {
    clients: number;
    active_last_7_days: number;
    average_adherence: number | null;
    workout_window_days: number;
  };
  clients: Client[];
};

const GOAL: Record<string, string> = {
  lose_fat: 'تنشيف',
  gain_muscle: 'تضخيم',
  maintain: 'لياقة وثبات',
};

function daysWord(count: number): string {
  if (count === 1) return 'يوم واحد';
  if (count === 2) return 'يومين';
  return count <= 10 ? `${count} أيام` : `${count} يوم`;
}

function kg(value: number | null): string {
  return value === null || value === undefined ? 'مفيش داتا' : `${Math.round(value * 10) / 10} كجم`;
}

export default function CoachAnalyticsPage() {
  const [data, setData] = useState<Analytics | null>(null);
  const [loading, setLoading] = useState(true);

import { useEffect, useState } from 'react';
import Link from 'next/link';
import { firstName, shortDateAr } from '@/lib/ar';
import '@/app/dashboard/dashboard.css';
import ApexMark from '@/components/ApexMark';

type Weight = {
  current_kg: number | null;
  as_of: string | null;
  source: string | null;
  change_kg: number | null;
  readings_in_window: number;
};

type Client = {
  client_id: number;
  email: string;
  full_name: string | null;
  goal: string;
  weight: Weight;
  workouts: { days_trained: number; sets_logged: number; last_trained_on: string | null };
  meals: { days_logged: number; days_in_window: number; ratio: number; last_logged_on: string | null };
  last_check_in: {
    logged_at: string;
    weight_kg: number;
    sleep_hours: number | null;
    energy_rating: number | null;
    soreness_rating: number | null;
    notes: string | null;
  } | null;
};

type Analytics = {
  coach_id: number;
  generated_at: string;
  window: Record<string, number>;
  count: number;
  summary?: {
    clients: number;
    active_last_7_days: number;
    average_adherence: number | null;
    workout_window_days: number;
  };
  clients: Client[];
};

const GOAL: Record<string, string> = {
  lose_fat: 'تنشيف',
  gain_muscle: 'تضخيم',
  maintain: 'لياقة وثبات',
};

function daysWord(count: number): string {
  if (count === 1) return 'يوم واحد';
  if (count === 2) return 'يومين';
  return count <= 10 ? `${count} أيام` : `${count} يوم`;
}

function kg(value: number | null): string {
  return value === null || value === undefined ? 'مفيش داتا' : `${Math.round(value * 10) / 10} كجم`;
}

export default function CoachAnalyticsPage() {
  const [data, setData] = useState<Analytics | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    (async () => {
      try {
        const res = await fetch('/api/coach/analytics', { cache: 'no-store' });
        if (res.status === 403) {
          // Analytics belong to a licensed coach; without one the coach
          // dashboard is where the license is turned on.
          window.location.assign('/coach/dashboard?tab=license');
          return;
        }
        if (!res.ok) throw new Error('failed');
        setData((await res.json()) as Analytics);
      } catch {
        setError('مش قادرين نجيب التحليلات دلوقتي. جرّب تحدّث الصفحة.');
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  const workoutDays = data?.window?.workout_window_days ?? 7;
  const mealDays = data?.window?.meal_logging_window_days ?? 7;

  return (
    <div className="apx" dir="rtl" lang="ar">
      <div className="mx-auto w-full max-w-[520px] px-[18px] lg:max-w-[980px]">
        <div className="flex items-center justify-between gap-3 py-5">
          <Link href="/coach/dashboard" className="apx-link" style={{ textDecoration: 'none' }}>
            رجوع للوحة الكوتش
          </Link>
          <div className="apx-brand" style={{ padding: 0 }}>
            <ApexMark size={22} />
            أبيكس فيت
          </div>
        </div>

        <h1 className="apx-h1">تحليلات المتدربين</h1>
        <p className="apx-sub">
          التمرين آخر {daysWord(workoutDays)}، والأكل آخر {daysWord(mealDays)}، والوزن من آخر قياس.
        </p>

        {loading && <p className="apx-sub mt-4">بنحمّل...</p>}
        {error && (
          <p
            role="alert"
            className="mt-4 rounded-xl px-3 py-2.5 text-[12.5px] leading-[1.7] text-[#131316]"
            style={{ background: '#FFF0E9', border: '1px solid rgba(240,83,27,0.25)' }}
          >
            {error}
          </p>
        )}

        {!loading && data && data.summary && (
          <div className="mt-4 grid grid-cols-3 gap-2">
            <div className="apx-card">
              <p className="text-[10.5px] text-[#6B6B74]">المتدربين</p>
              <p className="mt-0.5 text-[18px] font-black text-[#131316]">{data.summary.clients}</p>
            </div>
            <div className="apx-card">
              <p className="text-[10.5px] text-[#6B6B74]">نشطين آخر أسبوع</p>
              <p className="mt-0.5 text-[18px] font-black text-[#F0531B]">{data.summary.active_last_7_days}</p>
            </div>
            <div className="apx-card">
              <p className="text-[10.5px] text-[#6B6B74]">متوسط الالتزام</p>
              <p className="mt-0.5 text-[18px] font-black text-[#131316]">
                {data.summary.average_adherence === null
                  ? '—'
                  : `${Math.round(data.summary.average_adherence * 100)}%`}
              </p>
            </div>
          </div>
        )}

        {!loading && data && data.clients.length === 0 && (
          <div className="apx-card mt-4">
            <p className="apx-sub">مفيش متدربين مرتبطين بيك لسه، فمفيش أرقام تتحلل.</p>
          </div>
        )}

        {!loading && data && data.clients.length > 0 && (
          <div className={`mt-4 grid gap-3 ${data.clients.length > 1 ? 'md:grid-cols-2' : 'mx-auto w-full max-w-xl'}`}>
            {data.clients.map((client) => {
              const change = client.weight.change_kg;
              const trained = client.workouts.days_trained;
              const logged = client.meals.days_logged;
              return (
                <Link
                  key={client.client_id}
                  href={`/coach/analytics/${client.client_id}`}
                  className="apx-card block"
                  style={{ textDecoration: 'none' }}
                >
                  <div className="flex items-baseline justify-between gap-2">
                    <b className="text-[15px] text-[#131316]">
                      {firstName(client.full_name, client.email)}
                    </b>
                    <span className="rounded-full bg-[#F4F4F5] px-2 py-0.5 text-[10.5px] font-bold text-[#6B6B74]">
                      {GOAL[client.goal] || 'هدف مش محدد'}
                    </span>
                  </div>

                  <div className="mt-3 grid grid-cols-3 gap-2">
                    <div className="rounded-xl bg-[#F4F4F5] px-2.5 py-2">
                      <p className="text-[10.5px] text-[#6B6B74]">الوزن</p>
                      <p className="mt-0.5 text-[13px] font-extrabold text-[#131316]">
                        {kg(client.weight.current_kg)}
                      </p>
                      {change !== null && change !== undefined && change !== 0 && (
                        <p className="text-[10.5px] font-bold text-[#F0531B]">
                          {change > 0 ? `+${change}` : change} كجم
                        </p>
                      )}
                    </div>
                    <div className="rounded-xl bg-[#F4F4F5] px-2.5 py-2">
                      <p className="text-[10.5px] text-[#6B6B74]">تمرين</p>
                      <p className="mt-0.5 text-[13px] font-extrabold text-[#131316]">
                        {trained === 0 ? 'مفيش' : `${trained} من ${workoutDays}`}
                      </p>
                      <p className="text-[10.5px] text-[#6B6B74]">{client.workouts.sets_logged} سيت</p>
                    </div>
                    <div className="rounded-xl bg-[#F4F4F5] px-2.5 py-2">
                      <p className="text-[10.5px] text-[#6B6B74]">أكل</p>
                      <p className="mt-0.5 text-[13px] font-extrabold text-[#131316]">
                        {logged === 0 ? 'مفيش' : `${logged} من ${client.meals.days_in_window}`}
                      </p>
                      <p className="text-[10.5px] text-[#6B6B74]">
                        {client.meals.last_logged_on
                          ? `آخر مرة ${shortDateAr(client.meals.last_logged_on)}`
                          : 'ولا يوم'}
                      </p>
                    </div>
                  </div>

                  <p className="mt-3 text-[11.5px] text-[#6B6B74]">
                    {client.last_check_in
                      ? `آخر تقرير ${shortDateAr(client.last_check_in.logged_at.slice(0, 10))} · وزن ${
                          client.last_check_in.weight_kg
                        } كجم`
                      : 'مفيش تقرير أسبوعي لسه'}
                  </p>
                </Link>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
