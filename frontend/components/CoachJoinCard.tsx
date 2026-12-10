'use client';
import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { toast } from 'react-hot-toast';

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
  const router = useRouter();

  if (coachId) return null;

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
        toast.error(data.detail || 'مش قادرين نضيفك للمدرب دلوقتي.');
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
