'use client';

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { toast } from 'react-hot-toast';
import { getSupabase, isSupabaseConfigured } from '@/lib/supabase';
import { errorMessage } from '@/lib/errors';

/** Sets a new password from the recovery link Supabase emails the user. */
export default function ResetPasswordPage() {
  const router = useRouter();
  const [ready, setReady] = useState(false);
  const [hasSession, setHasSession] = useState(false);
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    if (!isSupabaseConfigured()) return;

    const check = async () => {
      const supabase = getSupabase();
      let session = (await supabase.auth.getSession()).data.session;
      for (let i = 0; i < 10 && !session; i += 1) {
        await new Promise((resolve) => setTimeout(resolve, 400));
        session = (await supabase.auth.getSession()).data.session;
      }
      setHasSession(Boolean(session));
      setReady(true);
    };

    check().catch(() => setReady(true));
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (password.length < 8) {
      toast.error('كلمة المرور لازم 8 حروف أو أكتر.');
      return;
    }
    if (password !== confirmPassword) {
      toast.error('كلمتا المرور مش متطابقتين.');
      return;
    }

    setIsSubmitting(true);
    try {
      const supabase = getSupabase();
      const { error } = await supabase.auth.updateUser({ password });
      if (error) {
        toast.error(error.message || 'تعذر تغيير كلمة المرور.');
        return;
      }

      const { data } = await supabase.auth.getSession();
      if (data.session) {
        await fetch('/api/auth/session', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            access_token: data.session.access_token,
            refresh_token: data.session.refresh_token,
          }),
        });
      }

      toast.success('تم تغيير كلمة المرور. جاري الدخول...');
      router.replace('/dashboard');
    } catch (err) {
      toast.error(errorMessage(err, 'خطأ في الاتصال. جرب تاني.'));
    } finally {
      setIsSubmitting(false);
    }
  };

  const inputClass =
    'w-full bg-[#141619] border border-white/10 text-white rounded-xl p-3.5 focus:border-blue-500 focus:ring-2 focus:ring-blue-500/20 outline-none transition-all text-sm';

  return (
    <div className="min-h-screen bg-[#0A0B0D] text-white flex items-center justify-center p-4">
      <div className="w-full max-w-md bg-[#141619] border border-white/15 rounded-3xl p-8 space-y-6">
        <div className="space-y-1">
          <h1 className="text-2xl font-black">كلمة مرور جديدة</h1>
          <p className="text-xs text-gray-400">اختار كلمة مرور قوية لحسابك.</p>
        </div>

        {!ready && <p className="text-xs text-gray-400">جاري التحقق من الرابط...</p>}

        {ready && !hasSession && (
          <div className="space-y-4">
            <p className="text-xs text-amber-200 bg-amber-950/30 border border-amber-500/30 rounded-xl p-3 leading-relaxed">
              الرابط ده انتهت صلاحيته أو مش صالح. اطلب رابط استرجاع جديد.
            </p>
            <a
              href="/auth"
              className="block text-center w-full py-3 bg-blue-600 hover:bg-blue-500 text-white font-bold rounded-xl text-xs"
            >
              رجوع لصفحة الدخول
            </a>
          </div>
        )}

        {ready && hasSession && (
          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-xs font-bold text-gray-300 uppercase tracking-wider mb-1.5">كلمة المرور الجديدة</label>
              <input
                type="password"
                required
                minLength={8}
                className={inputClass}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
              />
            </div>
            <div>
              <label className="block text-xs font-bold text-gray-300 uppercase tracking-wider mb-1.5">تأكيد كلمة المرور</label>
              <input
                type="password"
                required
                minLength={8}
                className={inputClass}
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                placeholder="••••••••"
              />
            </div>
            <button
              type="submit"
              disabled={isSubmitting}
              className="w-full py-3.5 bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 text-white font-bold rounded-xl text-sm disabled:opacity-50"
            >
              {isSubmitting ? 'جاري الحفظ...' : 'احفظ كلمة المرور'}
            </button>
          </form>
        )}
      </div>
    </div>
  );
}
