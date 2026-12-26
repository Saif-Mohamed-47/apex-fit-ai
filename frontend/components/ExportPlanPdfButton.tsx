'use client';

import { useState } from 'react';
import type { ExerciseEntry, PdfNutrition, PdfUser, PdfWorkout, PdfWorkoutDay } from '@/lib/types';
import ApexMark from '@/components/ApexMark';
import { arabicOnly, dayAr, exerciseAr, firstName, muscleAr, setsRepsAr, splitAr } from '@/lib/ar';

interface ExportPlanPdfButtonProps {
  user: PdfUser | null;
  nutritionData: PdfNutrition | null;
  workoutData: PdfWorkout | null;
}

const GOAL_AR: Record<string, string> = {
  lose_fat: 'تنشيف وحرق الدهون',
  gain_muscle: 'تضخيم وبناء عضلات',
  maintain: 'ثبات الوزن وتحسين القوة',
};

export default function ExportPlanPdfButton({
  user,
  nutritionData,
  workoutData,
  defaultOpen = false,
}: ExportPlanPdfButtonProps & { defaultOpen?: boolean }) {
  const [isOpen, setIsOpen] = useState(defaultOpen);

  const targetCalories = nutritionData?.target_calories || 2200;
  const proteinG = nutritionData?.protein_g || 160;
  const carbsG = nutritionData?.carbs_g || 220;
  const fatG = nutritionData?.fat_g || 65;
  const isOverridden = nutritionData?.is_custom_coach_override;

  const handlePrint = () => {
    window.print();
  };

  const schedule = workoutData?.schedule || [];
  const splitName = workoutData?.workout_split || workoutData?.split || '';
  const daysPerWeek = schedule.length || user?.days_per_week || 4;
  const daysLabel =
    daysPerWeek === 1
      ? 'يوم واحد في الأسبوع'
      : daysPerWeek === 2
        ? 'يومان في الأسبوع'
        : `${daysPerWeek} أيام في الأسبوع`;

  const todayDateStr = new Intl.DateTimeFormat('ar-EG-u-nu-latn', {
    day: 'numeric',
    month: 'long',
    year: 'numeric',
  }).format(new Date());

  const athleteName = firstName(user?.full_name, user?.email);

  return (
    <>
      {/* Trigger Button on Dashboard */}
      <button
        type="button"
        onClick={() => setIsOpen(true)}
        className="px-3.5 py-2.5 bg-[#F4F4F5] hover:bg-[#EDEDEF] text-[#131316] font-bold rounded-xl text-xs flex items-center gap-2 border border-[#E9E9EB] transition-colors shrink-0"
        title="تصدير خطة التمرين والدايت كـ PDF"
      >
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
          <path d="M12 3v12" />
          <path d="m7 10 5 5 5-5" />
          <path d="M4 19h16" />
        </svg>
        <span className="hidden sm:inline">تصدير الخطة PDF</span>
        <span className="sm:hidden">PDF</span>
      </button>

      {/* Printable Plan Modal & Print Container */}
      {isOpen && (
        <div className="fixed inset-0 z-[100] flex items-start sm:items-center justify-center p-3 sm:p-6 bg-black/40 backdrop-blur-sm animate-in fade-in duration-200">
          <div className="relative w-full max-w-3xl max-h-[92vh] overflow-y-auto bg-white border border-[#E9E9EB] rounded-3xl shadow-2xl p-4 sm:p-7 space-y-5 text-[#131316] custom-scrollbar">

            {/* Top Toolbar (Hidden on print) */}
            <div className="no-print flex flex-col gap-3 pb-4 border-b border-[#E9E9EB] sm:flex-row sm:items-center sm:justify-between">
              <div className="min-w-0">
                <h3 className="font-black text-base sm:text-lg text-[#131316]">شوف الخطة</h3>
                <p className="text-[11.5px] text-[#6B6B74] mt-0.5">احفظ نسختك المطبوعة أو حمّلها على موبايلك بضغطة واحدة</p>
              </div>
              <div className="flex items-center gap-2 shrink-0">
                <button
                  type="button"
                  onClick={handlePrint}
                  className="px-3.5 py-2.5 bg-[#F0531B] hover:bg-[#d94815] text-white font-black rounded-xl text-xs transition-colors flex items-center gap-2 whitespace-nowrap"
                >
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                    <path d="M6 9V3h12v6" />
                    <path d="M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2" />
                    <path d="M6 14h12v7H6z" />
                  </svg>
                  <span>طباعة أو حفظ PDF</span>
                </button>
                <button
                  type="button"
                  onClick={() => setIsOpen(false)}
                  aria-label="إغلاق"
                  className="w-9 h-9 rounded-full bg-[#F4F4F5] hover:bg-[#E9E9EB] text-[#6B6B74] hover:text-[#131316] flex items-center justify-center transition-colors shrink-0"
                >
                  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" aria-hidden="true">
                    <path d="M18 6 6 18" />
                    <path d="m6 6 12 12" />
                  </svg>
                </button>
              </div>
            </div>

            {/* Printable Document Body */}
            <div
              id="apex-printable-plan"
              dir="rtl"
              className="space-y-5 p-4 sm:p-6 bg-[#FAFAFA] rounded-2xl border border-[#E9E9EB] text-[#131316]"
            >
              {/* Document Header */}
              <div className="pb-4 border-b border-[#E9E9EB]">
                <div className="flex items-center gap-2 flex-wrap">
                  <span className="text-[15px] font-black text-[#F0531B] tracking-tight">APEX FIT AI</span>
                  <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-[#FFF0E9] text-[#F0531B]">خطة معتمدة</span>
                </div>
                <h2 className="text-lg sm:text-2xl font-black text-[#131316] mt-1.5 leading-snug">
                  برنامجك التدريبي والغذائي
                </h2>
                <div className="flex flex-wrap gap-x-4 gap-y-1 text-[11px] text-[#6B6B74] mt-2">
                  <span>تاريخ الإصدار: {todayDateStr}</span>
                  <span>كود المتدرب: {user?.id || 101}</span>
                </div>
              </div>

              {/* Athlete card */}
              <div className="bg-white rounded-xl border border-[#E9E9EB] px-3.5 py-3 grid grid-cols-2 sm:grid-cols-4 gap-3">
                <div>
                  <p className="text-[10px] text-[#6B6B74] font-bold">المتدرب</p>
                  <p className="text-[12.5px] font-bold text-[#131316] mt-0.5 truncate">{athleteName}</p>
                </div>
                <div>
                  <p className="text-[10px] text-[#6B6B74] font-bold">الوزن</p>
                  <p className="text-[12.5px] font-bold text-[#131316] mt-0.5">{user?.weight_kg || 80} كجم</p>
                </div>
                <div>
                  <p className="text-[10px] text-[#6B6B74] font-bold">الطول</p>
                  <p className="text-[12.5px] font-bold text-[#131316] mt-0.5">{user?.height_cm || 178} سم</p>
                </div>
                <div>
                  <p className="text-[10px] text-[#6B6B74] font-bold">الهدف</p>
                  <p className="text-[12.5px] font-bold text-[#131316] mt-0.5">{GOAL_AR[user?.goal ?? ''] || 'تنشيف'}</p>
                </div>
              </div>

              {/* Section 1: Nutrition & Macros */}
              <div className="space-y-2.5">
                <div className="flex items-center justify-between gap-2">
                  <h4 className="font-black text-[13.5px] text-[#131316]">السعرات والماكروز اليومية</h4>
                  {isOverridden && (
                    <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-white text-[#6B6B74] border border-[#E9E9EB] whitespace-nowrap">
                      معدّلة من الكوتش
                    </span>
                  )}
                </div>

                <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
                  <div className="bg-white p-3 rounded-xl border border-[#F0531B]/30 text-center">
                    <p className="text-xl font-black text-[#F0531B]">{targetCalories}</p>
                    <p className="text-[10px] font-bold text-[#6B6B74] mt-0.5">سعرة حرارية</p>
                  </div>
                  <div className="bg-white p-3 rounded-xl border border-[#E9E9EB] text-center">
                    <p className="text-xl font-black text-[#131316]">{proteinG}<span className="text-xs"> جم</span></p>
                    <p className="text-[10px] font-bold text-[#6B6B74] mt-0.5">بروتين</p>
                  </div>
                  <div className="bg-white p-3 rounded-xl border border-[#E9E9EB] text-center">
                    <p className="text-xl font-black text-[#131316]">{carbsG}<span className="text-xs"> جم</span></p>
                    <p className="text-[10px] font-bold text-[#6B6B74] mt-0.5">كارب</p>
                  </div>
                  <div className="bg-white p-3 rounded-xl border border-[#E9E9EB] text-center">
                    <p className="text-xl font-black text-[#131316]">{fatG}<span className="text-xs"> جم</span></p>
                    <p className="text-[10px] font-bold text-[#6B6B74] mt-0.5">دهون</p>
                  </div>
                </div>

                <div className="bg-white rounded-xl border border-[#E9E9EB] px-3.5 py-3 space-y-2">
                  <div className="flex gap-2 items-start">
                    <span className="mt-[6px] h-1.5 w-1.5 rounded-full bg-[#F0531B] shrink-0" />
                    <p className="text-[11.5px] text-[#6B6B74] leading-relaxed">
                      <strong className="text-[#131316]">توزيع الوجبات:</strong> 3 وجبات أساسية وسناك بعد التمرين، ومع كل وجبة من 30 لـ40 جم بروتين.
                    </p>
                  </div>
                  <div className="flex gap-2 items-start">
                    <span className="mt-[6px] h-1.5 w-1.5 rounded-full bg-[#F0531B] shrink-0" />
                    <p className="text-[11.5px] text-[#6B6B74] leading-relaxed">
                      <strong className="text-[#131316]">شرب الماء:</strong> من 3.5 لـ4 لتر في اليوم عشان الحرق ونقل المغذيات.
                    </p>
                  </div>
                </div>
              </div>

              {/* Section 2: Workout Routine */}
              <div className="space-y-2.5">
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <h4 className="font-black text-[13.5px] text-[#131316]">جدول التمارين</h4>
                    {splitName && (
                      <p className="text-[10.5px] text-[#6B6B74] mt-0.5">{splitAr(splitName)}</p>
                    )}
                  </div>
                  <span className="text-[10.5px] text-[#6B6B74] font-bold whitespace-nowrap shrink-0 pt-1">{daysLabel}</span>
                </div>

                <div className="space-y-2.5">
                  {schedule.map((day: PdfWorkoutDay, dIdx: number) => {
                    const label = dayAr(day.day_name || '');
                    const focus = day.focus ? arabicOnly(day.focus) : '';
                    return (
                      <div key={dIdx} className="bg-white rounded-xl border border-[#E9E9EB] overflow-hidden">
                        <div className="px-3.5 py-2.5 flex items-center justify-between gap-2 border-b border-[#E9E9EB]">
                          <div className="min-w-0">
                            <p className="text-[12.5px] font-black text-[#131316]">
                              اليوم {dIdx + 1}: {label.title}
                            </p>
                            {(label.muscles || focus) && (
                              <p className="text-[10.5px] text-[#6B6B74] mt-0.5">{label.muscles || focus}</p>
                            )}
                          </div>
                          <span className="text-[10.5px] text-[#6B6B74] font-bold whitespace-nowrap shrink-0">
                            {day.exercises?.length || 0} تمارين
                          </span>
                        </div>

                        <div className="divide-y divide-[#F1F1F2]">
                          {day.exercises?.map((ex: ExerciseEntry, eIdx: number) => (
                            <div key={eIdx} className="px-3.5 py-2.5">
                              <p className="text-[12px] font-bold text-[#131316] leading-snug">{ex.name_ar || exerciseAr(ex.exercise_name)}</p>
                              <p className="text-[10.5px] text-[#6B6B74] mt-0.5">
                                {setsRepsAr(ex.sets_reps)} · {muscleAr(ex.target_muscle)}
                              </p>
                              {ex.alternative && (arabicOnly(ex.alternative) || ex.alternative) && (
                                <p className="text-[10.5px] text-[#6B6B74] mt-0.5">
                                  <span className="font-bold text-[#131316]">بديل:</span> {arabicOnly(ex.alternative) || ex.alternative}
                                </p>
                              )}
                            </div>
                          ))}
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>

              {/* Section 3: Recovery */}
              <div className="bg-white border border-[#E9E9EB] rounded-xl px-3.5 py-3 space-y-2">
                <p className="font-black text-[12.5px] text-[#131316]">وصايا الكوتش للاستشفاء</p>
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5 text-[11px] text-[#6B6B74] leading-relaxed">
                  <p><strong className="text-[#131316]">النوم:</strong> من 7 لـ8 ساعات ونص كل ليلة.</p>
                  <p><strong className="text-[#131316]">الزيادة:</strong> زوّد الوزن أو تكرار واحد كل أسبوع بس.</p>
                  <p><strong className="text-[#131316]">الراحة:</strong> من 90 لـ120 ثانية بين المجموعات.</p>
                </div>
              </div>

              {/* Document Footer */}
              <div className="pt-3 border-t border-[#E9E9EB] flex items-center justify-between gap-2 text-[10px] text-[#6B6B74]">
                <span className="flex items-center gap-1.5 text-[#131316] font-bold">
                  <ApexMark size={14} />
                  أبيكس فيت
                </span>
                <span>خطة صادرة من كوتش أبيكس</span>
              </div>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
