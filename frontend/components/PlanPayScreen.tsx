'use client';

import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import Link from 'next/link';
import { toast } from 'react-hot-toast';
import { forGender } from '@/lib/gender';

/**
 * Paying for a plan by hand: an InstaPay transfer, a screenshot of it, and a
 * review.
 *
 * The screen shows exactly what the backend says: the number, the price of each
 * plan, and the state of this account's own requests. It never decides that a
 * plan is on: the approval does that, and the same page shows the result when
 * the reviewer is done.
 */

export interface PlanRow {
  plan_id: string;
  label: string;
  product_name: string;
  amount_egp: number;
  months: number;
  days: number;
}

export interface RequestRow {
  id: number;
  plan_id: string;
  plan_label: string;
  amount_egp: number;
  status: string;
  created_at?: string | null;
  reviewed_at?: string | null;
  rejection_reason?: string | null;
  expires_at?: string | null;
  has_proof?: boolean;
}

export interface Offer {
  instapay_number: string;
  available: boolean;
  message?: string | null;
  plans: PlanRow[];
  steps: string[];
  requests: RequestRow[];
  pending: RequestRow | null;
  current: {
    level: string;
    label: string;
    active: boolean;
    status: string;
    expires_at?: string | null;
    features?: Record<string, { label: string; allowed: boolean; required_label: string }>;
  };
}

const MAX_BYTES = 5 * 1024 * 1024;

const statusAr = (status: string) =>
  status === 'pending' ? 'قيد المراجعة' : status === 'approved' ? 'متفعّل' : 'مرفوض';

const whenAr = (iso?: string | null) => {
  if (!iso) return '';
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return '';
  return new Intl.DateTimeFormat('ar-EG-u-nu-latn', {
    day: 'numeric',
    month: 'long',
    hour: '2-digit',
    minute: '2-digit',
  }).format(date);
};

const dayAr = (iso?: string | null) => {
  if (!iso) return '';
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  return new Intl.DateTimeFormat('ar-EG-u-nu-latn', { day: 'numeric', month: 'long', year: 'numeric' }).format(date);
};

