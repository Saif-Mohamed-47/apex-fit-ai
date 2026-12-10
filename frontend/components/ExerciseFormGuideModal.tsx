'use client';

import { useState, useEffect, useRef } from 'react';
import Image from 'next/image';
import { ExerciseGuide, getExerciseGuide, ExerciseAlternativeItem } from '@/lib/exerciseGuides';
import { arabicOnly } from '@/lib/ar';

// The guide library keeps some fields as "عربي (English)". Show the Arabic
// part; if a field has no Arabic at all, keep it as it came rather than blank.
const ar = (text?: string | null) => {
  const cleaned = arabicOnly(text);
  return cleaned || String(text ?? '');
};

type IconName = 'target' | 'bulb' | 'list' | 'alert' | 'shield' | 'refresh' | 'eye' | 'check' | 'back' | 'close' | 'wind';

function Icon({ name, className = 'w-4 h-4' }: { name: IconName; className?: string }) {
  const paths: Record<IconName, React.ReactNode> = {
    target: (
      <>
        <circle cx="12" cy="12" r="8" />
        <circle cx="12" cy="12" r="3.2" />
      </>
    ),
    bulb: (
      <>
        <path d="M9 17h6M10 20h4" />
        <path d="M12 3.5a5.5 5.5 0 00-3.2 9.9V17h6.4v-3.6A5.5 5.5 0 0012 3.5z" />
      </>
    ),
    list: (
      <>
        <path d="M8 6.5h12M8 12h12M8 17.5h12" />
        <path d="M4 6.5h.01M4 12h.01M4 17.5h.01" />
      </>
    ),
    alert: (
      <>
        <path d="M12 4.5l8 14H4z" />
        <path d="M12 10v4M12 16.5h.01" />
      </>
    ),
    shield: (
      <>
        <path d="M12 3.5l7.5 3v6c0 4.2-3.1 7.4-7.5 9-4.4-1.6-7.5-4.8-7.5-9V6.5z" />
      </>
    ),
    refresh: (
      <>
        <path d="M20 12a8 8 0 10-2.6 5.9" />
        <path d="M20 5.5V12h-6" />
      </>
    ),
    eye: (
      <>
        <path d="M2.5 12S6 6.5 12 6.5 21.5 12 21.5 12 18 17.5 12 17.5 2.5 12 2.5 12z" />
        <circle cx="12" cy="12" r="2.6" />
      </>
    ),
    check: (
      <>
        <path d="M5 12.5l4.5 4.5L19 7" />
      </>
    ),
    back: (
      <>
        <path d="M5 12h14M11 6l6 6-6 6" />
      </>
    ),
    close: (
      <>
        <path d="M6 6l12 12M18 6L6 18" />
      </>
    ),
    wind: (
      <>
        <path d="M4 9h9.5a3 3 0 10-3-3" />
        <path d="M4 15h12a3 3 0 11-3 3" />
      </>
    ),
  };

  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.7"
      strokeLinecap="round"
      strokeLinejoin="round"
      className={className}
      aria-hidden="true"
    >
      {paths[name]}
    </svg>
  );
}

