'use client';
import { forGender } from '@/lib/gender';

import { useCallback, useEffect, useState } from 'react';
import Link from 'next/link';
import { arabicDate, shortDateAr } from '@/lib/ar';
import '@/app/dashboard/dashboard.css';
import ApexMark from '@/components/ApexMark';

type Message = {
  id: number;
  kind: string;
  status: string;
  body: string;
  reason: string;
  for_date: string | null;
  scheduled_for: string | null;
  sent_at: string | null;
  cancelled_reason: string | null;
  data: Record<string, unknown>;
  read_at?: string | null;
};

type Feed = {
  enabled: boolean;
  today: string;
  now: string;
  quiet_hours: { start_hour: number; end_hour: number };
  quiet_now: boolean;
  next_allowed_at: string;
  max_per_day: number;
  sent_today: number;
  count: number;
  unread_count?: number;
  messages: Message[];
};

const REASON_LABEL: Record<string, string> = {
  coach_sent_plan: 'الكوتش بعتلك خطة',
  meal_missing: 'مفيش أكل مسجل',
  workout_missing: 'مفيش تمرين مسجل',
  comeback: 'رجع بعد غياب',
  trainee_joined: 'متدرب جديد انضم',
};

function reasonAr(message: Message): string {
  const raw = (message.reason || '').trim();
  if (!raw) return 'تنبيه من الكوتش';
  if (REASON_LABEL[raw]) return REASON_LABEL[raw];
  // The server sends Arabic prose today; only English-looking codes are replaced.
  return /^[a-z_]+$/i.test(raw) ? 'تنبيه من الكوتش' : raw;
}

const KIND_LABEL: Record<string, string> = {
  meal_missing: 'تنبيه أكل',
  workout_missing: 'تنبيه تمرين',
  comeback: 'رجوع بعد غياب',
  coach_plan: 'خطة من الكوتش',
  trainee_joined: 'متدرب جديد',
};

function clock(iso: string | null): string {
  if (!iso) return '';
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return '';
  return new Intl.DateTimeFormat('ar-EG-u-nu-latn', {
    hour: '2-digit',
    minute: '2-digit',
  }).format(date);
}

