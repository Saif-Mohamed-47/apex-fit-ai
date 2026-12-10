'use client';

import { useState } from 'react';

interface FoodAlternative {
  category: string;
  original: string;
  swap: string;
  macros: string;
  benefit: string;
}

const LOCAL_SWAPS: FoodAlternative[] = [
  {
    category: 'بديل بروتين',
    original: '150 جم صدور فراخ مشوية (35 جم بروتين، 165 سعرة)',
    swap: '140 جم تونة في الماء (34 جم بروتين، 150 سعرة)',
    macros: '34 جم بروتين · 0 كارب · 1 جم دهون',
    benefit: 'بروتين سريع من غير طبخ ولا وقت تحضير.',
  },
  {
    category: 'بديل بروتين',
    original: '150 جم صدور فراخ مشوية (35 جم بروتين، 165 سعرة)',
    swap: '200 جم جبنة قريش (24 جم بروتين، 190 سعرة)',
    macros: '24 جم بروتين · 6 كارب · 8 جم دهون',
    benefit: 'بروتين بطيء الامتصاص، مناسب للعشا أو الفطار.',
  },
  {
    category: 'بديل كارب',
    original: '200 جم رز مسلوق (56 جم كارب، 260 سعرة)',
    swap: '250 جم بطاطس مسلوقة (52 جم كارب، 220 سعرة)',
    macros: '52 جم كارب · 4 جم بروتين · 0 دهون',
    benefit: 'شبع أعلى وبوتاسيوم أكتر، بيساعد ضخ العضلة.',
  },
  {
    category: 'بديل كارب',
    original: '200 جم رز مسلوق (56 جم كارب، 260 سعرة)',
    swap: '70 جم شوفان (46 جم كارب، 270 سعرة)',
    macros: '46 جم كارب · 10 جم بروتين · 5 جم دهون',
    benefit: 'ألياف عالية وطاقة مستمرة طول التمرين.',
  },
];

export default function FoodSwapWidget() {
  const [selectedIdx, setSelectedIdx] = useState(0);
  const selected = LOCAL_SWAPS[selectedIdx];

  return (
    <div className="bg-white border border-[#E9E9EB] rounded-3xl p-5 space-y-4 mt-3">
      <div className="flex justify-between items-start gap-3">
        <div className="flex items-center gap-2.5">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" className="w-5 h-5 text-[#F0531B]"><path d="M4.5 11.5h15a7.5 7.5 0 0 1-15 0Z"/><path d="M9 7.5c0-1.6 1.2-2.8 2.8-2.8"/></svg>
          <div>
            <h4 className="font-bold text-[15px] text-[#131316]">بدّل أكلك من غير ما تكسر الدايت</h4>
            <p className="text-[11.5px] text-[#6B6B74] mt-0.5">بدائل من أكل البيت المصري والعربي</p>
          </div>
        </div>

        <span className="shrink-0 px-2.5 py-1 bg-[#FFF0E9] text-[#F0531B] rounded-full text-[10.5px] font-bold">
          دايت مرن
        </span>
      </div>

      <div className="grid grid-cols-2 gap-2">
        {LOCAL_SWAPS.map((swap, idx) => (
          <button
            key={idx}
            onClick={() => setSelectedIdx(idx)}
            className={`p-2.5 rounded-xl text-right border transition-all text-xs ${
              selectedIdx === idx
                ? 'bg-[#FFF0E9] border-[#F0531B]/40 text-[#131316]'
                : 'bg-[#F4F4F5] border-transparent text-[#6B6B74]'
            }`}
          >
            <p className="font-bold truncate text-[12px]">{swap.swap.split('(')[0]}</p>
            <p className="text-[10px] text-[#9A9AA2] mt-0.5">{swap.category}</p>
          </button>
        ))}
      </div>

      <div className="bg-[#F4F4F5] rounded-2xl p-4 space-y-2.5">
        <p className="text-[11.5px] text-[#9A9AA2] line-through">{selected.original}</p>
        <p className="font-bold text-[#F0531B] text-[13.5px]">{selected.swap}</p>
        <p className="text-[11.5px] text-[#4B4B54] pt-2 border-t border-[#E4E4E7]">{selected.macros}</p>
        <p className="text-[11.5px] text-[#6B6B74] bg-white p-2 rounded-lg"><span className="inline-flex items-start gap-1.5"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" className="w-3.5 h-3.5 shrink-0 mt-0.5 text-[#F0531B]"><path d="M9 18h6M10 21h4"/><path d="M12 3a6 6 0 0 0-3.6 10.8c.5.4.8 1 .8 1.6V16h5.6v-.6c0-.6.3-1.2.8-1.6A6 6 0 0 0 12 3Z"/></svg><span>{selected.benefit}</span></span></p>
      </div>
    </div>
  );
}
