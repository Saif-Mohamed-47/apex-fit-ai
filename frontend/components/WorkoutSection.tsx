'use client';
import { useState } from 'react';
import WorkoutLogger from './WorkoutLogger';
import ProgressChart from './ProgressChart';
import ExerciseFormGuideModal from './ExerciseFormGuideModal';
import { getIcon } from '@/lib/exerciseIcons';
import type { ExerciseEntry, ScheduleDay } from '@/lib/types';
import { arabicOnly, dayAr, exerciseAr, muscleAr, setsRepsAr, splitAr } from '@/lib/ar';

export default function WorkoutSection({
  schedule,
  split,
  initialDayIndex = 0,
}: {
  schedule: ScheduleDay[];
  split: string;
  initialDayIndex?: number;
}) {
  const [activeDayIndex, setActiveDayIndex] = useState(initialDayIndex);
  const [expandedExercise, setExpandedExercise] = useState<string | null>(null);
  const [expandedProgress, setExpandedProgress] = useState<string | null>(null);
  const [selectedGuideExercise, setSelectedGuideExercise] = useState<string | null>(null);

  if (!schedule || schedule.length === 0) {
    return <p className="text-gray-500">مش قادرين نحمل جدول التمرين دلوقتي.</p>;
  }

  return (
    <div className="bg-white border border-[#E9E9EB] rounded-3xl p-5 sm:p-6 space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
        <div>
          <h2 className="text-xl sm:text-2xl font-bold text-[#131316]">أيام التمرين</h2>
          <p className="text-[11.5px] text-[#7B7B84] mt-0.5">{splitAr(split)}</p>
        </div>
        <span className="self-start px-3 py-1 bg-[#FFF0E9] text-[#F0531B] border border-[#F0531B]/20 rounded-full text-xs font-bold">
          تكنيك آمن ومتأكد منه
        </span>
      </div>

      {/* Safety & injury prevention guidance */}
      <div className="p-3.5 rounded-2xl bg-[#F4F4F5] border border-[#E9E9EB] text-xs text-[#4B4B54] flex items-start gap-2.5">
        <span className="text-base shrink-0">💡</span>
        <div className="leading-relaxed">
          <strong className="text-[#131316]">قبل ما تبدأ: </strong>
          اعمل مجموعتين تسخين بأوزان خفيفة قبل أول تمرين، وحافظ على استقامة ضهرك وشد الكور في كل تكرار.
        </div>
      </div>

      {/* Day tabs */}
      <div className="flex gap-2 overflow-x-auto pb-2">
        {schedule.map((day, i) => (
          <button
            key={i}
            onClick={() => setActiveDayIndex(i)}
            className={`px-4 py-2 rounded-xl text-sm font-bold transition-all whitespace-nowrap ${
              activeDayIndex === i
                ? 'bg-[#F0531B] text-white'
                : 'bg-[#F4F4F5] text-[#7B7B84] hover:text-[#131316]'
            }`}
          >
            {dayAr(day.day).title}
          </button>
        ))}
      </div>

      {/* Exercises */}
      <div className="space-y-3">
        {schedule[activeDayIndex].exercises.map((ex: ExerciseEntry, j: number) => {
          const IconComponent = getIcon(ex.exercise_name);
          return (
            <div
              key={j}
              className="bg-[#F4F4F5] p-4 sm:p-5 rounded-2xl hover:bg-[#EFEFF1] transition-all space-y-3"
            >
              <div
                className="flex items-center gap-3 cursor-pointer"
                onClick={() =>
                  setExpandedExercise(expandedExercise === ex.exercise_name ? null : ex.exercise_name)
                }
              >
                <div className="text-[#F0531B] w-10 h-10 shrink-0 flex items-center justify-center bg-white rounded-xl">
                  <IconComponent />
                </div>
                <div className="min-w-0 flex-1">
                  <p className="font-bold text-[#131316] text-[15px] leading-snug">
                    {exerciseAr(ex.exercise_name)}
                  </p>
                  <p className="text-[11.5px] text-[#7B7B84] mt-0.5">{muscleAr(ex.target_muscle)}</p>
                </div>
              </div>

              <div className="flex items-center gap-2 flex-wrap">
                <span className="font-bold text-[12.5px] text-[#131316] bg-white px-2.5 py-1.5 rounded-lg whitespace-nowrap">
                  {setsRepsAr(ex.sets_reps)}
                </span>
                <button
                  type="button"
                  onClick={(e) => {
                    e.stopPropagation();
                    setSelectedGuideExercise(ex.exercise_name);
                  }}
                  className="px-2.5 py-1.5 rounded-lg bg-white text-[#F0531B] border border-[#F0531B]/25 text-[11.5px] font-bold"
                >
                  التكنيك
                </button>
                <button
                  type="button"
                  onClick={(e) => {
                    e.stopPropagation();
                    setExpandedProgress(expandedProgress === ex.exercise_name ? null : ex.exercise_name);
                  }}
                  className="px-2.5 py-1.5 rounded-lg bg-white text-[#7B7B84] border border-[#E4E4E7] text-[11.5px] font-bold"
                >
                  {expandedProgress === ex.exercise_name ? 'اقفل التقدم' : 'شوف تقدمك'}
                </button>
                <span className="hidden sm:inline text-[11px] text-[#9A9AA2] ms-auto">
                  {expandedExercise === ex.exercise_name ? 'اضغط لتقفل التسجيل' : 'اضغط لتسجيل المجموعات'}
                </span>
              </div>

              {(ex.tip || ex.starting_weight_note || ex.alternative) && (
                <div className="pt-2.5 border-t border-[#E4E4E7] grid grid-cols-1 md:grid-cols-2 gap-2 text-[11.5px]">
                  {ex.tip && (
                    <div className="flex items-start gap-2 text-[#3F5F45] bg-white px-2.5 py-1.5 rounded-lg">
                      <span>🛡️</span>
                      <span>
                        <strong>تكنيك: </strong>
                        {arabicOnly(ex.tip)}
                      </span>
                    </div>
                  )}
                  {ex.starting_weight_note && (
                    <div className="flex items-start gap-2 text-[#7A5A24] bg-white px-2.5 py-1.5 rounded-lg">
                      <span>⚖️</span>
                      <span>
                        <strong>الوزن المناسب: </strong>
                        {arabicOnly(ex.starting_weight_note)}
                      </span>
                    </div>
                  )}
                  {ex.alternative && (
                    <div className="md:col-span-2 flex items-center justify-between gap-2 text-[#5B4B7A] bg-white px-3 py-2 rounded-lg">
                      <div className="flex items-start gap-2">
                        <span>🔄</span>
                        <span>
                          <strong>بدائل: </strong>
                          {arabicOnly(ex.alternative)}
                        </span>
                      </div>
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          setSelectedGuideExercise(ex.exercise_name);
                        }}
                        className="text-[11px] font-bold text-[#F0531B] shrink-0"
                      >
                        شوف البدائل ↗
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
