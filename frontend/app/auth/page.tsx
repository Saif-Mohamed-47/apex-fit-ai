'use client';

import { useState, useEffect } from 'react';
import Image from 'next/image';
import { toast } from 'react-hot-toast';
import ApexLogo from '@/components/ApexLogo';
import { getSupabase, isSupabaseConfigured } from '@/lib/supabase';
import { errorMessage } from '@/lib/errors';

type Mode = 'login' | 'signup' | 'forgot' | 'check_email' | 'reset_sent';

export default function AuthPage() {
  const [mode, setMode] = useState<Mode>('login');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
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
      throw new Error(data.error || 'تعذر بدء الجلسة. جرب تاني.');
    }
    return data as { profile_complete: boolean; role: string };
  };

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsSubmitting(true);
    try {
      const supabase = getSupabase();
      const { data, error } = await supabase.auth.signInWithPassword({ email, password });

      if (error || !data.session) {
        const message = error?.message?.includes('Invalid login credentials')
          ? 'البريد أو كلمة المرور غير صحيحة.'
          : error?.message?.includes('Email not confirmed')
            ? 'لازم تأكد بريدك الأول. شوف الإيميل اللي وصلك.'
            : error?.message || 'تعذر تسجيل الدخول.';
        toast.error(message);
        if (error?.message?.includes('Email not confirmed')) {
          setPendingEmail(email);
          setMode('check_email');
        }
        return;
      }

      const session = await establishSession(data.session.access_token, data.session.refresh_token);
      toast.success('أهلاً بيك تاني!');
      if (!session.profile_complete) {
        window.location.href = '/onboarding';
      } else {
        window.location.href = session.role === 'coach' ? '/coach/dashboard' : '/dashboard';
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
          : error.message || 'تعذر إنشاء الحساب.';
        toast.error(message);
        return;
      }

      if (data.session) {
        const session = await establishSession(data.session.access_token, data.session.refresh_token);
        window.location.href = session.profile_complete ? '/dashboard' : '/onboarding';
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
        toast.error(error.message || 'تعذر إرسال رابط الاسترجاع.');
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
        toast.error(error.message || 'تعذر إعادة إرسال الإيميل.');
        return;
      }
      toast.success('بعتنا الإيميل تاني.');
    } finally {
      setIsSubmitting(false);
    }
  };

  const inputClass =
    'w-full bg-[#141619] border border-white/10 text-white rounded-xl p-3.5 focus:border-blue-500 focus:ring-2 focus:ring-blue-500/20 outline-none transition-all text-sm';
  const primaryButton =
    'w-full py-4 bg-gradient-to-r from-blue-600 via-indigo-600 to-blue-500 hover:from-blue-500 hover:to-indigo-500 text-white font-bold rounded-xl text-base transition-all duration-300 shadow-[0_0_25px_rgba(59,130,246,0.4)] mt-2 disabled:opacity-50';

  return (
    <div className="relative min-h-screen text-white flex items-center justify-center p-4 md:p-8 font-sans overflow-hidden bg-[#0A0B0D]">
      <Image
        src="/images/auth_hero_gym.jpg"
        alt="Full Page Gym Background"
        fill
        priority
        sizes="100vw"
        className="object-cover opacity-35 transform scale-105"
      />
      <div className="absolute inset-0 bg-gradient-to-tr from-[#0A0B0D] via-[#0A0B0D]/85 to-[#0A0B0D]/75 backdrop-blur-md"></div>
      <div className="absolute top-1/4 -left-20 w-96 h-96 bg-blue-600/25 rounded-full blur-[140px] pointer-events-none"></div>
      <div className="absolute bottom-1/4 -right-20 w-96 h-96 bg-indigo-600/25 rounded-full blur-[140px] pointer-events-none"></div>

      <div className="relative z-10 max-w-6xl w-full grid grid-cols-1 lg:grid-cols-12 bg-[#141619]/85 border border-white/15 rounded-3xl overflow-hidden shadow-[0_0_60px_rgba(0,0,0,0.9)] backdrop-blur-2xl">
        <div className="lg:col-span-6 relative p-8 md:p-12 flex flex-col justify-between overflow-hidden min-h-[450px] lg:min-h-[650px] border-b lg:border-b-0 lg:border-r border-white/10">
          <Image
            src="/images/auth_hero_gym.jpg"
            alt="Gym Aesthetic"
            fill
            sizes="(max-width: 1024px) 100vw, 50vw"
            className="object-cover opacity-50 transform scale-105 hover:scale-100 transition-transform duration-1000"
          />
          <div className="absolute inset-0 bg-gradient-to-t from-[#0A0B0D] via-[#0A0B0D]/70 to-transparent"></div>

          <div className="relative z-10">
            <ApexLogo size="md" />
          </div>

          <div className="relative z-10 space-y-4 my-auto py-8">
            <span className="inline-block px-3 py-1 bg-blue-500/20 text-blue-300 border border-blue-500/30 rounded-full text-xs font-bold uppercase tracking-wider">
              AI Coach & Coach Portal
            </span>
            <h1 className="text-3xl md:text-5xl font-black leading-tight tracking-tight">
              Transform Your Fitness <br />
              <span className="bg-gradient-to-r from-blue-400 via-indigo-300 to-emerald-400 bg-clip-text text-transparent">
                With Precision AI.
              </span>
            </h1>
            <p className="text-gray-300 text-sm md:text-base leading-relaxed max-w-md">
              Adaptive progressive overload tracking, real-time macro calculations, and direct coach portal integration.
            </p>
            <div className="space-y-2.5 pt-4">
              <div className="flex items-center gap-3 text-xs font-semibold text-gray-200">
                <span className="w-5 h-5 rounded-full bg-emerald-500/20 text-emerald-400 flex items-center justify-center border border-emerald-500/30 text-[10px]">✓</span>
                Adaptive Weight Increments (+1.0kg Isolation / +2.5kg Compound)
              </div>
              <div className="flex items-center gap-3 text-xs font-semibold text-gray-200">
                <span className="w-5 h-5 rounded-full bg-blue-500/20 text-blue-400 flex items-center justify-center border border-blue-500/30 text-[10px]">✓</span>
                SSE Streaming Coach Chat & Weekly Check-ins
              </div>
              <div className="flex items-center gap-3 text-xs font-semibold text-gray-200">
                <span className="w-5 h-5 rounded-full bg-indigo-500/20 text-indigo-400 flex items-center justify-center border border-indigo-500/30 text-[10px]">✓</span>
                Dual-Role Access for Trainees & Head Coaches
              </div>
            </div>
          </div>

          <div className="relative z-10 pt-6 border-t border-white/10 flex items-center justify-between text-xs text-gray-400">
            <span>🚀 100% Free Local AI Engine</span>
            <span className="font-mono text-emerald-400">● Live Backend Ready</span>
          </div>
        </div>

        <div className="lg:col-span-6 p-8 md:p-12 flex flex-col justify-center bg-[#0A0B0D]/90 border-t lg:border-t-0 lg:border-l border-white/10 relative">
          <div className="max-w-md w-full mx-auto space-y-6">
            {!isSupabaseConfigured() && (
              <div className="bg-red-950/40 border border-red-500/40 rounded-xl p-3 text-xs text-red-200 leading-relaxed">
                إعدادات الدخول ناقصة على السيرفر (NEXT_PUBLIC_SUPABASE_URL / NEXT_PUBLIC_SUPABASE_ANON_KEY). الشاشة دي مش هتشتغل غير لما يتظبطوا.
              </div>
            )}

            {notice && (
              <div className="bg-emerald-950/30 border border-emerald-500/40 rounded-xl p-3 text-xs text-emerald-200">
                {notice}
              </div>
            )}

            {(mode === 'login' || mode === 'signup') && (
              <div className="flex p-1 bg-[#141619] border border-white/10 rounded-2xl">
                <button
                  className={`flex-1 py-3 text-center rounded-xl font-bold text-sm transition-all duration-300 ${
                    mode === 'login'
                      ? 'bg-gradient-to-r from-blue-600 to-indigo-600 text-white shadow-[0_0_20px_rgba(59,130,246,0.4)]'
                      : 'text-gray-400 hover:text-white'
                  }`}
                  onClick={() => setMode('login')}
                  type="button"
                >
                  Sign In
                </button>
                <button
                  className={`flex-1 py-3 text-center rounded-xl font-bold text-sm transition-all duration-300 ${
                    mode === 'signup'
                      ? 'bg-gradient-to-r from-blue-600 to-indigo-600 text-white shadow-[0_0_20px_rgba(59,130,246,0.4)]'
                      : 'text-gray-400 hover:text-white'
                  }`}
                  onClick={() => setMode('signup')}
                  id="tab-signup"
                  type="button"
                >
                  Create Account
                </button>
              </div>
            )}

            {mode === 'login' && (
              <form onSubmit={handleLogin} className="flex flex-col gap-5">
                <div>
                  <h3 className="text-2xl font-black text-white">Welcome Back</h3>
                  <p className="text-xs text-gray-400 mt-1">سجّل دخولك عشان تكمّل تمرينك</p>
                </div>

                <div className="space-y-4">
                  <div>
                    <label className="block text-xs font-bold text-gray-300 uppercase tracking-wider mb-1.5">Email Address</label>
                    <input
                      type="email"
                      id="login-email"
                      placeholder="name@example.com"
                      required
                      className={inputClass}
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-bold text-gray-300 uppercase tracking-wider mb-1.5">Password</label>
                    <input
                      type="password"
                      id="login-password"
                      placeholder="••••••••"
                      required
                      className={inputClass}
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                    />
                  </div>
                </div>

                <button type="submit" id="login-submit" className={primaryButton} disabled={isSubmitting}>
                  {isSubmitting ? 'Signing In...' : 'Sign In To Account →'}
                </button>

                <button
                  type="button"
                  id="link-forgot"
                  onClick={() => setMode('forgot')}
                  className="text-xs text-blue-400 hover:text-blue-300 underline self-center"
                >
                  نسيت كلمة المرور؟
                </button>
              </form>
            )}

            {mode === 'signup' && (
              <form onSubmit={handleSignup} className="flex flex-col gap-5">
                <div>
                  <h3 className="text-2xl font-black text-white">Create Account</h3>
                  <p className="text-xs text-gray-400 mt-1">
                    هنبعتلك إيميل تأكيد، وبعدها تكمّل بياناتك الرياضية في خطوة واحدة.
                  </p>
                </div>

                <div className="space-y-4">
                  <div>
                    <label className="block text-xs font-bold text-gray-300 uppercase tracking-wider mb-1.5">Email Address</label>
                    <input
                      type="email"
                      placeholder="name@example.com"
                      required
                      className={inputClass}
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-bold text-gray-300 uppercase tracking-wider mb-1.5">Password (8+ chars)</label>
                    <input
                      type="password"
                      placeholder="••••••••"
                      required
                      minLength={8}
                      className={inputClass}
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-bold text-gray-300 uppercase tracking-wider mb-1.5">Confirm Password</label>
                    <input
                      type="password"
                      placeholder="••••••••"
                      required
                      minLength={8}
                      className={inputClass}
                      value={confirmPassword}
                      onChange={(e) => setConfirmPassword(e.target.value)}
                    />
                  </div>
                </div>

                <button type="submit" className={primaryButton} disabled={isSubmitting}>
                  {isSubmitting ? 'Creating Account...' : 'Create My Account →'}
                </button>
              </form>
            )}

            {mode === 'forgot' && (
              <form onSubmit={handleForgot} className="flex flex-col gap-5">
                <div>
                  <h3 className="text-2xl font-black text-white">استرجاع كلمة المرور</h3>
                  <p className="text-xs text-gray-400 mt-1">اكتب بريدك وهنبعتلك رابط تغيير كلمة المرور.</p>
                </div>
                <div>
                  <label className="block text-xs font-bold text-gray-300 uppercase tracking-wider mb-1.5">Email Address</label>
                  <input
                    type="email"
                    placeholder="name@example.com"
                    required
                    className={inputClass}
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                  />
                </div>
                <button type="submit" className={primaryButton} disabled={isSubmitting}>
                  {isSubmitting ? 'Sending...' : 'ابعتلي رابط الاسترجاع →'}
                </button>
                <button
                  type="button"
                  onClick={() => setMode('login')}
                  className="text-xs text-gray-400 hover:text-white underline self-center"
                >
                  رجوع لتسجيل الدخول
                </button>
              </form>
            )}

            {mode === 'check_email' && (
              <div className="flex flex-col gap-5 text-center">
                <div className="text-5xl">📬</div>
                <div className="space-y-2">
                  <h3 className="text-2xl font-black text-white">أكّد بريدك</h3>
                  <p className="text-xs text-gray-400 leading-relaxed">
                    بعتنالك رابط تأكيد على <span className="text-white font-bold">{pendingEmail}</span>. افتح الرابط عشان نفعّل حسابك، وبعدها سجّل الدخول وكمّل بياناتك.
                  </p>
                </div>
                <button
                  type="button"
                  onClick={handleResendConfirmation}
                  disabled={isSubmitting}
                  className="w-full py-3 bg-white/10 hover:bg-white/20 text-white font-bold rounded-xl text-xs transition-all disabled:opacity-50"
                >
                  {isSubmitting ? 'جاري الإرسال...' : 'مفيش إيميل؟ ابعت تاني'}
                </button>
                <button
                  type="button"
                  onClick={() => setMode('login')}
                  className="text-xs text-blue-400 hover:text-blue-300 underline"
                >
                  رجوع لتسجيل الدخول
                </button>
              </div>
            )}

            {mode === 'reset_sent' && (
              <div className="flex flex-col gap-5 text-center">
                <div className="text-5xl">🔑</div>
                <div className="space-y-2">
                  <h3 className="text-2xl font-black text-white">شوف بريدك</h3>
                  <p className="text-xs text-gray-400 leading-relaxed">
                    لو <span className="text-white font-bold">{pendingEmail}</span> مسجل عندنا، هيوصلك رابط تغيير كلمة المرور خلال دقائق.
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => setMode('login')}
                  className="text-xs text-blue-400 hover:text-blue-300 underline"
                >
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
