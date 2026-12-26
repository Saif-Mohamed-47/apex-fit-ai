'use client';

import { useEffect, useMemo, useRef, useState } from 'react';
import { CartesianGrid, Line, LineChart, Tooltip, XAxis, YAxis } from 'recharts';
import { exerciseAr } from '@/lib/ar';
import SubscriptionLock from '@/components/SubscriptionLock';

type ProgressPoint = { date: string; max_weight_kg: number };

const shortDate = (value: string) => {
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) return value;
  return new Intl.DateTimeFormat('ar-EG-u-nu-latn', { day: 'numeric', month: 'short' }).format(parsed);
};

export default function ProgressChart({ exercise_name }: { exercise_name: string }) {
  const [data, setData] = useState<ProgressPoint[]>([]);
  const [loading, setLoading] = useState(true);
  // The server refuses this series on a free account; the refusal says which
  // plan opens it, and the chart becomes that answer instead of an empty box.
  const [lock, setLock] = useState<{ message: string; planId?: string; price?: number; required?: string } | null>(null);
  const boxRef = useRef<HTMLDivElement | null>(null);
  const [chartWidth, setChartWidth] = useState(0);

  useEffect(() => {
    const el = boxRef.current;
    if (!el) return;
    const observer = new ResizeObserver((entries) => {
      const width = Math.floor(entries[0].contentRect.width);
      if (width > 0) setChartWidth(width);
    });
    observer.observe(el);
    return () => observer.disconnect();
  }, [loading]);

  useEffect(() => {
    let cancelled = false;
    async function fetchData() {
      try {
        const res = await fetch(`/api/workout-logs/progress/${encodeURIComponent(exercise_name)}`);
        if (res.status === 403) {
          const body = await res.json().catch(() => null);
          const detail = body && typeof body === 'object' ? (body as { detail?: unknown }).detail : null;
          if (detail && typeof detail === 'object' && (detail as { code?: string }).code === 'subscription_required') {
            const refusal = detail as { message?: string; plan_id?: string; price_egp?: number; required_label?: string };
            if (!cancelled) {
              setLock({
                message: refusal.message || '',
                planId: refusal.plan_id,
                price: refusal.price_egp,
                required: refusal.required_label,
              });
            }
          }
        }
        if (res.ok) {
          const json = await res.json();
          if (!cancelled && Array.isArray(json)) {
            setData(
              json
                .filter((row: ProgressPoint) => row && row.date && typeof row.max_weight_kg === 'number')
                .slice()
                .sort((a: ProgressPoint, b: ProgressPoint) => a.date.localeCompare(b.date))
            );
          }
        }
      } catch {
        // A missing chart is not worth an error banner here; the empty state covers it.
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    fetchData();
    return () => {
      cancelled = true;
    };
  }, [exercise_name]);

  const best = useMemo(
    () => (data.length ? Math.max(...data.map((point) => point.max_weight_kg)) : 0),
    [data]
  );
  const domain = useMemo<[number, number]>(() => {
    if (!data.length) return [0, 10];
    const weights = data.map((point) => point.max_weight_kg);
    return [Math.floor(Math.min(...weights)) - 2, Math.ceil(Math.max(...weights)) + 2];
  }, [data]);

  const title = `تقدمك في ${exerciseAr(exercise_name)}`;

  if (loading) {
    return (
      <div className="bg-white border border-[#E9E9EB] rounded-2xl p-4 text-[11.5px] text-[#6B6B74]">
        بنجيب بيانات تقدمك...
      </div>
    );
  }

  if (lock) {
    return (
      <SubscriptionLock
        title={title}
        message={lock.message}
        planId={lock.planId}
        priceEgp={lock.price}
        requiredLabel={lock.required}
      />
    );
  }

  if (data.length === 0) {
    return (
      <div className="bg-white border border-[#E9E9EB] rounded-2xl p-4">
        <p className="text-[12.5px] font-black text-[#131316]">{title}</p>
        <p className="text-[11.5px] text-[#6B6B74] mt-1 leading-relaxed">
          لسه مفيش أوزان مسجلة للتمرين ده. سجّل مجموعتين تلاتة وهتشوف تقدمك هنا.
        </p>
      </div>
    );
  }

  return (
    <div className="bg-white border border-[#E9E9EB] rounded-2xl p-4 overflow-hidden">
      <div className="flex items-start justify-between gap-2 mb-1">
        <div className="min-w-0">
          <p className="text-[12.5px] font-black text-[#131316]">{title}</p>
          <p className="text-[11px] text-[#6B6B74] mt-0.5">أعلى وزن في كل مجموعة مسجلة</p>
        </div>
        <span className="text-[11px] font-black text-[#131316] bg-[#F4F4F5] rounded-lg px-2 py-1 whitespace-nowrap shrink-0">
          أحسن وزن {best} كجم
        </span>
      </div>

      <div ref={boxRef} className="mt-2 w-full max-w-full overflow-hidden" dir="ltr" style={{ direction: 'ltr', height: 190 }}>
        {chartWidth > 0 && (
          <LineChart width={chartWidth} height={190} data={data} margin={{ top: 8, right: 4, left: 4, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#EFEFF1" vertical={false} />
            <XAxis
              dataKey="date"
              tickFormatter={shortDate}
              stroke="#6B6B74"
              tick={{ fontSize: 10.5, fill: '#6B6B74' }}
              tickLine={false}
              axisLine={{ stroke: '#E9E9EB' }}
              reversed
              minTickGap={12}
            />
            <YAxis
              orientation="right"
              stroke="#6B6B74"
              tick={{ fontSize: 10.5, fill: '#6B6B74' }}
              tickLine={false}
              axisLine={false}
              width={34}
              domain={domain}
              tickMargin={4}
            />
            <Tooltip
              contentStyle={{
                backgroundColor: '#ffffff',
                border: '1px solid #E9E9EB',
                borderRadius: 12,
                fontSize: 11.5,
                boxShadow: '0 6px 20px rgba(19,19,22,0.08)',
              }}
              labelStyle={{ color: '#6B6B74', fontWeight: 700 }}
              itemStyle={{ color: '#131316', fontWeight: 700 }}
              labelFormatter={(label) => shortDate(String(label))}
              formatter={(value) => [`${value} كجم`, 'أعلى وزن'] as [string, string]}
            />
            <Line
              type="monotone"
              dataKey="max_weight_kg"
              stroke="#F0531B"
              strokeWidth={2.5}
              isAnimationActive={false}
              dot={{ fill: '#F0531B', r: 3, strokeWidth: 0 }}
              activeDot={{ fill: '#F0531B', r: 5, stroke: '#ffffff', strokeWidth: 2 }}
            />
          </LineChart>
        )}
      </div>
    </div>
  );
}
