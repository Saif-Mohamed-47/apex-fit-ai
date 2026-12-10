'use client';

import { useEffect, useState } from 'react';
import type { AdaptiveRecommendation } from '@/lib/types';

const DIFFICULTY_OPTIONS = [
  { id: 'easy', label: 'سهل' },
  { id: 'moderate', label: 'مناسب' },
  { id: 'hard', label: 'صعب' },
  { id: 'failed', label: 'مقدرتش' },
];

export default function WorkoutLogger({ exercise_name }: { exercise_name: string }) {
  const [recommendation, setRecommendation] = useState<AdaptiveRecommendation | null>(null);
  const [weight, setWeight] = useState('');
  const [reps, setReps] = useState('');
  const [difficulty, setDifficulty] = useState('moderate');
  const [setNumber, setSetNumber] = useState(1);
  const [status, setStatus] = useState<'idle' | 'logging' | 'success' | 'error'>('idle');
  const [loggedSet, setLoggedSet] = useState<number | null>(null);

  useEffect(() => {
    fetch(`/api/workout-recommendation/adaptive/${encodeURIComponent(exercise_name)}`)
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => setRecommendation(data))
      .catch(() => setRecommendation(null));
  }, [exercise_name]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (status === 'logging') return;
    const currentSet = setNumber;
    setStatus('logging');
    try {
      const res = await fetch('/api/workout-logs/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          exercise_name,
          // The backend needs the rep target to decide whether the weight may go up
          // (a "moderate" set that missed the target reps must not trigger a jump).
          target_reps: recommendation?.target_reps ?? undefined,
          target_weight_kg: recommendation?.recommended_weight_kg ?? undefined,
          actual_weight_kg: parseFloat(weight),
          actual_reps: parseInt(reps),
          difficulty_rating: difficulty,
          set_number: currentSet,
        }),
      });
      if (!res.ok) {
        setStatus('error');
        return;
      }
      setLoggedSet(currentSet);
      setSetNumber(currentSet + 1);
      setWeight('');
      setReps('');
      setStatus('success');
      setTimeout(() => setStatus('idle'), 2400);
    } catch {
      setStatus('error');
    }
  };

  const showGuidance = recommendation && (recommendation.reasoning || recommendation.recommended_weight_kg);

  return (
    <div className="bg-white border border-[#E9E9EB] rounded-2xl p-4 space-y-3.5">
      <div className="flex items-center justify-between gap-2">
        <h4 className="text-[13px] font-black text-[#131316]">سجّل مجموعاتك</h4>
        <span className="text-[11px] font-bold text-[#6B6B74]">المجموعة {setNumber}</span>
      </div>

      {showGuidance && (
        <div className="rounded-xl bg-[#F4F4F5] px-3 py-2.5 space-y-1.5">
          <div className="flex items-center justify-between gap-2">
            <span className="text-[11px] font-black text-[#131316] min-w-0">توصية الكوتش</span>
            {recommendation?.recommended_weight_kg ? (
              <span className="text-[11px] font-black text-[#F0531B] bg-white border border-[#E9E9EB] rounded-lg px-2 py-0.5 whitespace-nowrap">
                الوزن المقترح {recommendation.recommended_weight_kg} كجم
              </span>
            ) : null}
          </div>
          {recommendation?.reasoning && (
            <p className="text-[11.5px] text-[#6B6B74] leading-relaxed">{recommendation.reasoning}</p>
          )}
        </div>
      )}

      <form onSubmit={handleSubmit} className="space-y-3">
        <div className="grid grid-cols-2 gap-2.5 min-w-0">
          <label className="block min-w-0">
            <span className="block text-[11px] font-bold text-[#6B6B74] mb-1">الوزن (كجم)</span>
            <input
              type="number"
              inputMode="decimal"
              min="0"
              step="0.5"
              dir="ltr"
              value={weight}
              onChange={(e) => setWeight(e.target.value)}
              className="w-full min-w-0 bg-[#F4F4F5] border border-[#E9E9EB] rounded-xl px-3 py-2.5 text-[13px] font-bold text-[#131316] text-right outline-none focus:border-[#F0531B] focus:bg-white transition-colors"
              required
            />
          </label>
          <label className="block min-w-0">
            <span className="block text-[11px] font-bold text-[#6B6B74] mb-1">التكرارات</span>
            <input
              type="number"
              inputMode="numeric"
              min="0"
              step="1"
              dir="ltr"
              value={reps}
              onChange={(e) => setReps(e.target.value)}
              className="w-full min-w-0 bg-[#F4F4F5] border border-[#E9E9EB] rounded-xl px-3 py-2.5 text-[13px] font-bold text-[#131316] text-right outline-none focus:border-[#F0531B] focus:bg-white transition-colors"
              required
            />
          </label>
        </div>

        <div>
          <span className="block text-[11px] font-bold text-[#6B6B74] mb-1">المجموعة كانت إزاي</span>
          <div className="grid grid-cols-4 gap-1.5">
            {DIFFICULTY_OPTIONS.map((option) => (
              <button
                key={option.id}
                type="button"
                onClick={() => setDifficulty(option.id)}
                className={`py-2 rounded-xl text-[11.5px] font-bold border transition-colors ${
                  difficulty === option.id
                    ? 'bg-white text-[#131316] border-[#131316]'
                    : 'bg-[#F4F4F5] text-[#6B6B74] border-transparent'
                }`}
              >
                {option.label}
              </button>
            ))}
          </div>
        </div>

        <button
          type="submit"
          disabled={status === 'logging'}
          className={`w-full py-3 rounded-xl font-black text-[12.5px] flex items-center justify-center gap-2 transition-colors ${
            status === 'success'
              ? 'bg-[#15161A] text-white'
              : 'bg-[#F0531B] text-white hover:bg-[#d94815]'
          } disabled:opacity-60`}
        >
          {status === 'success' ? (
            <>
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                <path d="m5 13 4 4L19 7" />
              </svg>
              <span>اتسجلت المجموعة {loggedSet}</span>
            </>
          ) : status === 'logging' ? (
            <span>بنسجل المجموعة {setNumber}...</span>
          ) : (
            <span>سجّل المجموعة {setNumber}</span>
          )}
        </button>

        {status === 'error' && (
          <p className="text-[11.5px] font-bold text-[#131316] bg-[#FFF0E9] rounded-xl px-3 py-2">
            مقدرناش نسجل المجموعة. اتأكد من الاتصال وجرب تاني.
          </p>
        )}
      </form>
    </div>
  );
}
