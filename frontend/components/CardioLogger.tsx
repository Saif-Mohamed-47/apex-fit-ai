'use client';

import { useEffect, useState } from 'react';
import {
  CARDIO_KIND_AR,
  CARDIO_KIND_GROUPS,
  CARDIO_KIND_HAS_DISTANCE,
  INTENSITY_AR,
} from '@/lib/ar';
import type { CardioKindGroup } from '@/lib/types';

const INTENSITIES = ['light', 'moderate', 'high'];

/**
 * The logging form for the closing cardio block.
 *
 * The catalogue comes from the API so a new activity (a stepper, a rower, a
 * jump rope) shows up without a frontend release. The grouped list is what a
 * trainee with a small gym needs: the machine they have is one tap away, and
 * the street and bodyweight options are in their own groups.
 */
export default function CardioLogger({
  suggestedKind,
  suggestedMinutes,
  suggestedIntensity,
  onLogged,
}: {
  suggestedKind?: string;
  suggestedMinutes?: number;
  suggestedIntensity?: string;
  onLogged?: (result: { minutes: number; kcal: number | null }) => void;
}) {
  const [groups, setGroups] = useState<CardioKindGroup[]>(CARDIO_KIND_GROUPS);
  const [kind, setKind] = useState(suggestedKind && CARDIO_KIND_AR[suggestedKind] ? suggestedKind : 'jog');
  const [minutes, setMinutes] = useState(String(suggestedMinutes ?? 15));
  const [distance, setDistance] = useState('');
  const [intensity, setIntensity] = useState(
    suggestedIntensity && INTENSITIES.includes(suggestedIntensity) ? suggestedIntensity : 'moderate'
  );
  const [status, setStatus] = useState<'idle' | 'saving' | 'success' | 'error'>('idle');

  useEffect(() => {
    let alive = true;
    fetch('/api/cardio-kinds')
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        if (alive && Array.isArray(data?.groups) && data.groups.length > 0) {
          setGroups(data.groups);
        }
      })
      .catch(() => {
        // The fallback catalogue is already on screen; a failed refresh is not
        // a reason to block logging.
      });
    return () => {
      alive = false;
    };
  }, []);

  const options = groups.flatMap((group) => group.items);
  const chosen = options.find((item) => item.kind === kind);
  const wantsDistance = chosen?.has_distance ?? CARDIO_KIND_HAS_DISTANCE[kind] === true;

  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    if (status === 'saving') return;
    const duration = parseInt(minutes, 10);
    if (!Number.isFinite(duration) || duration <= 0) return;

    setStatus('saving');
    try {
      const res = await fetch('/api/cardio-logs/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          kind,
          duration_min: duration,
          // Only the activities with a distance send one; an empty box is not zero.
          distance_km: wantsDistance && distance.trim() !== '' ? parseFloat(distance) : undefined,
          intensity,
        }),
      });
      if (!res.ok) {
        setStatus('error');
        return;
      }
      const saved = await res.json();
      setStatus('success');
      onLogged?.({ minutes: duration, kcal: saved?.calories_kcal ?? null });
    } catch {
      setStatus('error');
    }
  };

  return (
    <form onSubmit={submit} className="bg-white border border-[#E9E9EB] rounded-2xl p-4 space-y-3">
      <div className="grid grid-cols-2 gap-2.5">
        <label className="block min-w-0">
          <span className="block text-[11px] font-bold text-[#6B6B74] mb-1">نوع الكارديو</span>
          <select
            value={kind}
            onChange={(event) => setKind(event.target.value)}
            className="w-full min-w-0 bg-[#F4F4F5] border border-[#E9E9EB] rounded-xl px-3 py-2.5 text-[13px] font-bold text-[#131316] outline-none focus:border-[#F0531B]"
          >
            {groups.map((group) => (
              <optgroup key={group.key} label={group.name_ar}>
                {group.items.map((item) => (
                  <option key={item.kind} value={item.kind}>
                    {item.name_ar}
                  </option>
                ))}
              </optgroup>
            ))}
          </select>
        </label>
        <label className="block min-w-0">
          <span className="block text-[11px] font-bold text-[#6B6B74] mb-1">المدة (دقيقة)</span>
          <input
            type="number"
            inputMode="numeric"
            min="1"
            max="240"
            step="1"
            dir="ltr"
            value={minutes}
            onChange={(event) => setMinutes(event.target.value)}
            className="w-full min-w-0 bg-[#F4F4F5] border border-[#E9E9EB] rounded-xl px-3 py-2.5 text-[13px] font-bold text-[#131316] text-right outline-none focus:border-[#F0531B]"
            required
          />
        </label>
      </div>

      {wantsDistance && (
        <label className="block">
          <span className="block text-[11px] font-bold text-[#6B6B74] mb-1">المسافة (كم)</span>
          <input
            type="number"
            inputMode="decimal"
            min="0"
            step="0.1"
            dir="ltr"
            value={distance}
            onChange={(event) => setDistance(event.target.value)}
            className="w-full bg-[#F4F4F5] border border-[#E9E9EB] rounded-xl px-3 py-2.5 text-[13px] font-bold text-[#131316] text-right outline-none focus:border-[#F0531B]"
            placeholder="اختياري"
          />
        </label>
      )}

      <div>
        <span className="block text-[11px] font-bold text-[#6B6B74] mb-1">الشدة</span>
        <div className="grid grid-cols-3 gap-1.5">
          {INTENSITIES.map((value) => (
            <button
              key={value}
              type="button"
              onClick={() => setIntensity(value)}
              className={`py-2 rounded-xl text-[11.5px] font-bold border transition-colors ${
                intensity === value
                  ? 'bg-white text-[#131316] border-[#131316]'
                  : 'bg-[#F4F4F5] text-[#6B6B74] border-transparent'
              }`}
            >
              {INTENSITY_AR[value]}
            </button>
          ))}
        </div>
      </div>

      <button
        type="submit"
        disabled={status === 'saving'}
        className={`w-full py-3 rounded-xl font-black text-[12.5px] transition-colors disabled:opacity-60 ${
          status === 'success' ? 'bg-[#15161A] text-white' : 'bg-[#F0531B] text-white hover:bg-[#d94815]'
        }`}
      >
        {status === 'success' ? 'اتسجل الكارديو' : status === 'saving' ? 'بنسجل...' : 'سجّل الكارديو'}
      </button>

      {status === 'error' && (
        <p className="text-[11.5px] font-bold text-[#131316] bg-[#FFF0E9] rounded-xl px-3 py-2">
          مقدرناش نسجل الكارديو. اتأكد من الاتصال وجرب تاني.
        </p>
      )}
    </form>
  );
}
