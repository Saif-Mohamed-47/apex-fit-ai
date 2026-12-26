'use client';

import { useState } from 'react';
import { exerciseAr, muscleAr } from '@/lib/ar';
import media from '@/lib/exercise-technique.json';
import copy from '@/lib/exercise-technique.ar.json';
import alternatives from '@/lib/exercise-alternatives.json';
import altCopy from '@/lib/exercise-alternatives.ar.json';
import implement from '@/lib/exercise-implement.json';

type Media = Record<string, { db_id: string; name: string; images: string[] }>;
type Copy = Record<string, { steps: string[]; mistake: string }>;
type Slot = { db_id: string; name: string; images: string[]; kind?: 'same' | 'sub' } | null;
type AltRow = { dumbbell: Slot; machine: Slot };
type AltCopy = Record<string, { name: string; steps: string[] }>;

export default function ExerciseTechniqueSheet({
  exerciseName,
  titleAr,
  muscle,
  tip,
  note,
  onClose,
  initialVariant = null,
}: {
  exerciseName: string;
  /** The library's Arabic name, for movements with no hand-written guide yet. */
  titleAr?: string;
  muscle?: string | null;
  tip?: string;
  note?: string;
  onClose: () => void;
  initialVariant?: 'dumbbell' | 'machine' | null;
}) {
  const [variant, setVariant] = useState<{ slot: 'dumbbell' | 'machine' } | null>(
    initialVariant ? { slot: initialVariant } : null
  );

  const m = (media as Media)[exerciseName];
  const c = (copy as Copy)[exerciseName];
  const alts = (alternatives as Record<string, AltRow>)[exerciseName];
  const impl = (implement as Record<string, string>)[exerciseName];

  const chosen = variant ? alts?.[variant.slot] : null;
  const chosenCopy = chosen ? (altCopy as AltCopy)[chosen.db_id] : null;

  const title = variant ? chosenCopy?.name ?? '' : titleAr || exerciseAr(exerciseName);
  const subtitle = variant ? exerciseAr(exerciseName) : muscle ? muscleAr(muscle) : null;
  const image = variant ? chosen?.images?.[0] : m?.images?.[0];
  // A movement added to the library may not have a hand-written guide yet. The
  // plan's own tip and starting-weight note are real coaching, so they stand in
  // rather than an empty sheet.
  const steps = variant ? chosenCopy?.steps ?? [] : c?.steps ?? (tip || note ? [tip, note].filter(Boolean) as string[] : []);
  const mistake = variant ? null : c?.mistake;

  const slotNote = (slot: 'dumbbell' | 'machine') => {
    if (slot === 'dumbbell' && impl === 'dumbbell') return 'ده أصلاً بالدمبل';
    if (slot === 'machine' && impl === 'machine') return 'ده أصلاً على ماشين';
    if (slot === 'machine' && impl === 'cable') return 'ده أصلاً على كابل';
    return 'مفيش بديل حقيقي في المكتبة للحركة دي';
  };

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
            className="absolute top-4 left-4 w-9 h-9 rounded-full bg-[#F4F4F5] text-[#6B6B74] flex items-center justify-center"
          >
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" className="w-4 h-4">
              <path d="M6 6l12 12M18 6L6 18" />
            </svg>
          </button>

          <div className="pe-12 sm:pe-0 sm:w-1/2">
            <div className="flex items-center gap-2">
              {variant ? (
                <button
                  type="button"
                  onClick={() => setVariant(null)}
                  className="text-[12px] font-bold text-[#F0531B] shrink-0"
                >
                  رجوع
                </button>
              ) : null}
              <h2 className="text-[19px] font-extrabold text-[#131316] leading-snug">{title}</h2>
            </div>
            {subtitle ? <p className="text-[12px] text-[#6B6B74] mt-0.5">{subtitle}</p> : null}
            {variant && chosen?.kind === 'sub' ? (
              <p className="text-[11.5px] text-[#F0531B] mt-1">بديل بيشتغل نفس العضلة، مش نفس الحركة بالظبط.</p>
            ) : null}
          </div>
        </div>

        <div className="px-5 pb-6 grid grid-cols-1 sm:grid-cols-2 gap-5 sm:items-start">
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
                <p className="text-[12.5px] text-[#6B6B74] leading-relaxed">
                  الرسمة مش متوفرة للتمرين ده. الخطوات تحت كفاية تمشي بيها.
                </p>
              </div>
            )}
          </div>
          <div className="space-y-4 sm:order-1">
            <div>
              <p className="text-[12.5px] font-bold text-[#6B6B74] mb-2">الخطوات</p>
              <ol className="space-y-2.5">
                {steps.length === 0 && (
                  <li className="text-[13px] text-[#6B6B74] leading-relaxed">
                    الخطوات المكتوبة للتمرين ده لسه مش متوفرة. التمرين في خطتك وجرب الحركة بوزن خفيف الأول.
                  </li>
                )}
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

            {mistake ? (
              <div className="rounded-2xl bg-[#FFF0E9] p-3.5">
                <p className="text-[12px] font-extrabold text-[#B23A0C] mb-1">أشهر غلطة</p>
                <p className="text-[13px] text-[#131316] leading-relaxed">{mistake}</p>
              </div>
            ) : null}

            {!variant && alts ? (
              <div>
                <p className="text-[12.5px] font-bold text-[#6B6B74] mb-2">البدائل</p>
                <div className="space-y-2">
                  {(['dumbbell', 'machine'] as const).map((slot) => {
                    const alt = alts[slot];
                    const label = slot === 'dumbbell' ? 'بديل بالدمبل' : 'بديل بالماشين';
                    if (!alt) {
                      return (
                        <div key={slot} className="rounded-2xl bg-[#F4F4F5] px-3.5 py-2.5">
                          <p className="text-[11.5px] font-bold text-[#9A9AA2]">{label}</p>
                          <p className="text-[12.5px] text-[#6B6B74] mt-0.5">{slotNote(slot)}</p>
                        </div>
                      );
                    }
                    const altName = (altCopy as AltCopy)[alt.db_id]?.name ?? '';
                    return (
                      <button
                        key={slot}
                        type="button"
                        onClick={() => setVariant({ slot })}
                        className="w-full rounded-2xl bg-white border border-[#E9E9EB] px-3.5 py-2.5 flex items-center justify-between gap-3 text-right"
                      >
                        <span className="min-w-0">
                          <span className="block text-[11.5px] font-bold text-[#9A9AA2]">{label}</span>
                          <span className="flex items-center gap-1.5 mt-0.5">
                            <span className="text-[13.5px] font-bold text-[#131316]">{altName}</span>
                            <span
                              className={`shrink-0 rounded-full px-1.5 py-0.5 text-[10px] font-extrabold ${
                                alt.kind === 'sub' ? 'bg-[#FFF0E9] text-[#F0531B]' : 'bg-[#F4F4F5] text-[#6B6B74]'
                              }`}
                            >
                              {alt.kind === 'sub' ? 'بديل بنفس العضلة' : 'نفس الحركة'}
                            </span>
                          </span>
                        </span>
                        <svg viewBox="0 0 24 24" fill="none" stroke="#9A9AA2" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="w-4 h-4 shrink-0">
                          <path d="m14 6-6 6 6 6" />
                        </svg>
                      </button>
                    );
                  })}
                </div>
              </div>
            ) : null}
          </div>

        </div>
      </div>
    </div>
  );
}
