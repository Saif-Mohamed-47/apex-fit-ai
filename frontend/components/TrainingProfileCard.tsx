'use client';
import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { toast } from 'react-hot-toast';
import type { EquipmentCatalog, MyEquipment } from '@/lib/types';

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
 * when they can train. A coach cannot program around what nobody wrote down,
 * and the planner cannot avoid a machine the trainee does not own unless they
 * tick the ones they do.
 *
 * The kit is a list of ticks, not free text, because the plan reads keys: a
 * sentence like "دمبل بس" could not be trusted to mean exactly a dumbbell.
 * Anything saved before this screen existed is read by the API and shown back
 * as ticks where it can be.
 */
export default function TrainingProfileCard({ injuries, preferredDays, preferredTimes }: Props) {
  const [form, setForm] = useState({
    injuries: injuries || '',
    preferred_days: preferredDays || '',
    preferred_times: preferredTimes || '',
  });
  const [catalog, setCatalog] = useState<EquipmentCatalog | null>(null);
  const [selected, setSelected] = useState<Set<string>>(new Set());
  const [equipmentReady, setEquipmentReady] = useState(false);
  const [legacy, setLegacy] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const router = useRouter();

  useEffect(() => {
    let alive = true;
    fetch('/api/me/equipment')
      .then((res) => (res.ok ? res.json() : null))
      .then((data: MyEquipment | null) => {
        if (!alive || !data?.catalog) return;
        setCatalog(data.catalog);
        setSelected(new Set((data.keys || []).filter((key) => key !== 'bodyweight')));
        setEquipmentReady(true);
        // Saved words the picker could not read still belong to the trainee;
        // show them instead of pretending the field was empty.
        if (!data.known && data.raw) setLegacy(data.raw);
      })
      .catch(() => {
        // The rest of the card still saves; only the kit stays untouched.
      });
    return () => {
      alive = false;
    };
  }, []);

  const toggle = (key: string) => {
    setSelected((current) => {
      const next = new Set(current);
      if (next.has(key)) next.delete(key);
      else next.add(key);
      return next;
    });
  };

  const applyPreset = (keys: string[]) => {
    setSelected(new Set(keys.filter((key) => key !== 'bodyweight')));
    setLegacy(null);
  };

  const save = async () => {
    setSaving(true);
    try {
      const body: Record<string, string> = { ...form };
      if (equipmentReady) {
        // The body is always available, so the saved list is the ticks plus it.
        body.available_equipment = JSON.stringify(['bodyweight', ...Array.from(selected)]);
      }
      const res = await fetch('/api/me/training-profile', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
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
        <label className="block sm:col-span-2">
          <span className="text-[11px] font-bold text-[#6B6B74]">إصابات أو قيود طبية</span>
          <input
            className={fieldClass}
            value={form.injuries}
            onChange={(e) => setForm({ ...form, injuries: e.target.value })}
            placeholder="مثال: ركبة يمين قديمة، مفيش قفز"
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

      <div className="mt-4 pt-3 border-t border-[#F1F1F2]">
        <div className="flex items-baseline justify-between gap-2 flex-wrap">
          <span className="text-[11px] font-bold text-[#6B6B74]">المعدات المتاحة في جيمك</span>
          <span className="text-[10.5px] text-[#9A9AA2]">الخطة بتستخدم المتاح بس</span>
        </div>
        <p className="text-[10.5px] text-[#6B6B74] mt-1 leading-relaxed">
          علّم على اللي موجود عندك. أي تمرين محتاج جهاز مش موجود هيتبدّل ببديل بيشتغل نفس العضلة.
        </p>

        {legacy && (
          <p className="mt-2 text-[10.5px] text-[#B23A0C] bg-[#FFF0E9] rounded-lg px-2.5 py-1.5">
            المعدات المسجلة قبل كده: «{legacy}». اختار من تحت عشان الخطة تمشي على المتاح بالظبط.
          </p>
        )}

        {!equipmentReady && (
          <p className="mt-2 text-[10.5px] text-[#9A9AA2]">بنحمّل قايمة المعدات...</p>
        )}

        {equipmentReady && catalog && (
          <div className="mt-2.5 space-y-3">
            <div className="flex flex-wrap gap-1.5">
              {catalog.presets.map((preset) => (
                <button
                  key={preset.key}
                  type="button"
                  onClick={() => applyPreset(preset.keys)}
                  className="px-2.5 py-1.5 rounded-lg bg-[#F4F4F5] text-[#131316] border border-[#E4E4E7] text-[11px] font-bold hover:border-[#F0531B]/40"
                >
                  {preset.name_ar}
                </button>
              ))}
            </div>

            {catalog.groups.map((group) => (
              <div key={group.key}>
                <p className="text-[10.5px] font-bold text-[#9A9AA2] mb-1">{group.name_ar}</p>
                <div className="flex flex-wrap gap-1.5">
                  {group.items.map((item) => {
                    const always = item.key === 'bodyweight';
                    const active = always || selected.has(item.key);
                    return (
                      <button
                        key={item.key}
                        type="button"
                        aria-pressed={active}
                        disabled={always}
                        onClick={() => toggle(item.key)}
                        className={`px-2.5 py-1.5 rounded-lg text-[11px] font-bold border transition-colors ${
                          active
                            ? 'bg-white text-[#131316] border-[#131316]'
                            : 'bg-[#F4F4F5] text-[#6B6B74] border-transparent'
                        } ${always ? 'opacity-70' : ''}`}
                      >
                        {item.name_ar}
                      </button>
                    );
                  })}
                </div>
              </div>
            ))}

            {selected.size === 0 && (
              <p className="text-[10.5px] text-[#B23A0C]">
                مفيش أجهزة مختارة — الخطة هتكون بوزن الجسم بس. علّم على أي جهاز عندك لو فيه.
              </p>
            )}
          </div>
        )}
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