export default function PlanPayScreen({
  offer,
  initialPlan,
  gender,
}: {
  offer: Offer;
  initialPlan: string;
  gender?: string | null;
}) {
  const plans = offer.plans;
  const [planId, setPlanId] = useState(
    plans.some((plan) => plan.plan_id === initialPlan) ? initialPlan : plans[0]?.plan_id ?? ''
  );
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [note, setNote] = useState('');
  const [sending, setSending] = useState(false);
  const [copied, setCopied] = useState(false);
  const [requests, setRequests] = useState<RequestRow[]>(offer.requests || []);
  const [pending, setPending] = useState<RequestRow | null>(offer.pending || null);
  const inputRef = useRef<HTMLInputElement | null>(null);

  const plan = useMemo(() => plans.find((row) => row.plan_id === planId) ?? plans[0], [plans, planId]);

  const t = (text: string) => forGender(text, gender);

  useEffect(() => {
    if (!file) {
      setPreview(null);
      return;
    }
    const url = URL.createObjectURL(file);
    setPreview(url);
    return () => URL.revokeObjectURL(url);
  }, [file]);

  const refresh = useCallback(async () => {
    try {
      const res = await fetch('/api/payments/plan-offer');
      if (!res.ok) return;
      const data = (await res.json()) as Offer;
      setRequests(data.requests || []);
      setPending(data.pending || null);
    } catch {
      // A failed refresh leaves the screen as it was; the submit already told
      // the user what happened.
    }
  }, []);

  const copyNumber = async () => {
    try {
      await navigator.clipboard.writeText(offer.instapay_number);
      setCopied(true);
      toast.success('الرقم اتنسخ');
      setTimeout(() => setCopied(false), 2500);
    } catch {
      toast.error('مش قادر أنسخ الرقم. اكتبه بإيدك.');
    }
  };

  const pickFile = (picked: File | null) => {
    if (!picked) {
      setFile(null);
      return;
    }
    if (!/^image\/(png|jpe?g)$/i.test(picked.type)) {
      toast.error(t('ارفع صورة png أو jpg بس.'));
      return;
    }
    if (picked.size > MAX_BYTES) {
      toast.error(t('الصورة أكبر من 5 ميجا. صغّرها وارفعها تاني.'));
      return;
    }
    setFile(picked);
  };

  const submit = async () => {
    if (!plan) return;
    if (!file) {
      toast.error(t('ارفع صورة إثبات التحويل الأول.'));
      return;
    }
    setSending(true);
    try {
      const form = new FormData();
      form.append('plan_id', plan.plan_id);
      if (note.trim()) form.append('note', note.trim());
      form.append('proof', file);
      const res = await fetch('/api/payments/plan-requests', { method: 'POST', body: form });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        const detail = typeof data?.detail === 'string' ? data.detail : data?.error;
        toast.error(detail || 'مش قادر أبعت الطلب دلوقتي. جرّب تاني.');
        return;
      }
      toast.success('وصلنا طلبك. هنراجع التحويل ونفعّل الباقة.');
      setFile(null);
      setNote('');
      if (inputRef.current) inputRef.current.value = '';
      await refresh();
    } catch {
      toast.error('مش قادر أبعت الطلب دلوقتي. جرّب تاني.');
    } finally {
      setSending(false);
    }
  };

  const current = offer.current;

  return (
    <div className="min-h-screen bg-[#FAFAFB] text-[#131316]" dir="rtl" lang="ar">
      <div className="mx-auto max-w-3xl px-4 py-6 space-y-4">
        <header className="flex items-center justify-between gap-3">
          <div>
            <h1 className="text-xl font-black">الاشتراك والدفع</h1>
            <p className="text-[11.5px] text-[#6B6B74] mt-1">حوّل على إنستاباي، ارفع صورة التحويل، ونفعّل باقتك بعد المراجعة.</p>
          </div>
          <Link href="/dashboard" className="px-3 py-2 rounded-xl border border-[#E9E9EB] bg-white font-bold text-[11.5px]">
            رجوع للوحة
          </Link>
        </header>

        <section className="rounded-2xl border border-[#E9E9EB] bg-white p-4">
          <p className="text-[11px] text-[#6B6B74]">اشتراكك الحالي</p>
          <p className="text-lg font-black mt-1">
            {current?.active ? current.label : 'المجاني'}
            {current?.expires_at && current.active ? (
              <span className="text-[11.5px] font-bold text-[#6B6B74]"> · لحد {dayAr(current.expires_at)}</span>
            ) : null}
          </p>
          {current?.status === 'expired' ? (
            <p className="text-[11.5px] text-[#F0531B] font-bold mt-1">{t('اشتراكك خلص ورجعت للمجاني. جدّده من تحت.')}</p>
          ) : null}
        </section>

        <section className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          {plans.map((row) => {
            const selected = row.plan_id === plan?.plan_id;
            return (
              <button
                key={row.plan_id}
                type="button"
                onClick={() => setPlanId(row.plan_id)}
                className={`text-right rounded-2xl border-2 bg-white p-4 transition-colors ${
                  selected ? 'border-[#F0531B]' : 'border-[#E9E9EB] hover:border-[#F0531B]/40'
                }`}
              >
                <div className="flex items-start justify-between gap-2">
                  <span className="text-[12.5px] font-black">{row.label}</span>
                  <span className="shrink-0 text-left">
                    <span className="text-xl font-black">{row.amount_egp.toLocaleString('en-US')}</span>
                    <span className="text-[11px] font-bold text-[#6B6B74]"> ج.م/شهر</span>
                  </span>
                </div>
                <p className="text-[11px] text-[#6B6B74] mt-1.5">
                  {row.plan_id === 'pro' ? 'كوتش ذكي من غير حد + تحليل الأكل + الخطة المتجددة والتحليلات' : 'كل ده + متابعة مدرب بشري وتواصل مباشر معاه'}
                </p>
              </button>
            );
          })}
        </section>

        <section className="rounded-2xl border border-[#E9E9EB] bg-white p-4 space-y-3">
          <p className="text-[12.5px] font-black">١. حوّل المبلغ على إنستاباي</p>
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-mono text-lg font-black tracking-wider select-all" dir="ltr">
              {offer.instapay_number}
            </span>
            <button
              type="button"
              onClick={copyNumber}
              className="px-3 py-1.5 rounded-xl bg-[#FFF0E9] text-[#F0531B] font-bold text-[11.5px] border border-[#F0531B]/25"
            >
              {copied ? 'اتنسخ ✓' : 'انسخ الرقم'}
            </button>
            <span className="text-[11.5px] font-bold text-[#131316]">
              المبلغ: {plan ? plan.amount_egp.toLocaleString('en-US') : '—'} ج.م
            </span>
          </div>
          <p className="text-[11px] text-[#6B6B74] leading-relaxed">
            {t('حوّل نفس المبلغ بالظبط للباقة اللي اخترتها، وخد سكرين شوت من التحويل باين فيه المبلغ والتاريخ.')}
          </p>
        </section>

        <section className="rounded-2xl border border-[#E9E9EB] bg-white p-4 space-y-3">
          <p className="text-[12.5px] font-black">٢. ارفع صورة التحويل</p>

          {pending ? (
            <div className="rounded-xl bg-[#FFF0E9] border border-[#F0531B]/25 p-3">
              <p className="text-[12px] font-black text-[#F0531B]">طلبك قيد المراجعة</p>
              <p className="text-[11px] text-[#6B6B74] mt-1">
                {pending.plan_label} · {pending.amount_egp} ج.م · اتبعت {whenAr(pending.created_at)}
              </p>
              <p className="text-[11px] text-[#6B6B74] mt-1">{t('هنراجع التحويل ونرد عليك في الجرس. مش محتاج ترفع تاني.')}</p>
            </div>
          ) : (
            <>
              <input
                ref={inputRef}
                type="file"
                accept="image/png,image/jpeg"
                onChange={(event) => pickFile(event.target.files?.[0] ?? null)}
                className="block w-full text-[11.5px] file:mr-3 file:rounded-xl file:border-0 file:bg-[#F0531B] file:px-3 file:py-2 file:text-white file:font-bold file:text-[11.5px]"
              />
              <p className="text-[10.5px] text-[#6B6B74]">صورة jpg أو png، أقصى حاجة 5 ميجا.</p>
              {preview ? (
                // eslint-disable-next-line @next/next/no-img-element
                <img src={preview} alt="إثبات التحويل" className="max-h-56 rounded-xl border border-[#E9E9EB]" />
              ) : null}
              <textarea
                value={note}
                onChange={(event) => setNote(event.target.value)}
                rows={2}
                placeholder="ملاحظة للفريق (اختياري) — مثلاً اسم المحوّل لو مختلف عن اسم الحساب"
                className="w-full rounded-xl border border-[#E9E9EB] bg-[#F4F4F5] px-3 py-2 text-[12px] outline-none"
              />
              <button
                type="button"
                onClick={submit}
                disabled={sending || !file}
                className="w-full py-3 rounded-xl bg-[#F0531B] hover:bg-[#d94815] disabled:opacity-50 text-white font-black text-[12.5px]"
              >
                {sending ? 'بنبعت...' : 'ابعت الطلب للمراجعة'}
              </button>
            </>
          )}
        </section>

        <section className="rounded-2xl border border-[#E9E9EB] bg-white p-4 space-y-2">
          <p className="text-[12.5px] font-black">طلباتك</p>
          {requests.length === 0 ? (
            <p className="text-[11.5px] text-[#6B6B74]">مفيش طلبات لسه.</p>
          ) : (
            <ul className="space-y-2">
              {requests.map((row) => (
                <li key={row.id} className="rounded-xl border border-[#E9E9EB] p-3">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-[12px] font-bold">
                      {row.plan_label} · {row.amount_egp} ج.م
                    </span>
                    <span
                      className={`text-[10.5px] font-black px-2 py-0.5 rounded-full ${
                        row.status === 'pending'
                          ? 'bg-[#FFF0E9] text-[#F0531B]'
                          : row.status === 'approved'
                            ? 'bg-[#E9F7EE] text-[#1B7F45]'
                            : 'bg-[#F4F4F5] text-[#6B6B74]'
                      }`}
                    >
                      {statusAr(row.status)}
                    </span>
                  </div>
                  <p className="text-[10.5px] text-[#6B6B74] mt-1">
                    اتبعت {whenAr(row.created_at)}
                    {row.status === 'approved' && row.expires_at ? ` · مفعّل لحد ${dayAr(row.expires_at)}` : ''}
                  </p>
                  {row.status === 'rejected' && row.rejection_reason ? (
                    <p className="text-[10.5px] text-[#F0531B] mt-1">السبب: {row.rejection_reason}</p>
                  ) : null}
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="rounded-2xl border border-[#E9E9EB] bg-white p-4">
          <p className="text-[12.5px] font-black mb-2">إيه اللي بيفتح مع كل باقة</p>
          <ul className="space-y-1.5 text-[11.5px] text-[#6B6B74]">
            {offer.steps.map((step) => (
              <li key={step} className="flex gap-2">
                <span className="text-[#F0531B] font-bold">•</span>
                <span>{step}</span>
              </li>
            ))}
          </ul>
        </section>
      </div>
    </div>
  );
}
