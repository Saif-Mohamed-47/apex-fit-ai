'use client';

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import '@/app/dashboard/dashboard.css';
import { getSupabase, isSupabaseConfigured } from '@/lib/supabase';

/**
 * Landing page for the Supabase confirmation link.
 *
 * supabase-js reads the session out of the URL hash (implicit flow), we trade it
 * for httpOnly cookies, then send the user to onboarding or their dashboard.
 */
export default function AuthCallbackPage() {
  const router = useRouter();
  const [message, setMessage] = useState(() =>
    isSupabaseConfigured() ? 'جاري تأكيد حسابك...' : 'إعدادات الدخول ناقصة على السيرفر.'
  );

  useEffect(() => {
    if (!isSupabaseConfigured()) return;

    let cancelled = false;

    const run = async () => {
      const hash = window.location.hash.replace(/^#/, '');
      const hashParams = new URLSearchParams(hash);
      const hashError = hashParams.get('error_description') || hashParams.get('error');
      if (hashError) {
        if (!cancelled) setMessage('الرابط غير صالح أو انتهت صلاحيته. اطلب رابط تأكيد جديد من صفحة الدخول.');
        return;
      }

      const supabase = getSupabase();

      // detectSessionInUrl runs asynchronously; give it a moment before giving up.
      let session = (await supabase.auth.getSession()).data.session;
      for (let i = 0; i < 10 && !session; i += 1) {
        await new Promise((resolve) => setTimeout(resolve, 400));
        session = (await supabase.auth.getSession()).data.session;
      }

      if (!session) {
        if (!cancelled) setMessage('مفيش جلسة صالحة في الرابط. جرّب تسجل الدخول.');
        return;
      }

      const res = await fetch('/api/auth/session', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          access_token: session.access_token,
          refresh_token: session.refresh_token,
        }),
      });

      if (!res.ok) {
        if (!cancelled) setMessage('تعذر بدء الجلسة. جرّب تسجل الدخول.');
        return;
      }

      const data = await res.json();
      if (cancelled) return;

      if (!data.profile_complete) {
        router.replace('/onboarding');
      } else {
        router.replace(data.role === 'coach' ? '/coach/dashboard' : '/dashboard');
      }
    };

    run().catch(() => setMessage('حصل خطأ غير متوقع. جرّب تسجل الدخول تاني.'));

    return () => {
      cancelled = true;
    };
  }, [router]);

  return (
    <div className="apx" dir="rtl" lang="ar">
      <div className="min-h-screen flex flex-col items-center justify-center gap-4 p-6">
        <span className="w-10 h-10 rounded-full border-2 border-[#E9E9EB] border-t-[#F0531B] animate-spin" />
        <p className="text-sm text-[#131316] text-center max-w-sm leading-relaxed font-bold">{message}</p>
        <a href="/auth" className="text-xs text-[#F0531B] font-bold underline">
          صفحة الدخول
        </a>
      </div>
    </div>
  );
}
