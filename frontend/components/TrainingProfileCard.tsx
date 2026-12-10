'use client';
import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { toast } from 'react-hot-toast';

interface Props {
  injuries?: string | null;
  equipment?: string | null;
  preferredDays?: string | null;
  preferredTimes?: string | null;
}

const fieldClass =
  'w-full border border-[#E9E9EB] bg-white px-3 py-2 rounded-xl text-[12.5px] font-bold text-[#131316] focus:ring-2 focus:ring-[#F0531B]/25 outline-none';

/**
 * The training facts only the trainee knows: what hurts, what kit they have, and
 * when they can train. A coach cannot program around what nobody wrote down.
 */
export default function TrainingProfileCard({ injuries, equipment, preferredDays, preferredTimes }: Props) {
  const [form, setForm] = useState({
    injuries: injuries || '',
    available_equipment: equipment || '',
    preferred_days: preferredDays || '',
    preferred_times: preferredTimes || '',
  });
  const [saving, setSaving] = useState(false);
  const router = useRouter();

  const save = async () => {
    setSaving(true);
    try {
      const res = await fetch('/api/me/training-profile', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(form),
      });
      if (!res.ok) {
        toast.error('مش قادرين نحفظ بياناتك دلوقتي. جرّب تاني.');
        return;
      }
      toast.success('تم حفظ بيانات التدريب.');
      router.refresh();
    } catch {
      toast.error('خطأ في الاتصال بالسيرفر');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="dash-row" style={{ display: 'block' }}>
      <div className="dash-row-l">
        <b>بيانات التدريب</b>
        الإصابات والمعدات والأيام اللي تقدر تتمرن فيها
      </div>
      <div className="mt-3 grid grid-cols-1 sm:grid-cols-2 gap-2">
        <label className="block">
          <span className="text-[11px] font-bold text-[#6B6B74]">إصابات أو قيود طبية</span>
          <input
            className={fieldClass}
            value={form.injuries}
            onChange={(e) => setForm({ ...form, injuries: e.target.value })}
            placeholder="مثال: ركبة يمين قديمة، مفيش قفز"
          />
        </label>
        <label className="block">
          <span className="text-[11px] font-bold text-[#6B6B74]">المعدات المتاحة</span>
          <input
            className={fieldClass}
            value={form.available_equipment}
            onChange={(e) => setForm({ ...form, available_equipment: e.target.value })}
            placeholder="مثال: جيم كامل / دمبل بس / بيت"
          />
        </label>
        <label className="block">
          <span className="text-[11px] font-bold text-[#6B6B74]">الأيام المفضلة</span>
          <input
            className={fieldClass}
            value={form.preferred_days}
            onChange={(e) => setForm({ ...form, preferred_days: e.target.value })}
            placeholder="مثال: السبت والثلاثاء والخميس"
          />
        </label>
        <label className="block">
          <span className="text-[11px] font-bold text-[#6B6B74]">الأوقات المفضلة</span>
          <input
            className={fieldClass}
            value={form.preferred_times}
            onChange={(e) => setForm({ ...form, preferred_times: e.target.value })}
            placeholder="مثال: بعد المغرب"
          />
        </label>
      </div>
      <button
        type="button"
        onClick={save}
        disabled={saving}
        className="mt-3 px-4 py-2 bg-[#F0531B] hover:bg-[#d94815] disabled:opacity-60 text-white font-bold rounded-xl text-[12.5px] transition-colors"
      >
        {saving ? 'بنحفظ...' : 'احفظ بيانات التدريب'}
      </button>
    </div>
  );
}
