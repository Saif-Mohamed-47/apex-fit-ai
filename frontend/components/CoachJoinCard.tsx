'use client';
import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { toast } from 'react-hot-toast';
import SubscriptionLock from '@/components/SubscriptionLock';

/**
 * The place a trainee who signed up without a coach code enters it.
 *
 * Onboarding was the only screen that accepted a code, so anyone who skipped it
 * could never join a coach. Once a coach is attached the card is gone: the
 * backend refuses a switch, and offering the field would only promise it.
 */
export default function CoachJoinCard({ coachId }: { coachId: number | null }) {
  const [code, setCode] = useState('');
  const [saving, setSaving] = useState(false);
  // Following a coach is the top plan. The card says so up front instead of
  // offering a code that the server will refuse.
  const [lock, setLock] = useState<{ message: string; planId?: string; price?: number; required?: string } | null>(null);

  useEffect(() => {
    let cancelled = false;
    fetch('/api/me/entitlements')
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        const feature = data?.features?.coach_followup;
        if (!cancelled && feature && feature.allowed === false) {
          setLock({
            message: '',
            planId: feature.plan_id,
            price: feature.price_egp,
            required: feature.required_label,
          });
        }
      })
      .catch(() => {
        // The join itself is still guarded by the server; a failed read only
        // means the lock is not shown before the attempt.
      });
    return () => {
      cancelled = true;
    };
  }, []);
  const router = useRouter();

  if (coachId) return null;

  if (lock) {
    return (
      <div className="dash-row" style={{ display: 'block' }}>
        <SubscriptionLock
          title="متابعة مدرب بشري"
          message={lock.message}
          planId={lock.planId}
          priceEgp={lock.price}
          requiredLabel={lock.required}
        />
      </div>
    );
  }

  const handleJoin = async () => {
    const clean = code.trim().toUpperCase();
    if (!clean) {
      toast.error('اكتب كود المدرب الأول.');
      return;
    }
    setSaving(true);
    try {
      const res = await fetch('/api/coach/join', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ code: clean }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        const detail = data?.detail;
        if (detail && typeof detail === 'object' && detail.code === 'subscription_required') {
          setLock({
            message: detail.message || '',
            planId: detail.plan_id,
            price: detail.price_egp,
            required: detail.required_label,
          });
          return;
        }
        toast.error(typeof detail === 'string' ? detail : 'مش قادرين نضيفك للمدرب دلوقتي.');
        return;
      }
      toast.success(data.message || 'تم، إنت مع مدربك دلوقتي.');
      setCode('');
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
        <b>كود المدرب</b>
        لو مدربك بعتلك كود، اكتبه هنا وهتلاقي نفسك في لوحته
      </div>
      <div className="mt-2 flex flex-wrap items-center gap-2">
        <input
          id="coach-join-code"
          value={code}
          onChange={(e) => setCode(e.target.value)}
          placeholder="COACH-XXXXXXXX"
          dir="ltr"
          className="border border-[#E9E9EB] bg-white px-3 py-2 rounded-xl text-[13px] font-bold text-[#131316] tracking-wider w-[190px]"
        />
        <button
          type="button"
          onClick={handleJoin}
          disabled={saving}
          className="px-4 py-2 bg-[#F0531B] hover:bg-[#d94815] disabled:opacity-60 text-white font-bold rounded-xl text-[13px] transition-colors"
        >
          {saving ? 'بنضيفك...' : 'انضم لمدربي'}
        </button>
      </div>
    </div>
  );
}
