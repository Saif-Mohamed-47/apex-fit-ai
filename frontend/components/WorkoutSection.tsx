'use client';
import { useState } from 'react';
import WorkoutLogger from './WorkoutLogger';
import CardioBlock from './CardioBlock';
import ProgressChart from './ProgressChart';
import ExerciseFormGuideModal from './ExerciseFormGuideModal';

import ExerciseTechniqueSheet from '@/components/ExerciseTechniqueSheet';
import { hasExerciseGuide } from '@/lib/exerciseGuides';
import type { ExerciseEntry, ScheduleDay } from '@/lib/types';
import { arabicOnly, dayAr, exerciseAr, muscleAr, setsRepsAr, splitAr } from '@/lib/ar';
import { forGender } from '@/lib/gender';

export default function WorkoutSection({
  schedule,
  split,
  initialDayIndex = 0,
  gender = 'male',
}: {
  schedule: ScheduleDay[];
  split: string;
  initialDayIndex?: number;
  /** The account's gender, so the coaching copy addresses the right person. */
  gender?: string | null;
}) {
  const [activeDayIndex, setActiveDayIndex] = useState(initialDayIndex);
  const [expandedExercise, setExpandedExercise] = useState<string | null>(null);
  const [expandedProgress, setExpandedProgress] = useState<string | null>(null);
  const [selectedGuideExercise, setSelectedGuideExercise] = useState<string | null>(null);
  const [techniqueExercise, setTechniqueExercise] = useState<{
    name: string;
    titleAr?: string;
    muscle?: string | null;
    tip?: string;
    note?: string;
  } | null>(null);

  if (!schedule || schedule.length === 0) {
    return <p className="text-gray-500">مش قادرين نحمل جدول التمرين دلوقتي.</p>;
  }

  return (
    <div className="bg-white border border-[#E9E9EB] rounded-3xl p-5 sm:p-6 space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
        <div>
          <h2 className="text-xl sm:text-2xl font-bold text-[#131316]">أيام التمرين</h2>
          <p className="text-[11.5px] text-[#6B6B74] mt-0.5">{splitAr(split)}</p>
        </div>
        <span className="self-start px-3 py-1 bg-[#FFF0E9] text-[#F0531B] border border-[#F0531B]/20 rounded-full text-xs font-bold">
          تكنيك آمن ومتأكد منه
        </span>
      </div>

      {/* Safety & injury prevention guidance */}
      <div className="p-3.5 rounded-2xl bg-[#F4F4F5] border border-[#E9E9EB] text-xs text-[#4B4B54] flex items-start gap-2.5">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" className="w-4 h-4 shrink-0 mt-0.5 text-[#F0531B]"><path d="M9 18h6M10 21h4"/><path d="M12 3a6 6 0 0 0-3.6 10.8c.5.4.8 1 .8 1.6V16h5.6v-.6c0-.6.3-1.2.8-1.6A6 6 0 0 0 12 3Z"/></svg>
        <div className="leading-relaxed">
          <strong className="text-[#131316]">قبل ما تبدأ: </strong>
          {forGender(
            'اعمل مجموعتين تسخين بأوزان خفيفة قبل أول تمرين، وحافظ على استقامة ضهرك وشد الكور في كل تكرار.',
            gender
          )}
        </div>
      </div>

      {/* Day tabs */}
      {schedule.length > 1 ? (
        <div className="flex gap-1 overflow-x-auto p-1 rounded-2xl bg-[#F4F4F5] w-fit max-w-full">
          {schedule.map((day: ScheduleDay, i: number) => (
            <button
              key={i}
              onClick={() => setActiveDayIndex(i)}
              className={`px-4 py-2 rounded-xl text-sm font-bold transition-all whitespace-nowrap ${
                activeDayIndex === i ? 'bg-[#F0531B] text-white' : 'text-[#6B6B74] hover:text-[#131316]'
              }`}
            >
              {dayAr(day.day).title}
            </button>
          ))}
        </div>
      ) : (
        <div className="inline-flex items-center gap-2 rounded-xl bg-[#F4F4F5] px-3 py-1.5">
          <span className="w-1.5 h-1.5 rounded-full bg-[#F0531B]" />
          <span className="text-[12.5px] font-bold text-[#131316]">{dayAr(schedule[0].day).title}</span>
        </div>
      )}

      {/* Exercises */}
      <div className="space-y-3">
        {schedule[activeDayIndex].exercises.map((ex: ExerciseEntry, j: number) => {
          return (
            <div
              key={j}
              className="bg-[#F4F4F5] p-4 sm:p-5 rounded-2xl hover:bg-[#EFEFF1] transition-all space-y-3"
            >
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() =>
                    setTechniqueExercise({
                      name: ex.exercise_name,
                      titleAr: ex.name_ar,
                      muscle: ex.target_muscle,
                      tip: ex.tip,
                      note: ex.starting_weight_note,
                    })
                  }
                  className="flex min-w-0 flex-1 items-center gap-3 text-right"
                >
                  <div className="min-w-0 flex-1">
                    <p className="font-bold text-[#131316] text-[15px] leading-snug">
                      {ex.name_ar || exerciseAr(ex.exercise_name)}
                    </p>
                    <p className="text-[11.5px] text-[#6B6B74] mt-0.5">{muscleAr(ex.target_muscle)}</p>
                    {ex.substituted_for_ar && (
                      <p className="text-[10.5px] text-[#F0531B] font-bold mt-1">
                        بدل {arabicOnly(ex.substituted_for_ar) || ex.substituted_for_ar} — الجهاز مش متاح
                      </p>
                    )}
                    {ex.equipment_missing && (
                      <p className="text-[10.5px] text-[#B23A0C] font-bold mt-1">
                        التمرين ده محتاج جهاز مش موجود عندك.
                      </p>
                    )}
                  </div>
                  <svg
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="2"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    className="w-4 h-4 shrink-0 text-[#9A9AA2]"
                  >
                    <path d="m14 6-6 6 6 6" />
                  </svg>
                </button>

                {hasExerciseGuide(ex.exercise_name) && (
                <button
                  type="button"
                  onClick={() => setSelectedGuideExercise(ex.exercise_name)}
                  className="w-9 h-9 shrink-0 rounded-xl bg-white border border-[#E4E4E7] text-[#6B6B74] hover:text-[#F0531B] hover:border-[#F0531B]/40 flex items-center justify-center transition-colors"
                  aria-label="دليل التكنيك"
                  title="دليل التكنيك"
                >
                  <svg
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="1.7"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    className="w-[18px] h-[18px]"
                  >
                    <path d="M4 5.5h6.2a1.8 1.8 0 011.8 1.8V19a2.5 2.5 0 00-2.5-2H4z" />
                    <path d="M20 5.5h-6.2a1.8 1.8 0 00-1.8 1.8V19a2.5 2.5 0 012.5-2H20z" />
                  </svg>
                </button>
                )}
              </div>

              <div className="flex items-center gap-2 flex-wrap">
                <span className="font-bold text-[12.5px] text-[#131316] bg-white px-2.5 py-1.5 rounded-lg whitespace-nowrap">
                  {setsRepsAr(ex.sets_reps)}
                </span>
                <button
                  type="button"
                  onClick={(e) => {
                    e.stopPropagation();
                    setExpandedProgress(expandedProgress === ex.exercise_name ? null : ex.exercise_name);
                  }}
                  className="px-2.5 py-1.5 max-sm:min-h-[34px] rounded-lg bg-white text-[#6B6B74] border border-[#E4E4E7] text-[11.5px] font-bold"
                >
                  {expandedProgress === ex.exercise_name ? 'اقفل التقدم' : 'شوف تقدمك'}
                </button>
                <button
                  type="button"
                  onClick={(e) => {
                    e.stopPropagation();
                    setExpandedExercise(expandedExercise === ex.exercise_name ? null : ex.exercise_name);
                  }}
                  className="px-2.5 py-1.5 max-sm:min-h-[34px] rounded-lg bg-white text-[#6B6B74] border border-[#E4E4E7] text-[11.5px] font-bold"
                >
                  {expandedExercise === ex.exercise_name ? 'اقفل التسجيل' : 'سجّل مجموعاتك'}
                </button>
              </div>

              {(ex.tip || ex.starting_weight_note || ex.alternative) && (
                <div className="pt-2.5 border-t border-[#E4E4E7] grid grid-cols-1 md:grid-cols-2 gap-2 text-[11.5px]">
                  {ex.tip && (
                    <div className="flex items-start gap-2 text-[#4B4B54] bg-white px-2.5 py-1.5 rounded-lg">
                      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" className="w-4 h-4 shrink-0 mt-0.5"><path d="M12 3.5 19 6v6c0 4-3 6.9-7 8.5-4-1.6-7-4.5-7-8.5V6l7-2.5Z"/><path d="m9.2 12.2 2 2 3.6-3.6"/></svg>
                      <span>
                        <strong>تكنيك: </strong>
                        {forGender(arabicOnly(ex.tip) || ex.tip, gender)}
                      </span>
                    </div>
                  )}
                  {ex.starting_weight_note && (
                    <div className="flex items-start gap-2 text-[#4B4B54] bg-white px-2.5 py-1.5 rounded-lg">
                      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" className="w-4 h-4 shrink-0 mt-0.5"><path d="M12 4.5v15M7.5 19.5h9"/><path d="M12 7 5 9l2.6 4.4L12 7Zm0 0 7 2-2.6 4.4L12 7Z"/></svg>
                      <span>
                        <strong>الوزن المناسب: </strong>
                        {forGender(arabicOnly(ex.starting_weight_note) || ex.starting_weight_note, gender)}
                      </span>
                    </div>
                  )}
                  {ex.alternative && (
                    <div className="md:col-span-2 flex items-center justify-between gap-2 text-[#4B4B54] bg-white px-3 py-2 rounded-lg">
                      <div className="flex items-start gap-2">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" className="w-4 h-4 shrink-0 mt-0.5"><path d="M4 8h13l-3-3M20 16H7l3 3"/></svg>
                        <span>
                          <strong>بدائل: </strong>
                          {forGender(arabicOnly(ex.alternative) || ex.alternative, gender)}
                        </span>
                      </div>
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          setTechniqueExercise({
                            name: ex.exercise_name,
                            titleAr: ex.name_ar,
                            muscle: ex.target_muscle,
                            tip: ex.tip,
                            note: ex.starting_weight_note,
                          });
                        }}
                        className="inline-flex items-center gap-1 whitespace-nowrap max-sm:min-h-[34px] text-[11px] font-bold text-[#F0531B] shrink-0"
                      >
                        شوف البدائل <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="w-3.5 h-3.5"><path d="M8 16 16 8M9 8h7v7"/></svg>
                      </button>
                    </div>
                  )}
                </div>
              )}

              {expandedExercise === ex.exercise_name && (
                <WorkoutLogger exercise_name={ex.exercise_name} />
              )}
              {expandedProgress === ex.exercise_name && (
                <ProgressChart exercise_name={ex.exercise_name} />
              )}
            </div>
          );
        })}
      </div>

      {/* The session ends with conditioning, so it is the last card on the day. */}
      <CardioBlock cardio={schedule[activeDayIndex].cardio} gender={gender} />

      {techniqueExercise && (
        <ExerciseTechniqueSheet
          exerciseName={techniqueExercise.name}
          titleAr={techniqueExercise.titleAr}
          muscle={techniqueExercise.muscle}
          tip={forGender(techniqueExercise.tip, gender)}
          note={forGender(techniqueExercise.note, gender)}
          onClose={() => setTechniqueExercise(null)}
        />
      )}

      {selectedGuideExercise && (
        <ExerciseFormGuideModal
          exerciseName={selectedGuideExercise}
          isOpen={!!selectedGuideExercise}
          onClose={() => setSelectedGuideExercise(null)}
        />
      )}
    </div>
  );
}
