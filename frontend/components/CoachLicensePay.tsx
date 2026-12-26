'use client';

import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { toast } from 'react-hot-toast';
import { forGender } from '@/lib/gender';

/**
 * Buying the coach license from inside the app.
 *
 * The same hand-paid flow the trainee plans use: an InstaPay transfer, a
 * screenshot of it, and an admin's review. Everything on the screen comes from
 * the server — the prices, the number, the state of this coach's own requests.
 * Nothing here decides that a license is on: the approval does that, and the
 * page shows the result when the reviewer is done.
 */

export interface CoachPlan {
  plan_id: string;
  label: string;
  amount_egp: number;
  months: number;
  days: number;
  launch_only: boolean;
  note?: string | null;
}

export interface CoachLicenseRequest {
  id: number;
  plan_id: string;
  plan_label: string;
  amount_egp: number;
  months: number;
  status: string;
  created_at?: string | null;
  reviewed_at?: string | null;
  rejection_reason?: string | null;
  expires_at?: string | null;
  has_proof?: boolean;
}

export interface CoachLicenseOffer {
  instapay_number: string;
  available: boolean;
  message?: string | null;
  plans: CoachPlan[];
  launch_available: boolean;
  launch_note?: string | null;
  current: {
    active: boolean;
    label: string;
    expires_at?: string | null;
    trainees: number;
    cap: number;
    trainees_left: number;
  };
  requests: CoachLicenseRequest[];
  pending: CoachLicenseRequest | null;
  steps: string[];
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
  if (Number.isNaN(date.getTime())) return iso || '';
  return new Intl.DateTimeFormat('ar-EG-u-nu-latn', { day: 'numeric', month: 'long', year: 'numeric' }).format(date);
};

const periodAr = (months: number) => (months === 12 ? 'سنة' : months === 3 ? '٣ شهور' : 'شهر');

