'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { toast } from 'react-hot-toast';

const FIELD =
  'bg-[#F4F4F5] border border-transparent focus:border-[#F0531B] text-[#131316] placeholder:text-[#9A9AA2] rounded-xl p-3 outline-none text-right transition-colors';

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

      <input
        type="text"
        placeholder="اسم الأكلة"
        value={formData.name}
        className={FIELD}
        onChange={(e) => setFormData({ ...formData, name: e.target.value })}
        required
      />

      <div className="grid grid-cols-2 gap-3">
        <input
          type="number"
          placeholder="سعرات"
          value={formData.calories}
          className={FIELD}
          onChange={(e) => setFormData({ ...formData, calories: e.target.value })}
          required
        />
        <input
          type="number"
          placeholder="بروتين (جم)"
          value={formData.protein_g}
          className={FIELD}
          onChange={(e) => setFormData({ ...formData, protein_g: e.target.value })}
          required
        />
        <input
          type="number"
          placeholder="كارب (جم)"
          value={formData.carbs_g}
          className={FIELD}
          onChange={(e) => setFormData({ ...formData, carbs_g: e.target.value })}
          required
        />
        <input
          type="number"
          placeholder="دهون (جم)"
          value={formData.fat_g}
          className={FIELD}
          onChange={(e) => setFormData({ ...formData, fat_g: e.target.value })}
          required
        />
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
