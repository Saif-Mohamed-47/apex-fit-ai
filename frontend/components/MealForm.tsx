'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { toast } from 'react-hot-toast';

const FIELD =
  'w-full min-w-0 bg-[#F4F4F5] border border-transparent focus:border-[#F0531B] focus:bg-white text-[#131316] placeholder:text-[#9A9AA2] rounded-xl p-3 text-[13px] font-bold outline-none text-right transition-colors';

const LABEL = 'block text-[11px] font-bold text-[#7B7B84] mb-1';

export default function MealForm() {
  const [formData, setFormData] = useState({
    name: '',
    calories: '',
    protein_g: '',
    carbs_g: '',
    fat_g: '',
  });
  const router = useRouter();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const localDate = new Date().toLocaleDateString('en-CA');

    const res = await fetch('/api/meals', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        ...formData,
        calories: parseInt(formData.calories),
        protein_g: parseFloat(formData.protein_g),
        carbs_g: parseFloat(formData.carbs_g),
        fat_g: parseFloat(formData.fat_g),
        date: localDate,
      }),
    });

    if (res.ok) {
      router.refresh();
      setFormData({ name: '', calories: '', protein_g: '', carbs_g: '', fat_g: '' });
      toast.success('اتسجلت، الحساب اتحدث.');
    } else {
      toast.error('مش قادرين نسجل الأكلة، جرب تاني.');
    }
  };

  return (
    <form
      onSubmit={handleSubmit}
      className="flex flex-col gap-3 p-5 sm:p-6 bg-white border border-[#E9E9EB] rounded-3xl mt-3"
    >
      <div>
        <h2 className="text-[15px] font-bold text-[#131316]">سجّل أكلة</h2>
        <p className="text-[11.5px] text-[#7B7B84] mt-0.5">السعرات والماكروز بتتحدث في نفس اللحظة</p>
      </div>

      <label className="block">
        <span className={LABEL}>اسم الأكلة</span>
        <input
          type="text"
          placeholder="مثال: فراخ مشوية ورز"
          value={formData.name}
          className={FIELD}
          onChange={(e) => setFormData({ ...formData, name: e.target.value })}
          required
        />
      </label>

      <div className="grid grid-cols-2 gap-3">
        <label className="block min-w-0">
          <span className={LABEL}>سعرات</span>
          <input
            type="number"
            inputMode="numeric"
            dir="ltr"
            placeholder="450"
            value={formData.calories}
            className={FIELD}
            onChange={(e) => setFormData({ ...formData, calories: e.target.value })}
            required
          />
        </label>
        <label className="block min-w-0">
          <span className={LABEL}>بروتين (جم)</span>
          <input
            type="number"
            inputMode="decimal"
            dir="ltr"
            placeholder="35"
            value={formData.protein_g}
            className={FIELD}
            onChange={(e) => setFormData({ ...formData, protein_g: e.target.value })}
            required
          />
        </label>
        <label className="block min-w-0">
          <span className={LABEL}>كارب (جم)</span>
          <input
            type="number"
            inputMode="decimal"
            dir="ltr"
            placeholder="50"
            value={formData.carbs_g}
            className={FIELD}
            onChange={(e) => setFormData({ ...formData, carbs_g: e.target.value })}
            required
          />
        </label>
        <label className="block min-w-0">
          <span className={LABEL}>دهون (جم)</span>
          <input
            type="number"
            inputMode="decimal"
            dir="ltr"
            placeholder="12"
            value={formData.fat_g}
            className={FIELD}
            onChange={(e) => setFormData({ ...formData, fat_g: e.target.value })}
            required
          />
        </label>
      </div>

      <button
        type="submit"
        className="bg-[#F0531B] text-white font-bold rounded-xl p-3 text-[15px] mt-1"
      >
        احفظ الأكلة
      </button>
    </form>
  );
}