export default function ExerciseFormGuideModal({
  exerciseName,
  isOpen,
  onClose,
}: {
  exerciseName: string;
  isOpen: boolean;
  onClose: () => void;
}) {
  const [selectedVariationId, setSelectedVariationId] = useState<'main' | string>('main');
  const scrollContainerRef = useRef<HTMLDivElement>(null);

  // Reset to 'main' when exercise changes or modal opens
  useEffect(() => {
    queueMicrotask(() => setSelectedVariationId('main'));
  }, [exerciseName, isOpen]);

  if (!isOpen) return null;

  const guide: ExerciseGuide = getExerciseGuide(exerciseName);
  const activeAlternative: ExerciseAlternativeItem | undefined =
    selectedVariationId !== 'main'
      ? guide.alternatives_list.find((alt) => alt.id === selectedVariationId)
      : undefined;

  const isAlt = !!activeAlternative;
  const currentTitle = isAlt ? activeAlternative.arabic_title : guide.arabic_name;
  const currentImage = isAlt ? activeAlternative.image : guide.image;
  const currentTargetMuscle = isAlt ? activeAlternative.target_muscle : guide.target_muscle;
  const currentSteps = isAlt ? activeAlternative.steps : guide.steps;
  const currentMistakes = isAlt ? activeAlternative.mistakes : guide.mistakes;
  const currentSafetyNote = isAlt ? activeAlternative.safety_note : guide.safety_note;

  const handleSelectVariation = (id: 'main' | string) => {
    setSelectedVariationId(id);
    if (scrollContainerRef.current) {
      scrollContainerRef.current.scrollTo({ top: 0, behavior: 'smooth' });
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-3 sm:p-6 bg-[#131316]/45 backdrop-blur-sm">
      <div
        ref={scrollContainerRef}
        className="relative w-full max-w-3xl max-h-[92vh] overflow-y-auto bg-white border border-[#E9E9EB] rounded-3xl shadow-2xl p-5 sm:p-7 space-y-5 custom-scrollbar"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="flex items-start justify-between gap-4 border-b border-[#E9E9EB] pb-4">
          <div className="space-y-1.5">
            <div className="flex items-center gap-2 flex-wrap">
              <span className="px-2.5 py-0.5 rounded-full text-[10.5px] font-black bg-[#FFF0E9] text-[#F0531B]">
                دليل التكنيك
              </span>
              <span className="px-2.5 py-0.5 rounded-full text-[10.5px] font-bold bg-[#F4F4F5] text-[#6B6B74]">
                {isAlt ? ar(activeAlternative.category_label) : 'التمرين الأساسي'}
              </span>
            </div>
            <h3 className="text-xl sm:text-2xl font-black text-[#131316]">{ar(currentTitle)}</h3>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="w-9 h-9 rounded-full bg-[#F4F4F5] hover:bg-[#E9E9EB] text-[#6B6B74] hover:text-[#131316] flex items-center justify-center transition-colors shrink-0"
            aria-label="إغلاق دليل التكنيك"
          >
            <Icon name="close" />
          </button>
        </div>

        {/* Variation tabs */}
        {guide.alternatives_list && guide.alternatives_list.length > 0 && (
          <div className="bg-[#F4F4F5] p-2.5 rounded-2xl space-y-2">
            <span className="text-[11px] font-bold text-[#6B6B74] px-1">اختار شكل التمرين اللي عايز تشوفه:</span>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
              <button
                type="button"
                onClick={() => handleSelectVariation('main')}
                className={`py-2.5 px-3 rounded-xl text-[12px] font-black border transition-colors truncate ${
                  selectedVariationId === 'main'
                    ? 'bg-[#F0531B] border-[#F0531B] text-white'
                    : 'bg-white border-[#E9E9EB] text-[#6B6B74] hover:text-[#131316]'
                }`}
              >
                التمرين الأساسي
              </button>

              {guide.alternatives_list.map((alt) => {
                const isActive = selectedVariationId === alt.id;
                return (
                  <button
                    key={alt.id}
                    type="button"
                    onClick={() => handleSelectVariation(alt.id)}
                    className={`py-2.5 px-3 rounded-xl text-[12px] font-black border transition-colors truncate ${
                      isActive
                        ? 'bg-[#F0531B] border-[#F0531B] text-white'
                        : 'bg-white border-[#E9E9EB] text-[#6B6B74] hover:text-[#131316]'
                    }`}
                  >
                    {ar(alt.category_label)}
                  </button>
                );
              })}
            </div>
          </div>
        )}

        {/* Active alternative banner */}
        {isAlt && (
          <div className="bg-[#FFF0E9] border border-[#F0531B]/25 rounded-2xl p-3.5 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3">
            <div className="flex items-center gap-2 text-[12px]">
              <span className="text-[#F0531B] shrink-0">
                <Icon name="bulb" />
              </span>
              <div>
                <span className="text-[#6B6B74]">معروض الآن: </span>
                <strong className="text-[#131316]">{ar(activeAlternative.arabic_title)}</strong>
                <span className="text-[#6B6B74] text-[11px] block sm:inline sm:me-2"> (بديل لـ {ar(guide.arabic_name)})</span>
              </div>
            </div>
            <button
              type="button"
              onClick={() => handleSelectVariation('main')}
              className="text-[11.5px] px-3 py-1.5 rounded-lg bg-white border border-[#E9E9EB] text-[#131316] font-bold transition-colors hover:bg-[#F4F4F5] shrink-0"
            >
              العودة للتمرين الأساسي
            </button>
          </div>
        )}

        {/* Photo */}
        {currentImage && (
          <div className="space-y-2">
            <div className="relative w-full h-56 sm:h-72 rounded-2xl overflow-hidden border border-[#E9E9EB] bg-[#F4F4F5]">
              <Image
                src={currentImage}
                alt=""
                fill
                className="object-cover"
                priority
              />
            </div>
            <p className="text-[11.5px] text-[#6B6B74] leading-relaxed">
              {isAlt ? `ليه البديل ده: ${ar(activeAlternative.why_choose)}` : `إيقاع الحركة المقترح: ${ar(guide.tempo)}`}
            </p>
          </div>
        )}

        {/* Muscle + secondary */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div className="bg-[#F4F4F5] p-4 rounded-xl space-y-1">
            <p className="text-[11px] font-black text-[#F0531B] flex items-center gap-1.5">
              <Icon name="target" className="w-3.5 h-3.5" />
              العضلة المستهدفة
            </p>
            <p className="text-[12.5px] text-[#131316] font-bold">{ar(currentTargetMuscle)}</p>
          </div>
          <div className="bg-[#F4F4F5] p-4 rounded-xl space-y-1">
            <p className="text-[11px] font-black text-[#6B6B74] flex items-center gap-1.5">
              <Icon name={isAlt ? 'bulb' : 'list'} className="w-3.5 h-3.5" />
              {isAlt ? 'ميزة البديل ده' : 'العضلات المساعدة'}
            </p>
            <p className="text-[12.5px] text-[#131316] font-bold">
              {isAlt ? ar(activeAlternative.why_choose) : ar(guide.secondary_muscles)}
            </p>
          </div>
        </div>

        {/* Steps */}
        <div className="space-y-3">
          <div className="flex items-center justify-between gap-2">
            <h4 className="text-[13.5px] font-black text-[#131316] flex items-center gap-2">
              <span className="text-[#F0531B]">
                <Icon name="list" />
              </span>
              خطوات التكنيك
            </h4>
            <span className="text-[11px] text-[#6B6B74] font-bold">
              {isAlt ? ar(activeAlternative.category_label) : 'التكنيك القياسي'}
            </span>
          </div>
          <div className="space-y-2">
            {currentSteps.map((step, idx) => (
              <div key={idx} className="bg-[#F4F4F5] p-3.5 rounded-xl space-y-1.5">
                <div className="flex items-center gap-2">
                  <span className="w-5 h-5 rounded-full bg-white text-[#F0531B] flex items-center justify-center text-[10px] font-black shrink-0">
                    {idx + 1}
                  </span>
                  <p className="text-[12px] font-black text-[#131316]">{ar(step.phase)}</p>
                </div>
                <p className="text-[12px] text-[#6B6B74] leading-relaxed ps-7">{ar(step.description)}</p>
              </div>
            ))}
          </div>
        </div>

        {/* Breathing */}
        <div className="bg-[#FFF0E9] border border-[#F0531B]/20 rounded-xl p-3.5 flex items-start gap-2.5">
          <span className="text-[#F0531B] shrink-0 mt-0.5">
            <Icon name="wind" />
          </span>
          <div className="text-[12px] leading-relaxed">
            <strong className="text-[#131316]">التنفس وشد البطن: </strong>
            <span className="text-[#6B6B74]">
              {isAlt
                ? 'خد نفس عميق وإنت بتنزل أو بتشد، وطلّعه على هدوء وإنت بتدفع أو بتسحب في أصعب نقطة.'
                : ar(guide.breathing)}
            </span>
          </div>
        </div>

        {/* Mistakes */}
        <div className="border border-[#E9E9EB] rounded-2xl p-4 space-y-2">
          <h4 className="text-[12.5px] font-black text-[#131316] flex items-center gap-2">
            <span className="text-[#F0531B]">
              <Icon name="alert" />
            </span>
            أخطاء شائعة خد بالك منها
          </h4>
          <ul className="space-y-1.5">
            {currentMistakes.map((mistake, idx) => (
              <li key={idx} className="text-[12px] text-[#6B6B74] leading-relaxed flex items-start gap-2">
                <span className="w-1 h-1 rounded-full bg-[#F0531B] mt-2 shrink-0" />
                <span>{ar(mistake)}</span>
              </li>
            ))}
          </ul>
        </div>

        {/* Safety */}
        <div className="border border-[#E9E9EB] rounded-xl p-3.5 flex items-start gap-2.5">
          <span className="text-[#F0531B] shrink-0 mt-0.5">
            <Icon name="shield" />
          </span>
          <div className="text-[12px] leading-relaxed">
            <strong className="text-[#131316]">نصيحة عشان تتجنب الإصابة: </strong>
            <span className="text-[#6B6B74]">{ar(currentSafetyNote)}</span>
          </div>
        </div>

        {/* Alternatives */}
        {guide.alternatives_list && guide.alternatives_list.length > 0 && (
          <div className="space-y-3 border-t border-[#E9E9EB] pt-5">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-1">
              <h4 className="text-[13.5px] font-black text-[#131316] flex items-center gap-2">
                <span className="text-[#F0531B]">
                  <Icon name="refresh" />
                </span>
                كل بدائل التمرين
              </h4>
              <span className="text-[11px] text-[#6B6B74]">اضغط على أي بديل تشوف تكنيكه كامل فوق</span>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              {guide.alternatives_list.map((alt) => {
                const isCurrent = selectedVariationId === alt.id;
                return (
                  <div
                    key={alt.id}
                    onClick={() => handleSelectVariation(alt.id)}
                    className={`rounded-2xl border overflow-hidden bg-white cursor-pointer transition-colors flex flex-col ${
                      isCurrent ? 'border-[#F0531B]' : 'border-[#E9E9EB] hover:border-[#F0531B]/40'
                    }`}
                  >
                    <div className="relative w-full h-40 overflow-hidden bg-[#F4F4F5]">
                      <Image src={alt.image} alt="" fill className="object-cover" />
                      <span className="absolute top-2.5 right-2.5 px-2.5 py-1 rounded-full text-[10px] font-black bg-white/95 text-[#6B6B74]">
                        {ar(alt.category_label)}
                      </span>
                      {isCurrent && (
                        <span className="absolute top-2.5 left-2.5 px-2.5 py-1 rounded-full text-[10px] font-black bg-[#F0531B] text-white">
                          معروض دلوقتي
                        </span>
                      )}
                    </div>

                    <div className="p-3.5 space-y-2 flex-1 flex flex-col justify-between">
                      <div className="space-y-1">
                        <h5 className="font-black text-[13px] text-[#131316]">{ar(alt.arabic_title)}</h5>
                        <p className="text-[11.5px] text-[#6B6B74] leading-relaxed">{ar(alt.why_choose)}</p>
                      </div>
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          handleSelectVariation(alt.id);
                        }}
                        className={`w-full py-2 px-3 rounded-xl text-[11.5px] font-black transition-colors flex items-center justify-center gap-1.5 border ${
                          isCurrent
                            ? 'bg-[#FFF0E9] text-[#F0531B] border-[#F0531B]/30'
                            : 'bg-white text-[#131316] border-[#E9E9EB] hover:bg-[#F4F4F5]'
                        }`}
                      >
                        <Icon name={isCurrent ? 'check' : 'eye'} className="w-3.5 h-3.5" />
                        {isCurrent ? 'التكنيك معروض فوق' : 'اعرض التكنيك'}
                      </button>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        )}

        {/* Actions */}
        <div className="pt-1 flex flex-col sm:flex-row gap-2">
          {isAlt && (
            <button
              onClick={() => handleSelectVariation('main')}
              className="w-full sm:w-1/2 py-3 bg-white border border-[#E9E9EB] hover:bg-[#F4F4F5] text-[#131316] font-black rounded-xl text-[12px] transition-colors flex items-center justify-center gap-1.5"
            >
              <Icon name="back" className="w-4 h-4" />
              العودة للتمرين الأساسي
            </button>
          )}
          <button
            onClick={onClose}
            className={`w-full ${isAlt ? 'sm:w-1/2' : ''} py-3 bg-[#F0531B] hover:bg-[#d94815] text-white font-black rounded-xl text-[12.5px] transition-colors flex items-center justify-center gap-1.5`}
          >
            <Icon name="check" className="w-4 h-4" />
            فهمت التكنيك
          </button>
        </div>
      </div>
    </div>
  );
}
