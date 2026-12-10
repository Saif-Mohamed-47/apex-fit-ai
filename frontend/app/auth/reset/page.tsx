'use client';

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { toast } from 'react-hot-toast';
import '@/app/dashboard/dashboard.css';
import { getSupabase, isSupabaseConfigured } from '@/lib/supabase';
import { errorMessage } from '@/lib/errors';
import ApexMark from '@/components/ApexMark';

/** Sets a new password from the recovery link Supabase emails the user. */
export default function ResetPasswordPage() {
  const router = useRouter();
  const [ready, setReady] = useState(false);
  const [hasSession, setHasSession] = useState(false);
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    let cancelled = false;

    const check = async () => {
      if (!isSupabaseConfigured()) {
        if (!cancelled) setReady(true);
        return;
      }

      const supabase = getSupabase();
      let session = (await supabase.auth.getSession()).data.session;
      for (let i = 0; i < 10 && !session; i += 1) {
        await new Promise((resolve) => setTimeout(resolve, 400));
        session = (await supabase.auth.getSession()).data.session;
      }
      if (cancelled) return;
      setHasSession(Boolean(session));
      setReady(true);
    };

    check().catch(() => {
      if (!cancelled) setReady(true);
    });

    return () => {
      cancelled = true;
    };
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
        toast.error(error.message || 'معرفناش نغيّر كلمة المرور.');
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

      toast.success('اتغيّرت كلمة المرور. بندخّلك...');
      router.replace('/dashboard');
    } catch (err) {
      toast.error(errorMessage(err, 'خطأ في الاتصال. جرب تاني.'));
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="apx" dir="rtl" lang="ar">
      <div className="apx-wrap" style={{ paddingTop: 40, paddingBottom: 40 }}>
        <div className="apx-brand">
          <ApexMark size={22} />
          أبيكس فيت
        </div>

        <div className="apx-card" style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
          <div>
            <h1 className="apx-h2">كلمة مرور جديدة</h1>
            <p className="apx-sub">اختار كلمة مرور قوية لحسابك.</p>
          </div>

          {!ready && <p className="apx-sub">بنتحقق من الرابط...</p>}

          {ready && !hasSession && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
              <div className="apx-note">الرابط ده انتهت صلاحيته أو مش صالح. اطلب رابط استرجاع جديد من صفحة الدخول.</div>
              <a href="/auth" className="apx-btn" style={{ textAlign: 'center', textDecoration: 'none' }}>
                رجوع لصفحة الدخول
              </a>
            </div>
          )}

          {ready && hasSession && (
            <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
              <div>
                <label className="apx-label">كلمة المرور الجديدة</label>
                <input
                  type="password"
                  required
                  minLength={8}
                  className="apx-input"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                />
              </div>
              <div>
                <label className="apx-label">تأكيد كلمة المرور</label>
                <input
                  type="password"
                  required
                  minLength={8}
                  className="apx-input"
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                  placeholder="••••••••"
                />
              </div>
              <button type="submit" disabled={isSubmitting} className="apx-btn">
                {isSubmitting ? 'بنحفظ...' : 'احفظ كلمة المرور'}
              </button>
            </form>
          )}
        </div>
      </div>
    </div>
  );
}
