'use client';

import { useState } from 'react';

export default function WarmUpCalculator() {
  const [workingWeight, setWorkingWeight] = useState<number>(100);
  const [barWeight, setBarWeight] = useState<number>(20);
  const [isOpen, setIsOpen] = useState(false);

  const calculateWarmupSets = (target: number, bar: number) => {
    if (target <= bar) return [];

    const set1 = bar;
    const set2 = Math.round((target * 0.5) / 2.5) * 2.5;
    const set3 = Math.round((target * 0.7) / 2.5) * 2.5;
    const set4 = Math.round((target * 0.85) / 2.5) * 2.5;

    return [
      { label: 'البار لوحده', weight: set1, reps: 10, pct: 'البار' },
      { label: 'نص الوزن', weight: Math.max(bar, set2), reps: 6, pct: '50%' },
      { label: 'سبعين في المية', weight: Math.max(bar, set3), reps: 4, pct: '70%' },
      { label: 'تأقلم', weight: Math.max(bar, set4), reps: 2, pct: '85%' },
    ];
  };

  const warmupSets = calculateWarmupSets(workingWeight, barWeight);

  return (
    <div className="bg-white border border-[#E9E9EB] rounded-3xl p-5 space-y-4">
      <div className="flex justify-between items-start gap-3">
        <div className="flex items-center gap-2.5">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" className="w-5 h-5 text-[#F0531B]"><path d="M12 3c2.5 3 4.5 4.6 4.5 8a4.5 4.5 0 0 1-9 0c0-1.6.6-2.7 1.4-3.6.4 1.4 1 2 1.9 2.3-.2-2.4.6-4.8 1.2-6.7Z"/></svg>
          <div>
            <h4 className="font-bold text-[15px] text-[#131316]">هرم التسخين</h4>
            <p className="text-[11.5px] text-[#6B6B74] mt-0.5">احسب أوزان التسخين قبل التمرين</p>
          </div>
        </div>

        <button
          onClick={() => setIsOpen(!isOpen)}
          className="shrink-0 px-3 py-1.5 max-sm:min-h-[34px] bg-[#F4F4F5] text-[#F0531B] rounded-xl font-bold text-[11.5px]"
        >
          {isOpen ? 'اقفل' : 'احسب'}
        </button>
      </div>

      {isOpen && (
        <div className="space-y-4 pt-3 border-t border-[#E9E9EB]">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-[11px] text-[#6B6B74] font-bold mb-1">الوزن الشغال (كجم)</label>
              <input
                type="number"
                value={workingWeight}
                onChange={(e) => setWorkingWeight(Number(e.target.value))}
                className="w-full bg-[#F4F4F5] border border-transparent focus:border-[#F0531B] rounded-xl p-2.5 text-[#131316] font-bold text-sm outline-none text-right"
              />
            </div>
            <div>
              <label className="block text-[11px] text-[#6B6B74] font-bold mb-1">وزن البار (كجم)</label>
              <input
                type="number"
                value={barWeight}
                onChange={(e) => setBarWeight(Number(e.target.value))}
                className="w-full bg-[#F4F4F5] border border-transparent focus:border-[#F0531B] rounded-xl p-2.5 text-[#131316] font-bold text-sm outline-none text-right"
              />
            </div>
          </div>

          <div className="space-y-2">
            <p className="text-[11.5px] font-bold text-[#6B6B74]">التسخين المقترح</p>
            {warmupSets.map((s, idx) => (
              <div
                key={idx}
                className="bg-[#F4F4F5] p-3 rounded-xl flex justify-between items-center text-xs"
              >
                <div className="flex items-center gap-3">
                  <span className="w-6 h-6 rounded-lg bg-white text-[#F0531B] font-bold flex items-center justify-center text-[10px]">
                    {idx + 1}
                  </span>
                  <div>
                    <span className="font-bold text-[#131316] text-sm">{s.weight} كجم</span>
                    <span className="text-[#6B6B74] ms-2">× {s.reps} تكرار</span>
                  </div>
                </div>
                <span className="px-2 py-0.5 bg-white text-[#6B6B74] rounded text-[10px]">{s.pct}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