export default function CoachLicensePay({
  offer,
  gender,
  onSubmitted,
}: {
  offer: CoachLicenseOffer;
  gender?: string | null;
  onSubmitted?: () => void;
}) {
  const [data, setData] = useState<CoachLicenseOffer>(offer);
  const [planId, setPlanId] = useState<string>('');
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [note, setNote] = useState('');
  const [sending, setSending] = useState(false);
  const [copied, setCopied] = useState(false);
  const payRef = useRef<HTMLDivElement | null>(null);
  const inputRef = useRef<HTMLInputElement | null>(null);

  const t = (text: string) => forGender(text, gender);

  useEffect(() => {
    setData(offer);
  }, [offer]);

  const plans = data.plans;
  const selected = useMemo(
    () => plans.find((plan) => plan.plan_id === planId) ?? null,
    [plans, planId]
  );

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
      const res = await fetch('/api/coach/license-offer');
      if (!res.ok) return;
      setData((await res.json()) as CoachLicenseOffer);
    } catch {
      // A failed refresh leaves the screen as it was; the submit already said
      // what happened.
    }
  }, []);

  const pickPlan = (plan: CoachPlan) => {
    setPlanId(plan.plan_id);
    // The transfer form sits right under the plans; bringing it into view is
    // the difference between "subscribed" and "I picked a card and nothing
    // happened".
    queueMicrotask(() => payRef.current?.scrollIntoView({ behavior: 'smooth', block: 'center' }));
  };

  const copyNumber = async () => {
    try {
      await navigator.clipboard.writeText(data.instapay_number);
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
    if (!selected) {
      toast.error('اختار باقة الأول.');
      return;
    }
    if (!file) {
      toast.error(t('ارفع صورة إثبات التحويل الأول.'));
      return;
    }
    setSending(true);
    try {
      const form = new FormData();
      form.append('plan_id', selected.plan_id);
      if (note.trim()) form.append('note', note.trim());
      form.append('proof', file);
      const res = await fetch('/api/coach/license-requests', { method: 'POST', body: form });
      const body = await res.json().catch(() => ({}));
      if (!res.ok) {
        const detail = typeof body?.detail === 'string' ? body.detail : body?.error;
        toast.error(detail || 'مش قادر أبعت الطلب دلوقتي. جرّب تاني.');
        return;
      }
      toast.success('وصلنا طلبك. هنراجع التحويل ونفعّل الرخصة.');
      setFile(null);
      setNote('');
      setPlanId('');
      if (inputRef.current) inputRef.current.value = '';
      await refresh();
      onSubmitted?.();
    } catch {
      toast.error('مش قادر أبعت الطلب دلوقتي. جرّب تاني.');
    } finally {
      setSending(false);
    }
  };

  const current = data.current;
  const pending = data.pending;

  return (
    <div className="space-y-5">
      <div className="rounded-2xl border border-[#E9E9EB] bg-white p-5 space-y-1.5">
        <p className="text-[11px] text-[#6B6B74]">رخصتك دلوقتي</p>
        <p className="text-lg font-black text-[#131316]">
          {current.active ? (
            <>
              رخصة كوتش نشطة
              {current.expires_at ? (
                <span className="text-[12px] font-bold text-[#6B6B74]"> · لحد {dayAr(current.expires_at)}</span>
              ) : null}
            </>
          ) : (
            'رخصة الكوتش مش مفعّلة'
          )}
        </p>
        <p className="text-[11.5px] text-[#6B6B74]">
          {current.trainees} من {current.cap} متدرب · فاضل {current.trainees_left}
        </p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        {plans.map((plan) => {
          const isLaunch = plan.launch_only;
          const chosen = plan.plan_id === planId;
          return (
            <div
              key={plan.plan_id}
              className={`rounded-2xl border-2 bg-white p-4 flex flex-col gap-2 ${
                chosen ? 'border-[#F0531B]' : 'border-[#E9E9EB]'
              }`}
            >
              {isLaunch ? (
                <span className="self-start text-[10px] font-black px-2 py-0.5 rounded-full bg-[#FFF0E9] text-[#F0531B]">
                  عرض الإطلاق
                </span>
              ) : null}
              <div>
                <p className="text-[12.5px] font-black text-[#131316]">{plan.label}</p>
                <p className="mt-1">
                  <span className="text-2xl font-black text-[#131316]">{plan.amount_egp.toLocaleString('en-US')}</span>
                  <span className="text-[11px] font-bold text-[#6B6B74]"> ج.م / {periodAr(plan.months)}</span>
                </p>
                {plan.note ? <p className="text-[10.5px] text-[#6B6B74] mt-1">{plan.note}</p> : null}
              </div>
              <button
                type="button"
                onClick={() => pickPlan(plan)}
                disabled={!data.available || !!pending}
                className="mt-auto w-full py-2.5 rounded-xl bg-[#F0531B] hover:bg-[#d94815] disabled:opacity-50 text-white font-black text-[12px] transition-colors"
              >
                اشترك
              </button>
            </div>
          );
        })}
      </div>

      {data.launch_note ? (
        <p className="text-[11px] font-bold text-[#F0531B]">{data.launch_note}</p>
      ) : null}

      <div className="rounded-2xl border border-[#E9E9EB] bg-white p-4">
        <p className="text-[12px] font-black text-[#131316] mb-2">الرخصة بتفتحلك</p>
        <ul className="space-y-1.5 text-[11.5px] text-[#6B6B74] leading-relaxed">
          <li>• أكواد دعوة لمتدربينك، كل كود لمتدرب واحد.</li>
          <li>• متابعة المتدربين من غير حد أقصى غير عدد الرخصة.</li>
          <li>• تعديل الماكروز بإيدك، ولوحة تحليلات للأوزان والفحوصات.</li>
        </ul>
      </div>

      {!data.available ? (
        <div className="rounded-2xl bg-[#FFF0E9] border border-[#F0531B]/20 px-4 py-3">
          <p className="text-sm font-black text-[#131316]">الدفع مش متاح دلوقتي</p>
          <p className="text-[11.5px] text-[#6B6B74] mt-1 leading-relaxed">
            {data.message || 'كلم الدعم وهنرجعلك أول ما يفتح.'}
          </p>
        </div>
      ) : pending ? (
        <div className="rounded-2xl bg-[#FFF0E9] border border-[#F0531B]/25 p-4 space-y-1">
          <p className="text-[12px] font-black text-[#F0531B]">طلبك قيد المراجعة</p>
          <p className="text-[11px] text-[#6B6B74]">
            {pending.plan_label} · {pending.amount_egp} ج.م · اتبعت {whenAr(pending.created_at)}
          </p>
          <p className="text-[11px] text-[#6B6B74]">
            {t('هنراجع التحويل ونفعّل الرخصة، وهيوصلك إشعار في الجرس. مش محتاج تبعت تاني.')}
          </p>
        </div>
      ) : (
        <div ref={payRef} className="rounded-2xl border border-[#E9E9EB] bg-white p-4 space-y-3">
          <p className="text-[12.5px] font-black text-[#131316]">الدفع بإنستاباي</p>

          <div className="flex flex-wrap items-center gap-2">
            <span className="font-mono text-lg font-black tracking-wider select-all" dir="ltr">
              {data.instapay_number}
            </span>
            <button
              type="button"
              onClick={copyNumber}
              className="px-3 py-1.5 rounded-xl bg-[#FFF0E9] text-[#F0531B] font-bold text-[11.5px] border border-[#F0531B]/25"
            >
              {copied ? 'اتنسخ ✓' : 'انسخ الرقم'}
            </button>
            <span className="text-[11.5px] font-bold text-[#131316]">
              المبلغ: {selected ? `${selected.amount_egp.toLocaleString('en-US')} ج.م` : 'اختار باقة الأول'}
            </span>
          </div>

          <p className="text-[11px] text-[#6B6B74] leading-relaxed">
            {t('اختار الباقة، حوّل نفس المبلغ بالظبط على الرقم اللي فوق، وخد سكرين شوت من التحويل باين فيه المبلغ والتاريخ.')}
          </p>

          <div className="space-y-2">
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
              disabled={sending || !file || !selected}
              className="w-full py-3 rounded-xl bg-[#F0531B] hover:bg-[#d94815] disabled:opacity-50 text-white font-black text-[12.5px]"
            >
              {sending ? 'بنبعت...' : 'ابعت الطلب للمراجعة'}
            </button>
          </div>
        </div>
      )}

      <div className="rounded-2xl border border-[#E9E9EB] bg-white p-4 space-y-2">
        <p className="text-[12.5px] font-black text-[#131316]">طلباتك</p>
        {data.requests.length === 0 ? (
          <p className="text-[11.5px] text-[#6B6B74]">مفيش طلبات لسه.</p>
        ) : (
          <ul className="space-y-2">
            {data.requests.map((row) => (
              <li key={row.id} className="rounded-xl border border-[#E9E9EB] p-3">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-[12px] font-bold text-[#131316]">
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
                  {row.status === 'approved' && row.expires_at ? ` · الرخصة لحد ${dayAr(row.expires_at)}` : ''}
                </p>
                {row.status === 'rejected' && row.rejection_reason ? (
                  <p className="text-[10.5px] text-[#F0531B] mt-1">السبب: {row.rejection_reason}</p>
                ) : null}
              </li>
            ))}
          </ul>
        )}
      </div>

      <div className="rounded-2xl border border-[#E9E9EB] bg-white p-4">
        <p className="text-[12px] font-black text-[#131316] mb-2">إيه اللي بيحصل بعد كده</p>
        <ol className="space-y-1.5 text-[11.5px] text-[#6B6B74] leading-relaxed list-decimal ps-4">
          {data.steps.map((step) => (
            <li key={step}>{step}</li>
          ))}
        </ol>
      </div>
    </div>
  );
}
