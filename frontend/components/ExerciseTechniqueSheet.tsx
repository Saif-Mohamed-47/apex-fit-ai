'use client';

import { exerciseAr, muscleAr } from '@/lib/ar';
import media from '@/lib/exercise-technique.json';
import copy from '@/lib/exercise-technique.ar.json';

type Media = Record<string, { db_id: string; name: string; images: string[] }>;
type Copy = Record<string, { steps: string[]; mistake: string }>;

export default function ExerciseTechniqueSheet({
  exerciseName,
  muscle,
  onClose,
}: {
  exerciseName: string;
  muscle?: string | null;
  onClose: () => void;
}) {
  const m = (media as Media)[exerciseName];
  const c = (copy as Copy)[exerciseName];
  const image = m?.images?.[0];
  const steps = c?.steps ?? [];

  return (
    <div
      className="fixed inset-0 z-[60] flex items-end sm:items-center justify-center bg-black/45 p-0 sm:p-6"
      onClick={onClose}
      dir="rtl"
      lang="ar"
    >
      <div
        className="w-full sm:max-w-3xl max-h-[90vh] overflow-y-auto bg-white rounded-t-3xl sm:rounded-3xl"
        style={{ fontFamily: 'var(--font-tajawal), system-ui, sans-serif' }}
        onClick={(e) => e.stopPropagation()}
      >
        <div className="relative px-5 pt-5 pb-4">
          <button
            type="button"
            onClick={onClose}
            aria-label="اقفل"
            className="absolute top-4 left-4 w-9 h-9 rounded-full bg-[#F4F4F5] text-[#7B7B84] flex items-center justify-center"
          >
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" className="w-4 h-4">
              <path d="M6 6l12 12M18 6L6 18" />
            </svg>
          </button>

          <div className="pe-12 sm:pe-0 sm:w-1/2">
            <h2 className="text-[19px] font-extrabold text-[#131316] leading-snug">
              {exerciseAr(exerciseName)}
            </h2>
            {muscle ? <p className="text-[12px] text-[#7B7B84] mt-0.5">{muscleAr(muscle)}</p> : null}
          </div>
        </div>

        <div className="px-5 pb-6 grid grid-cols-1 sm:grid-cols-2 gap-5 sm:items-start">
          <div className="space-y-4 sm:order-1">
            <div>
              <p className="text-[12.5px] font-bold text-[#7B7B84] mb-2">الخطوات</p>
              <ol className="space-y-2.5">
                {steps.map((step, i) => (
                  <li key={i} className="flex items-start gap-2.5">
                    <span className="w-6 h-6 shrink-0 rounded-full bg-[#FFF0E9] text-[#F0531B] text-[12px] font-extrabold flex items-center justify-center">
                      {i + 1}
                    </span>
                    <span className="text-[13.5px] text-[#131316] leading-relaxed">{step}</span>
                  </li>
                ))}
              </ol>
            </div>

            {c?.mistake ? (
              <div className="rounded-2xl bg-[#FFF0E9] p-3.5">
                <p className="text-[12px] font-extrabold text-[#B23A0C] mb-1">أشهر غلطة</p>
                <p className="text-[13px] text-[#131316] leading-relaxed">{c.mistake}</p>
              </div>
            ) : null}
          </div>

          <div className="sm:order-2">
            {image ? (
              <img
                src={image}
                alt={exerciseAr(exerciseName)}
                className="w-full h-64 sm:h-80 object-cover rounded-2xl bg-[#F4F4F5]"
              />
            ) : (
              <div className="w-full h-40 sm:h-80 rounded-2xl bg-[#F4F4F5] flex flex-col items-center justify-center gap-2 px-6 text-center">
                <svg viewBox="0 0 24 24" fill="none" stroke="#9A9AA2" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" className="w-7 h-7">
                  <rect x="3" y="4.5" width="18" height="15" rx="3" />
                  <path d="m6 16 4-4 3 3 2-2 3 3" />
                  <circle cx="15.5" cy="9" r="1.3" />
                </svg>
                <p className="text-[12.5px] text-[#7B7B84] leading-relaxed">
                  الرسمة مش متوفرة للتمرين ده. الخطوات تحت كفاية تمشي بيها.
                </p>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
