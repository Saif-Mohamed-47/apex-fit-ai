'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';
import { useParams } from 'next/navigation';
import { firstName, shortDateAr } from '@/lib/ar';
import '@/app/dashboard/dashboard.css';
import ApexMark from '@/components/ApexMark';

type Client = {
  client_id: number;
  email: string;
  full_name: string | null;
  goal: string;
  weight: {
    current_kg: number | null;
    as_of: string | null;
    source: string | null;
    change_kg: number | null;
    readings_in_window: number;
  };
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
  weight_series: { date: string; weight_kg: number }[];
  window: Record<string, number>;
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

function kg(value: number | null | undefined): string {
  return value === null || value === undefined ? 'مفيش داتا' : `${Math.round(value * 10) / 10} كجم`;
}

/** The weight line: two readings at least, and the axis is the readings themselves. */
function WeightLine({ series }: { series: { date: string; weight_kg: number }[] }) {
  if (series.length < 2) {
    return (
      <p className="apx-sub mt-2">
        محتاجين قياسين على الأقل عشان نرسم الخط. المتدرب عنده {series.length} قياس.
      </p>
    );
  }
  const width = 320;
  const height = 96;
  const values = series.map((point) => point.weight_kg);
  const min = Math.min(...values);
  const max = Math.max(...values);
  const span = max - min || 1;
  const points = series.map((point, index) => {
    // The page is right to left, so the oldest reading sits on the right and
    // the newest on the left, the way the dates are read.
    const x = width - (index / (series.length - 1)) * width;
    const y = height - ((point.weight_kg - min) / span) * (height - 16) - 8;
    return `${x.toFixed(1)},${y.toFixed(1)}`;
  });

  return (
    <div className="mt-2">
      <svg viewBox={`0 0 ${width} ${height}`} className="h-[96px] w-full" aria-hidden="true">
        <polyline
          points={points.join(' ')}
          fill="none"
          stroke="#F0531B"
          strokeWidth="2.5"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        {series.map((point, index) => {
          const [x, y] = points[index].split(',');
          return <circle key={point.date} cx={x} cy={y} r="3" fill="#F0531B" />;
        })}
      </svg>
      <div className="flex justify-between text-[11px] text-[#6B6B74]">
        <span>{shortDateAr(series[0].date)} · {series[0].weight_kg} كجم</span>
        <span>
          {shortDateAr(series[series.length - 1].date)} · {series[series.length - 1].weight_kg} كجم
        </span>
      </div>
    </div>
  );
}

export default function ClientAnalytics() {
  const params = useParams<{ clientId: string }>();
  const clientId = params?.clientId;
  const [data, setData] = useState<Client | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!clientId) return;
    (async () => {
      try {
        const res = await fetch(`/api/coach/analytics?client_id=${clientId}`, { cache: 'no-store' });
        if (!res.ok) throw new Error('failed');
        setData((await res.json()) as Client);
      } catch {
        setError('مش قادرين نجيب تحليلات المتدرب ده دلوقتي.');
      } finally {
        setLoading(false);
      }
    })();
  }, [clientId]);

  const workoutDays = data?.window?.workout_window_days ?? 7;

  return (
    <div className="apx" dir="rtl" lang="ar">
      <div className="mx-auto w-full max-w-[520px] px-[18px] lg:max-w-[900px]">
        <div className="flex items-center justify-between gap-3 py-5">
          <Link href="/coach/analytics" className="apx-link" style={{ textDecoration: 'none' }}>
            رجوع للتحليلات
          </Link>
          <div className="apx-brand" style={{ padding: 0 }}>
            <ApexMark size={22} />
            أبيكس فيت
          </div>
        </div>

        {loading && <p className="apx-sub">بنحمّل...</p>}
        {error && (
          <p
            role="alert"
            className="rounded-xl px-3 py-2.5 text-[12.5px] leading-[1.7] text-[#131316]"
            style={{ background: '#FFF0E9', border: '1px solid rgba(240,83,27,0.25)' }}
          >
            {error}
          </p>
        )}

        {data && (
          <>
            <h1 className="apx-h1">{firstName(data.full_name, data.email)}</h1>
            <p className="apx-sub">
              {GOAL[data.goal] || 'هدف مش محدد'} · {data.email}
            </p>

            <div className="mt-5 grid gap-3 md:grid-cols-2">
              <div className="apx-card">
                <div className="flex items-baseline justify-between gap-2">
                  <b className="text-[15px] text-[#131316]">الوزن</b>
                  <span className="text-[11.5px] text-[#6B6B74]">
                    {data.weight.source === 'weigh_in'
                      ? data.weight.as_of
                        ? `قياس ${shortDateAr(data.weight.as_of)}`
                        : 'من القياسات'
                      : data.weight.source === 'profile'
                        ? 'من البروفايل'
                        : 'مفيش قياس'}
                  </span>
                </div>
                <p className="mt-2 text-[26px] font-extrabold leading-none text-[#131316]">
                  {kg(data.weight.current_kg)}
                </p>
                {data.weight.change_kg !== null && data.weight.change_kg !== undefined && (
                  <p className="mt-1 text-[12px] font-bold text-[#F0531B]">
                    {data.weight.change_kg > 0 ? `+${data.weight.change_kg}` : data.weight.change_kg} كجم
                    في الفترة
                  </p>
                )}
                <WeightLine series={data.weight_series} />
              </div>

              <div className="apx-card">
                <div className="flex items-baseline justify-between gap-2">
                  <b className="text-[15px] text-[#131316]">التمرين</b>
                  <span className="text-[11.5px] text-[#6B6B74]">آخر {daysWord(workoutDays)}</span>
                </div>
                <p className="mt-2 text-[26px] font-extrabold leading-none text-[#131316]">
                  {data.workouts.days_trained === 0
                    ? 'مفيش'
                    : `${data.workouts.days_trained} من ${workoutDays}`}
                </p>
                <p className="mt-1 text-[12px] text-[#6B6B74]">
                  {data.workouts.sets_logged} سيت مسجل
                  {data.workouts.last_trained_on
                    ? ` · آخر تمرين ${shortDateAr(data.workouts.last_trained_on)}`
                    : ''}
                </p>

                <div className="mt-4 border-t border-[#E9E9EB] pt-3">
                  <div className="flex items-baseline justify-between gap-2">
                    <b className="text-[13px] text-[#131316]">الأكل</b>
                    <span className="text-[11.5px] text-[#6B6B74]">
                      آخر {daysWord(data.meals.days_in_window)}
                    </span>
                  </div>
                  <p className="mt-1.5 text-[13px] text-[#131316]">
                    {data.meals.days_logged === 0
                      ? 'مفيش يوم مسجل'
                      : `سجّل ${data.meals.days_logged} من ${data.meals.days_in_window} يوم`}
                  </p>
                  <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-[#F4F4F5]">
                    <i
                      className="block h-full rounded-full"
                      style={{ width: `${Math.round((data.meals.ratio || 0) * 100)}%`, background: '#F0531B' }}
                    />
                  </div>
                </div>
              </div>

              <div className="apx-card md:col-span-2">
                <b className="text-[15px] text-[#131316]">آخر تقرير أسبوعي</b>
                {data.last_check_in ? (
                  <>
                    <p className="mt-1 text-[11.5px] text-[#6B6B74]">
                      {shortDateAr(data.last_check_in.logged_at.slice(0, 10))}
                    </p>
                    <div className="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-4">
                      {[
                        { label: 'الوزن', value: `${data.last_check_in.weight_kg} كجم` },
                        {
                          label: 'النوم',
                          value:
                            data.last_check_in.sleep_hours === null
                              ? 'مفيش داتا'
                              : `${data.last_check_in.sleep_hours} ساعة`,
                        },
                        {
                          label: 'الطاقة',
                          value:
                            data.last_check_in.energy_rating === null
                              ? 'مفيش داتا'
                              : `${data.last_check_in.energy_rating} من 5`,
                        },
                        {
                          label: 'شد العضلات',
                          value:
                            data.last_check_in.soreness_rating === null
                              ? 'مفيش داتا'
                              : `${data.last_check_in.soreness_rating} من 5`,
                        },
                      ].map((cell) => (
                        <div key={cell.label} className="rounded-xl bg-[#F4F4F5] px-2.5 py-2">
                          <p className="text-[10.5px] text-[#6B6B74]">{cell.label}</p>
                          <p className="mt-0.5 text-[13px] font-extrabold text-[#131316]">{cell.value}</p>
                        </div>
                      ))}
                    </div>
                    {data.last_check_in.notes && (
                      <p className="mt-3 text-[12.5px] leading-[1.8] text-[#131316]">
                        {data.last_check_in.notes}
                      </p>
                    )}
                  </>
                ) : (
                  <p className="apx-sub mt-1.5">مفيش تقرير أسبوعي لسه.</p>
                )}
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