export default function NotificationsPage() {
  const [feed, setFeed] = useState<Feed | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [readIds, setReadIds] = useState<number[]>([]);
  const [openId, setOpenId] = useState<number | null>(null);
  const [markingAll, setMarkingAll] = useState(false);
  const [needProfile, setNeedProfile] = useState(false);

  // The coach's messages are written for a person, so the reader's gender

  // decides which form they are shown in.

  const [gender, setGender] = useState('male');


  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await fetch('/api/notifications', { cache: 'no-store' });
      if (res.status === 403) {
        // A Supabase user with no profile row yet: the API says so and we point at onboarding.
        const body = await res.json().catch(() => null);
        const code = (body as { detail?: { code?: string } } | null)?.detail?.code;
        setNeedProfile(code === 'profile_required');
        setError(
          code === 'profile_required'
            ? 'حسابك لسه مش مكتمل. كمّل بياناتك الأول وترجع تلاقي رسايلك هنا.'
            : 'مش مسموح نعرض الرسايل دلوقتي.'
        );
        return;
      }
      if (res.status === 401) {
        setError('الجلسة خلصت. سجّل دخول تاني وارجع للصفحة دي.');
        return;
      }
      if (!res.ok) throw new Error('failed');
      const payload = (await res.json()) as Feed;
      if (!payload || !Array.isArray(payload.messages)) throw new Error('bad shape');
      setFeed(payload);
      setNeedProfile(false);
      setError(null);
    } catch {
      setError('مش قادرين نجيب الرسايل دلوقتي. جرّب تحدّث الصفحة.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    // Next tick: the first paint should not be interrupted by a state write.
    const timer = setTimeout(load, 0);
    fetch('/api/me')
      .then((res) => (res.ok ? res.json() : null))
      .then((me) => {
        if (me?.gender) setGender(me.gender);
      })
      .catch(() => {
        // No gender to read is not an error: the masculine form is the default.
      });
    return () => clearTimeout(timer);
  }, [load]);

  const toggle = async () => {
    if (!feed) return;
    setSaving(true);
    setError(null);
    try {
      const res = await fetch(feed.enabled ? '/api/notifications/opt-out' : '/api/notifications/opt-in', {
        method: 'POST',
      });
      const body = await res.json().catch(() => ({}));
      if (!res.ok) {
        setError(body?.detail || 'مش قادرين نغيّر الإعداد. جرّب تاني.');
        return;
      }
      await load();
    } catch {
      setError('مش قادرين نغيّر الإعداد. جرّب تاني.');
    } finally {
      setSaving(false);
    }
  };

  const messages = Array.isArray(feed?.messages) ? feed!.messages : [];
  const isRead = (message: Message) => Boolean(message.read_at) || readIds.includes(message.id);
  const unread = messages.filter((message) => !isRead(message)).length;

  // TODO(backend): the API is getting a mark-read endpoint. This is the shape we expect:
  // POST /notifications/read with { ids } (null means every message). Until it exists the
  // call fails quietly and the screen keeps the local state. Remove this note when it lands.
  const markRead = async (ids: number[] | null) => {
    try {
      await fetch('/api/notifications/read', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ids }),
      });
    } catch {
      // The badge already moved on this screen; a failed write is not worth a banner.
    }
  };

  const openMessage = (message: Message) => {
    setOpenId((current) => (current === message.id ? null : message.id));
    if (!isRead(message)) {
      setReadIds((current) => [...current, message.id]);
      markRead([message.id]);
    }
  };

  const markAll = async () => {
    const ids = messages.filter((message) => !isRead(message)).map((message) => message.id);
    if (!ids.length) return;
    setMarkingAll(true);
    setReadIds((current) => [...current, ...ids]);
    await markRead(null);
    setMarkingAll(false);
  };

  return (
    <div className="apx" dir="rtl" lang="ar">
      <div className="mx-auto w-full max-w-[520px] px-[18px] lg:max-w-[760px]">
        <div className="flex items-center justify-between gap-3 py-5">
          <Link href="/dashboard" className="apx-link" style={{ textDecoration: 'none' }}>
            رجوع للوحة
          </Link>
          <div className="apx-brand" style={{ padding: 0 }}>
            <ApexMark size={22} />
            أبيكس فيت
          </div>
        </div>

        <h1 className="apx-h1">الإشعارات</h1>
        <p className="apx-sub">{arabicDate(new Date())} · رسايل الكوتش ليك.</p>

        {loading && <p className="apx-sub mt-4">بنحمّل...</p>}

        {!loading && (
          <>
            <div className="apx-card mt-5">
              <div className="apx-row">
                <div>
                  <b className="text-[15px] text-[#131316]">تنبيهات الكوتش</b>
                  <p className="apx-sub mt-0.5">
                    {!feed
                      ? 'مش قادرين نعرف إعداد التنبيهات دلوقتي.'
                      : feed.enabled
                        ? `تنبيه واحد في اليوم بالكتير، ومش بالليل.`
                        : 'التنبيهات مقفولة. مش هيوصلك رسايل جديدة، والرسايل القديمة زي ما هي.'}
                  </p>
                </div>
                {feed && (
                  <button
                    type="button"
                    role="switch"
                    aria-checked={feed.enabled}
                    aria-label="تنبيهات الكوتش"
                    onClick={toggle}
                    disabled={saving}
                    className="apx-switch"
                    data-on={feed.enabled ? '1' : '0'}
                  >
                    <i />
                  </button>
                )}
              </div>

              {feed?.enabled && (
                <p className="mt-3 rounded-2xl bg-[#F4F4F5] px-3.5 py-3 text-[12.5px] leading-[1.8] text-[#131316]">
                  {feed!.quiet_now
                    ? `دلوقتي وقت هدوء (من ${feed!.quiet_hours.start_hour} بالليل لـ${feed!.quiet_hours.end_hour} الصبح). أول رسالة ممكنة ${clock(
                        feed!.next_allowed_at
                      )}.`
                    : `وصلتك ${feed.sent_today} رسالة النهاردة من ${feed.max_per_day} مسموحين.`}
                </p>
              )}

              {error && (
                <p
                  role="alert"
                  className="mt-3 rounded-xl px-3 py-2.5 text-[12.5px] leading-[1.7] text-[#131316]"
                  style={{ background: '#FFF0E9', border: '1px solid rgba(240,83,27,0.25)' }}
                >
                  {error}
                  <span className="mt-2 flex items-center gap-3">
                    <button
                      type="button"
                      onClick={load}
                      className="text-[12.5px] font-bold text-[#F0531B]"
                    >
                      جرّب تاني
                    </button>
                    {needProfile && (
                      <Link href="/onboarding" className="text-[12.5px] font-bold text-[#F0531B]">
                        كمّل بياناتك
                      </Link>
                    )}
                  </span>
                </p>
              )}
            </div>

            <div className="mt-4">
              <div className="mb-2 flex items-baseline justify-between gap-2 px-0.5">
                <b className="text-[13.5px] text-[#131316]">الرسايل</b>
                {messages.length > 0 && (
                  <div className="flex items-baseline gap-3">
                    <span className="text-[11.5px] text-[#6B6B74]">
                      {unread > 0
                        ? unread === 1
                          ? 'رسالة واحدة جديدة'
                          : `${unread} رسايل جديدة`
                        : 'كله مقروء'}
                    </span>
                    {unread > 0 && (
                      <button
                        type="button"
                        onClick={markAll}
                        disabled={markingAll}
                        className="text-[11.5px] font-bold text-[#F0531B] disabled:opacity-60"
                      >
                        علّم الكل كمقروء
                      </button>
                    )}
                  </div>
                )}
              </div>

              {messages.length === 0 ? (
                <div className="apx-card">
                  <p className="apx-sub">
                    {error
                      ? 'الرسايل مش ظاهرة دلوقتي. جرّب تحدّث الصفحة، ولو المشكلة كملت كلّمنا.'
                      : 'مفيش رسايل لسه. أول ما يحصل حاجة تستاهل تنبيه، هتلاقيها هنا.'}
                  </p>
                </div>
              ) : (
                <div className="flex flex-col gap-2">
                  {messages.map((message) => {
                    const cancelled = message.status === 'cancelled';
                    const opened = openId === message.id;
                    const read = isRead(message);
                    return (
                      <div
                        key={message.id}
                        role="button"
                        tabIndex={0}
                        aria-expanded={opened}
                        onClick={() => openMessage(message)}
                        onKeyDown={(event) => {
                          if (event.key === 'Enter' || event.key === ' ') {
                            event.preventDefault();
                            openMessage(message);
                          }
                        }}
                        className={`apx-card notif-card${read ? '' : ' notif-card-unread'}`}
                      >
                        <div className="flex items-baseline justify-between gap-2">
                          <span className="flex items-center gap-1.5 text-[11.5px] font-bold text-[#F0531B]">
                            {!read && <i className="notif-dot" aria-hidden="true" />}
                            {KIND_LABEL[message.kind] || message.kind}
                          </span>
                          <span className="text-[11px] text-[#6B6B74]">
                            {cancelled ? 'اتلغت' : clock(message.sent_at)}
                          </span>
                        </div>
                        <p
                          className={`notif-body mt-1.5 text-[13.5px] leading-[1.9] text-[#131316]${opened ? ' open' : ''}`}
                        >
                          {forGender(message.body, gender)}
                        </p>
                        <p className="mt-2 text-[11px] text-[#6B6B74]">
                          {cancelled
                            ? `ملغية: ${message.cancelled_reason || 'مش محتاجة'}${
                                message.for_date ? ` · ${shortDateAr(message.for_date)}` : ''
                              }`
                            : `السبب: ${reasonAr(message)}${
                                message.for_date ? ` · ${shortDateAr(message.for_date)}` : ''
                              }`}
                        </p>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          </>
        )}
      </div>
    </div>
  );
}
