'use client';

import { useEffect, useState } from 'react';
import { toast } from 'react-hot-toast';
import '@/app/dashboard/dashboard.css';

type Form = {
  full_name: string;
  phone_number: string;
  age: string;
  weight_kg: string;
  height_cm: string;
  gender: 'male' | 'female' | '';
  goal: 'lose_fat' | 'gain_muscle' | 'maintain';
  activity_level: string;
  training_experience_months: string;
  days_per_week: string;
  role: 'client' | 'coach';
  coach_invite_code: string;
};

const EMPTY: Form = {
  full_name: '',
  phone_number: '',
  age: '',
  weight_kg: '',
  height_cm: '',
  gender: '',
  goal: 'maintain',
  activity_level: 'moderate',
  training_experience_months: '',
  days_per_week: '',
  role: 'client',
  coach_invite_code: '',
};

const inputClass = 'apx-input';
const labelClass = 'apx-label';

/** Profile completion for a Supabase account that has no app profile yet. */
export default function OnboardingPage() {
  const [form, setForm] = useState<Form>(EMPTY);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [checking, setChecking] = useState(true);
  const [email, setEmail] = useState<string | null>(null);

  useEffect(() => {
    const check = async () => {
      try {
        const res = await fetch('/api/me');
        if (res.ok) {
          const me = await res.json();
          window.location.href = me.role === 'coach' ? '/coach/dashboard' : '/dashboard';
          return;
        }
        const data = await res.json().catch(() => ({}));
        const detail = data?.detail;
        if (detail && typeof detail === 'object' && detail.email) {
          setEmail(detail.email);
        }
      } finally {
        setChecking(false);
      }
    };
    check();
  }, []);

  const update = (field: keyof Form, value: string) => {
    setForm((prev) => ({ ...prev, [field]: value }));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    const required: Array<keyof Form> = [
      'full_name', 'phone_number', 'age', 'weight_kg', 'height_cm',
      'gender', 'training_experience_months', 'days_per_week',
    ];
    const missing = required.find((field) => !String(form[field]).trim());
    if (missing) {
      toast.error('كمّل كل البيانات المطلوبة.');
      return;
    }

    setIsSubmitting(true);
    try {
      const res = await fetch('/api/auth/profile', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          full_name: form.full_name.trim(),
          phone_number: form.phone_number.trim(),
          age: Number(form.age),
          weight_kg: Number(form.weight_kg),
          height_cm: Number(form.height_cm),
          gender: form.gender,
          goal: form.goal,
          activity_level: form.activity_level,
          training_experience_months: Number(form.training_experience_months),
          days_per_week: Number(form.days_per_week),
          role: form.role,
          coach_invite_code: form.coach_invite_code.trim() || null,
        }),
      });

      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        toast.error(data.error || 'تعذر حفظ البيانات. جرب تاني.');
        return;
      }

      toast.success('تم حفظ بياناتك. جاري فتح لوحتك...');
      window.location.href = (data.role || form.role) === 'coach' ? '/coach/dashboard' : '/dashboard';
    } catch {
      toast.error('خطأ في الاتصال. جرب تاني.');
    } finally {
      setIsSubmitting(false);
    }
  };

  if (checking) {
    return (
      <div className="apx" dir="rtl" lang="ar" style={{ display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
        <p className="apx-sub">جاري التحميل...</p>
      </div>
    );
  }

  return (
    <div className="apx" dir="rtl" lang="ar">
      <div className="apx-wrap">
        <div className="apx-brand">
          <span className="apx-brand-dot" />
          أبيكس فيت
        </div>

        <h1 className="apx-h1">كمّل بياناتك</h1>
        <p className="apx-sub">
          {email ? `حسابك ${email} اتأكد. ` : ''}
          محتاجين البيانات دي عشان نحسب سعراتك وخطتك.
        </p>

        <form onSubmit={handleSubmit} style={{ marginTop: 16, display: 'flex', flexDirection: 'column', gap: 12 }}>
          <div className="apx-card">
            <div className="apx-grid2">
              <div>
                <label className={labelClass}>الاسم بالكامل</label>
                <input className={inputClass} id="full_name" value={form.full_name} onChange={(e) => update('full_name', e.target.value)} required />
              </div>
              <div>
                <label className={labelClass}>رقم الموبايل / واتساب</label>
                <input className={inputClass} id="phone_number" value={form.phone_number} onChange={(e) => update('phone_number', e.target.value)} placeholder="01XXXXXXXXX" required />
              </div>
              <div>
                <label className={labelClass}>العمر</label>
                <input type="number" min={13} max={90} className={inputClass} id="age" value={form.age} onChange={(e) => update('age', e.target.value)} required />
              </div>
              <div>
                <label className={labelClass}>الوزن (كجم)</label>
                <input type="number" step="0.1" className={inputClass} id="weight_kg" value={form.weight_kg} onChange={(e) => update('weight_kg', e.target.value)} required />
              </div>
              <div>
                <label className={labelClass}>الطول (سم)</label>
                <input type="number" step="0.1" className={inputClass} id="height_cm" value={form.height_cm} onChange={(e) => update('height_cm', e.target.value)} required />
              </div>
              <div>
                <label className={labelClass}>النوع</label>
                <select className={inputClass} id="gender" value={form.gender} onChange={(e) => update('gender', e.target.value)} required>
                  <option value="">اختر</option>
                  <option value="male">ذكر</option>
                  <option value="female">أنثى</option>
                </select>
              </div>
              <div>
                <label className={labelClass}>الهدف</label>
                <select className={inputClass} id="goal" value={form.goal} onChange={(e) => update('goal', e.target.value)}>
                  <option value="lose_fat">تنشيف وخسارة دهون</option>
                  <option value="gain_muscle">تضخيم وبناء عضلات</option>
                  <option value="maintain">ثبات وتحسين اللياقة</option>
                </select>
              </div>
              <div>
                <label className={labelClass}>مستوى النشاط</label>
                <select className={inputClass} id="activity_level" value={form.activity_level} onChange={(e) => update('activity_level', e.target.value)}>
                  <option value="sedentary">خامل</option>
                  <option value="light">نشاط خفيف</option>
                  <option value="moderate">نشاط متوسط</option>
                  <option value="active">نشاط عالي</option>
                  <option value="extreme">نشاط فائق</option>
                </select>
              </div>
              <div>
                <label className={labelClass}>خبرة التدريب (شهور)</label>
                <input type="number" min={0} className={inputClass} id="training_experience_months" value={form.training_experience_months} onChange={(e) => update('training_experience_months', e.target.value)} required />
              </div>
              <div>
                <label className={labelClass}>أيام التمرين في الأسبوع</label>
                <input type="number" min={1} max={7} className={inputClass} id="days_per_week" value={form.days_per_week} onChange={(e) => update('days_per_week', e.target.value)} required />
              </div>
            </div>
          </div>

          <div className="apx-card">
            <label className={labelClass}>نوع الحساب</label>
            <div className="apx-seg">
              <button type="button" data-on={form.role === 'client' ? '1' : '0'} onClick={() => update('role', 'client')}>
                متدرب
              </button>
              <button type="button" data-on={form.role === 'coach' ? '1' : '0'} onClick={() => update('role', 'coach')}>
                كوتش
              </button>
            </div>
            {form.role === 'client' && (
              <div style={{ marginTop: 12 }}>
                <label className={labelClass}>كود دعوة الكوتش (اختياري)</label>
                <input className={inputClass} id="coach_invite_code" value={form.coach_invite_code} onChange={(e) => update('coach_invite_code', e.target.value)} placeholder="COACH-XXXXXXXX" />
              </div>
            )}
          </div>

          <button type="submit" id="onboarding-submit" disabled={isSubmitting} className="apx-btn">
            {isSubmitting ? 'جاري الحفظ...' : 'احفظ وابدأ'}
          </button>
        </form>
      </div>
    </div>
  );
}
