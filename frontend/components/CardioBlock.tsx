'use client';
import { forGender } from '@/lib/gender';

import { useState } from 'react';
import CardioLogger from './CardioLogger';
import type { CardioPlan } from '@/lib/types';

/**
 * The conditioning block that closes a session.
 *
 * The plan asks for it (kind, minutes, distance, intensity) and the trainee
 * logs what they actually did, so the calories on the dashboard are theirs and
 * not the plan's.
 */
export default function CardioBlock({
  cardio,
  gender = 'male',
}: {
  cardio?: CardioPlan | null;
  /** The account's gender, so the cardio line addresses the right person. */
  gender?: string | null;
}) {
  const [open, setOpen] = useState(false);
  const [logged, setLogged] = useState<{ minutes: number; kcal: number | null } | null>(null);

  if (!cardio) return null;

  return (
    <div className="bg-[#FFF7F2] border border-[#F0531B]/20 rounded-2xl p-4 sm:p-5 space-y-3">
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0">
          <p className="font-black text-[#131316] text-[15px]">كارديو آخر التمرينة</p>
          <p className="text-[11.5px] text-[#6B6B74] mt-0.5">آخر حاجة في التمرينة، بعد الأوزان</p>
        </div>
        <span className="shrink-0 px-2.5 py-1 bg-white text-[#F0531B] border border-[#F0531B]/20 rounded-full text-[11px] font-bold">
          {cardio.duration_min} دقيقة
        </span>
      </div>

      <div className="flex items-center gap-2 flex-wrap">
        <span className="font-bold text-[12.5px] text-[#131316] bg-white px-2.5 py-1.5 rounded-lg whitespace-nowrap">
          {cardio.kind_name_ar}
        </span>
        <span className="font-bold text-[12.5px] text-[#131316] bg-white px-2.5 py-1.5 rounded-lg whitespace-nowrap">
          شدة {cardio.intensity_ar}
        </span>
        {cardio.has_distance && cardio.distance_km ? (
          <span className="font-bold text-[12.5px] text-[#131316] bg-white px-2.5 py-1.5 rounded-lg whitespace-nowrap">
            حوالي {cardio.distance_km} كم
          </span>
        ) : null}
      </div>

      {cardio.detail && (
        <p className="text-[11.5px] text-[#4B4B54] leading-relaxed">{forGender(cardio.detail, gender)}</p>
      )}

      {logged ? (
        <div className="flex items-center gap-2 text-[11.5px] font-bold text-[#131316] bg-white rounded-xl px-3 py-2.5">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
            <path d="m5 13 4 4L19 7" />
          </svg>
          <span>
            سجلت {logged.minutes} دقيقة
            {logged.kcal !== null ? ` — حوالي ${logged.kcal} سعرة` : ''}
          </span>
        </div>
      ) : (
        <button
          type="button"
          onClick={() => setOpen((value) => !value)}
          className="w-full py-2.5 max-sm:min-h-[42px] rounded-xl bg-white text-[#131316] border border-[#E4E4E7] text-[12.5px] font-bold"
        >
          {open ? 'اقفل التسجيل' : 'سجّل الكارديو اللي عملته'}
        </button>
      )}

      {open && !logged && (
        <CardioLogger
          suggestedKind={cardio.kind}
          suggestedMinutes={cardio.duration_min}
          suggestedIntensity={cardio.intensity}
          onLogged={(result) => {
            setLogged(result);
            setOpen(false);
          }}
        />
      )}
    </div>
  );
}
