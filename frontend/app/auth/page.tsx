'use client';

import { useState, useEffect } from 'react';
import { toast } from 'react-hot-toast';
import '@/app/dashboard/dashboard.css';
import { getSupabase, isSupabaseConfigured } from '@/lib/supabase';
import { errorMessage } from '@/lib/errors';
import ApexMark from '@/components/ApexMark';

type Mode = 'login' | 'signup' | 'forgot' | 'check_email' | 'reset_sent';

// Defined once at module scope: a component built inside the render is a new
// component type on every render, which remounts it and drops its state.
const Check = () => (
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" className="w-4 h-4 shrink-0 mt-0.5 text-[#F0531B]">
    <path d="m5 12.5 4.5 4.5L19 7" />
  </svg>
);

export default function AuthPage() {
  const [mode, setMode] = useState<Mode>('login');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  // Chosen before the account exists, and carried into onboarding: a coach
  // should not have to sign up as a trainee and ask to be converted.
  const [accountType, setAccountType] = useState<'client' | 'coach'>('client');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [pendingEmail, setPendingEmail] = useState('');
  const [notice, setNotice] = useState<string | null>(null);

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const wantsSignup = params.get('mode') === 'signup';
    const justConfirmed = params.get('confirmed') === '1';
    if (!wantsSignup && !justConfirmed) return;

    // Deferred so the first paint matches what the server rendered.
    queueMicrotask(() => {
      if (wantsSignup) setMode('signup');
      if (justConfirmed) setNotice('تم تأكيد بريدك. سجّل الدخول عشان تكمّل بياناتك.');
    });
  }, []);

  /** Stores the Supabase session in httpOnly cookies and picks the next screen. */
  const establishSession = async (accessToken: string, refreshToken?: string | null) => {
    const res = await fetch('/api/auth/session', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ access_token: accessToken, refresh_token: refreshToken }),
    });

    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      throw new Error(data.error || 'معرفناش نبدأ الجلسة. جرّب تاني.');
    }
    return data as { profile_complete: boolean; role: string; is_admin?: boolean };
  };

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsSubmitting(true);
    try {
      const supabase = getSupabase();
      const { data, error } = await supabase.auth.signInWithPassword({ email, password });

      if (error || !data.session) {
        if (error?.message?.includes('Invalid login credentials')) {
          // Supabase gives the same answer for an address it has never seen and
          // for a wrong password. One lookup tells them apart, so the screen can
          // say which one it is instead of guessing.
          let registered = true;
          try {
            const lookup = await fetch(`/api/auth/email-exists?email=${encodeURIComponent(email)}`);
            const found = await lookup.json().catch(() => ({}));
            if (typeof found?.registered === 'boolean') registered = found.registered;
          } catch {
            // A failed lookup keeps the neutral wording below.
          }
          if (!registered) {
            toast.error('الإيميل ده مش متسجل عندنا. اعمل حساب جديد من تحت.');
            setMode('signup');
          } else {
            toast.error('كلمة المرور غلط. جرّب تاني أو استرجعها من "نسيت كلمة المرور".');
          }
          return;
        }
        if (error?.message?.includes('Email not confirmed')) {
          toast.error('لازم تأكد بريدك الأول. شوف الإيميل اللي وصلك.');
          setPendingEmail(email);
          setMode('check_email');
          return;
        }
        toast.error(error?.message || 'معرفناش نسجّل دخولك.');
        return;
      }

      const session = await establishSession(data.session.access_token, data.session.refresh_token);
      toast.success('أهلاً بيك تاني!');
      if (!session.profile_complete) {
        window.location.href = '/onboarding';
      } else {
        window.location.href = session.is_admin
          ? '/admin'
          : session.role === 'coach'
            ? '/coach/dashboard'
            : '/dashboard';
      }
    } catch (err) {
      toast.error(errorMessage(err, 'خطأ في الاتصال. جرب تاني.'));
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleSignup = async (e: React.FormEvent) => {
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
      const { data, error } = await supabase.auth.signUp({
        email,
        password,
        options: {
          emailRedirectTo: `${window.location.origin}/auth/callback`,
        },
      });

      if (error) {
        const message = error.message?.includes('already registered')
          ? 'البريد ده مسجل بالفعل. جرب تسجل الدخول.'
          : error.message || 'معرفناش نعمل الحساب.';
        toast.error(message);
        return;
      }

      if (data.session) {
        const session = await establishSession(data.session.access_token, data.session.refresh_token);
        if (session.profile_complete) {
          window.location.href = session.is_admin
          ? '/admin'
          : session.role === 'coach'
            ? '/coach/dashboard'
            : '/dashboard';
        } else {
          window.location.href = accountType === 'coach' ? '/onboarding?role=coach' : '/onboarding';
        }
        return;
      }

      setPendingEmail(email);
      setMode('check_email');
      toast.success('بعتنالك إيميل تأكيد.');
    } catch (err) {
      toast.error(errorMessage(err, 'خطأ في الاتصال. جرب تاني.'));
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleForgot = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsSubmitting(true);
    try {
      const supabase = getSupabase();
      const { error } = await supabase.auth.resetPasswordForEmail(email, {
        redirectTo: `${window.location.origin}/auth/reset`,
      });
      if (error) {
        toast.error(error.message || 'معرفناش نبعت رابط الاسترجاع.');
        return;
      }
      setPendingEmail(email);
      setMode('reset_sent');
    } catch (err) {
      toast.error(errorMessage(err, 'خطأ في الاتصال. جرب تاني.'));
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleResendConfirmation = async () => {
    setIsSubmitting(true);
    try {
      const supabase = getSupabase();
      const { error } = await supabase.auth.resend({
        type: 'signup',
        email: pendingEmail,
        options: { emailRedirectTo: `${window.location.origin}/auth/callback` },
      });
      if (error) {
        toast.error(error.message || 'معرفناش نبعت الإيميل تاني.');
        return;
      }
      toast.success('بعتنا الإيميل تاني.');
    } finally {
      setIsSubmitting(false);
    }
  };

  const primaryButton = 'apx-btn';

  return (
    <div className="apx" dir="rtl" lang="ar">
      <div className="apx-wrap apx-wrap-auth">
        <div className="apx-brand">
          <ApexMark size={22} />
          أبيكس فيت
        </div>

        <div className="apx-authgrid">
          <div className="apx-authhero apx-authpanel">
            <h2>
              تمرينك، أكلك،
              <br />
              ومتابعة الكوتش في مكان واحد.
            </h2>
            <p>خطة تتظبط على وزنك وأرقامك، وتقرير أسبوعي بيوصل للكوتش.</p>
            <ul>
              <li>
                <Check />
                خطة تمرين وأوزان بتتدرج معاك
              </li>
              <li>
                <Check />
                سعرات وماكروز محسوبة على بياناتك
              </li>
              <li>
                <Check />
                تقرير أسبوعي للكوتش: وزن، نوم، وطاقة
              </li>
            </ul>
          </div>

          <div className="apx-authform">
            {!isSupabaseConfigured() && (
              <div className="apx-err" style={{ marginBottom: 12 }}>
                إعدادات الدخول ناقصة على السيرفر. الشاشة دي مش هتشتغل غير لما تتظبط.
              </div>
            )}

            {notice && (
              <div className="apx-note" style={{ marginBottom: 12 }}>
                {notice}
              </div>
            )}

            {(mode === 'login' || mode === 'signup') && (
              <div className="apx-seg" style={{ marginBottom: 16 }}>
                <button type="button" data-on={mode === 'login' ? '1' : '0'} onClick={() => setMode('login')}>
                  دخول
                </button>
                <button type="button" id="tab-signup" data-on={mode === 'signup' ? '1' : '0'} onClick={() => setMode('signup')}>
                  حساب جديد
                </button>
              </div>
            )}

            {mode === 'login' && (
              <form onSubmit={handleLogin} className="apx-card" style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
                <div>
                  <h2 className="apx-h2">أهلاً بيك تاني</h2>
                  <p className="apx-sub">سجّل دخولك عشان تكمّل تمرينك.</p>
                </div>

                <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
                  <div>
                    <label className="apx-label">البريد الإلكتروني</label>
                    <input
                      type="email"
                      id="login-email"
                      placeholder="name@example.com"
                      required
                      className="apx-input"
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                    />
                  </div>
                  <div>
                    <label className="apx-label">كلمة المرور</label>
                    <input
                      type="password"
                      id="login-password"
                      placeholder="••••••••"
                      required
                      className="apx-input"
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                    />
                  </div>
                </div>

                <button type="submit" id="login-submit" className={primaryButton} disabled={isSubmitting}>
                  {isSubmitting ? 'بنسجّل الدخول...' : 'تسجيل الدخول'}
                </button>

                <button type="button" id="link-forgot" onClick={() => setMode('forgot')} className="apx-link" style={{ alignSelf: 'center' }}>
                  نسيت كلمة المرور؟
                </button>
              </form>
            )}

            {mode === 'signup' && (
              <form onSubmit={handleSignup} className="apx-card" style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
                <div>
                  <h2 className="apx-h2">اعمل حسابك</h2>
                  <p className="apx-sub">سجّل بإيميلك وكلمة مرور، وهتدخل على طول تكمّل بياناتك الرياضية في خطوة واحدة.</p>
                </div>

                <div>
                  <label className="apx-label">هتسجل إزاي؟</label>
                  <div className="apx-seg">
                    <button type="button" data-on={accountType === 'client' ? '1' : '0'} onClick={() => setAccountType('client')}>
                      متدرب
                    </button>
                    <button type="button" data-on={accountType === 'coach' ? '1' : '0'} onClick={() => setAccountType('coach')}>
                      كوتش
                    </button>
                  </div>
                  <p className="apx-sub" style={{ marginTop: 8 }}>
                    {accountType === 'coach'
                      ? 'حساب الكوتش بيدخلك لوحة الكابتن: متدربينك، تمارينهم وأكلهم، وملاحظاتك عليهم.'
                      : 'حساب متدرب: خطة على مقاسك، وتسجيل تمرين وأكل.'}
                  </p>
                </div>

                <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
                  <div>
                    <label className="apx-label">البريد الإلكتروني</label>
                    <input
                      type="email"
                      placeholder="name@example.com"
                      required
                      className="apx-input"
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                    />
                  </div>
                  <div>
                    <label className="apx-label">كلمة المرور (8 حروف أو أكتر)</label>
                    <input
                      type="password"
                      placeholder="••••••••"
                      required
                      minLength={8}
                      className="apx-input"
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                    />
                  </div>
                  <div>
                    <label className="apx-label">تأكيد كلمة المرور</label>
                    <input
                      type="password"
                      placeholder="••••••••"
                      required
                      minLength={8}
                      className="apx-input"
                      value={confirmPassword}
                      onChange={(e) => setConfirmPassword(e.target.value)}
                    />
                  </div>
                </div>

                <button type="submit" className={primaryButton} disabled={isSubmitting}>
                  {isSubmitting ? 'بنعمل الحساب...' : 'إنشاء الحساب'}
                </button>
              </form>
            )}

            {mode === 'forgot' && (
              <form onSubmit={handleForgot} className="apx-card" style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
                <div>
                  <h2 className="apx-h2">استرجاع كلمة المرور</h2>
                  <p className="apx-sub">اكتب بريدك وهنبعتلك رابط تغيير كلمة المرور.</p>
                </div>
                <div>
                  <label className="apx-label">البريد الإلكتروني</label>
                  <input
                    type="email"
                    placeholder="name@example.com"
                    required
                    className="apx-input"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                  />
                </div>
                <button type="submit" className={primaryButton} disabled={isSubmitting}>
                  {isSubmitting ? 'بنبعت...' : 'ابعتلي رابط الاسترجاع'}
                </button>
                <button type="button" onClick={() => setMode('login')} className="apx-link" style={{ alignSelf: 'center' }}>
                  رجوع لتسجيل الدخول
                </button>
              </form>
            )}

            {mode === 'check_email' && (
              <div className="apx-card" style={{ display: 'flex', flexDirection: 'column', gap: 16, textAlign: 'center' }}>
                <div style={{ display: 'flex', justifyContent: 'center' }}>
                  <div style={{ width: 56, height: 56, borderRadius: 18, background: '#FFF0E9', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                    <svg viewBox="0 0 24 24" fill="none" stroke="#F0531B" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" className="w-7 h-7">
                      <rect x="3" y="5.5" width="18" height="13" rx="3" />
                      <path d="m4.5 8 7.5 5 7.5-5" />
                    </svg>
                  </div>
                </div>
                <div>
                  <h2 className="apx-h2">أكّد بريدك</h2>
                  <p className="apx-sub">
                    بعتنالك رابط تأكيد على <b style={{ color: '#131316' }}>{pendingEmail}</b>. افتح الرابط عشان نفعّل حسابك، وبعدها سجّل الدخول وكمّل بياناتك.
                  </p>
                </div>
                <button type="button" onClick={handleResendConfirmation} disabled={isSubmitting} className="apx-btn apx-btn-ghost">
                  {isSubmitting ? 'بنبعت...' : 'مفيش إيميل؟ ابعت تاني'}
                </button>
                <button type="button" onClick={() => setMode('login')} className="apx-link" style={{ alignSelf: 'center' }}>
                  رجوع لتسجيل الدخول
                </button>
              </div>
            )}

            {mode === 'reset_sent' && (
              <div className="apx-card" style={{ display: 'flex', flexDirection: 'column', gap: 16, textAlign: 'center' }}>
                <div style={{ display: 'flex', justifyContent: 'center' }}>
                  <div style={{ width: 56, height: 56, borderRadius: 18, background: '#FFF0E9', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                    <svg viewBox="0 0 24 24" fill="none" stroke="#F0531B" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" className="w-7 h-7">
                      <circle cx="9" cy="9" r="4" />
                      <path d="m12.2 12.2 7.3 7.3M17 17l2-2M14.5 14.5l2-2" />
                    </svg>
                  </div>
                </div>
                <div>
                  <h2 className="apx-h2">شوف بريدك</h2>
                  <p className="apx-sub">
                    لو <b style={{ color: '#131316' }}>{pendingEmail}</b> مسجل عندنا، هيوصلك رابط تغيير كلمة المرور في خلال دقايق.
                  </p>
                </div>
                <button type="button" onClick={() => setMode('login')} className="apx-link" style={{ alignSelf: 'center' }}>
                  رجوع لتسجيل الدخول
                </button>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
