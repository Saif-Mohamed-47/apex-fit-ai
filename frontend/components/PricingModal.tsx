'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';

/**
 * Plan showcase, and the door to paying for one.
 *
 * The prices and the state of this account's request come from the API; the
 * modal never claims an activation of its own. Paying happens on /pay, where
 * the InstaPay number and the screenshot upload live.
 */

type PlanRow = { plan_id: string; label: string; amount_egp: number };

type Offer = {
  instapay_number?: string;
  plans?: PlanRow[];
  current?: { label?: string; active?: boolean; expires_at?: string | null; status?: string };
  pending?: { plan_label: string; amount_egp: number } | null;
};

const FALLBACK_PLANS: PlanRow[] = [
  { plan_id: 'pro', label: 'كوتش ذكي — شهري', amount_egp: 299 },
  { plan_id: 'vip_coach', label: 'كوتش خاص — شهري', amount_egp: 1299 },
];

const dayAr = (iso?: string | null) => {
  if (!iso) return '';
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  return new Intl.DateTimeFormat('ar-EG-u-nu-latn', { day: 'numeric', month: 'long' }).format(date);
};

export default function PricingModal({ defaultOpen = false }: { defaultOpen?: boolean }) {
  const [isOpen, setIsOpen] = useState(defaultOpen);
  const [offer, setOffer] = useState<Offer | null>(null);

  useEffect(() => {
    const handleOpen = () => setIsOpen(true);
    window.addEventListener('open-pricing-modal', handleOpen);
    return () => window.removeEventListener('open-pricing-modal', handleOpen);
  }, []);

  useEffect(() => {
    if (!isOpen) return;
    let cancelled = false;
    fetch('/api/payments/plan-offer')
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        if (!cancelled && data) setOffer(data);
      })
      .catch(() => {
        // The static prices below are the same numbers; a failed read only
        // costs the live status line.
      });
    return () => {
      cancelled = true;
    };
  }, [isOpen]);

  const plans = offer?.plans?.length ? offer.plans : FALLBACK_PLANS;
  const current = offer?.current;
  const pending = offer?.pending ?? null;

  return (
    <>
      <button
        type="button"
        onClick={() => setIsOpen(true)}
        className="px-3.5 py-2.5 bg-[#FFF0E9] hover:bg-[#FFE1D4] text-[#F0531B] font-bold rounded-xl text-xs flex items-center gap-1.5 border border-[#F0531B]/25 transition-all shrink-0"
      >
        <span className="hidden sm:inline">باقات الاشتراك والكوتش</span>
        <span className="sm:hidden">الباقات</span>
      </button>

      {isOpen && (
        <div className="fixed inset-0 z-[100] flex items-center justify-center p-3 sm:p-6 bg-black/40 backdrop-blur-md">
          <div className="relative w-full max-w-3xl max-h-[92vh] overflow-y-auto bg-white border border-[#E9E9EB] rounded-3xl shadow-2xl p-5 sm:p-8 space-y-5 text-[#131316] custom-scrollbar">
            <div className="flex items-center justify-between pb-4 border-b border-[#E9E9EB]">
              <div>
                <h3 className="font-black text-xl text-[#131316]">باقات اشتراك أبيكس فيت</h3>
                <p className="text-xs text-[#6B6B74] mt-1">
                  {current?.active ? `اشتراكك الحالي: ${current.label}${current.expires_at ? ` لحد ${dayAr(current.expires_at)}` : ''}` : 'اختار الباقة اللي تناسبك وحوّل على إنستاباي.'}
                </p>
              </div>
              <button
                type="button"
                onClick={() => setIsOpen(false)}
                className="w-9 h-9 rounded-full bg-[#F4F4F5] hover:bg-[#E9E9EB] text-[#6B6B74] hover:text-[#131316] flex items-center justify-center font-bold text-lg transition-colors"
              >
                ✕
              </button>
            </div>

            {pending ? (
              <div className="rounded-2xl bg-[#FFF0E9] border border-[#F0531B]/25 p-3">
                <p className="text-[12.5px] font-black text-[#F0531B]">طلبك قيد المراجعة</p>
                <p className="text-[11px] text-[#6B6B74] mt-1">
                  {pending.plan_label} · {pending.amount_egp} ج.م — هنفعّلها بعد ما نراجع التحويل.
                </p>
              </div>
            ) : null}

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {plans.map((plan) => {
                const isSmart = plan.plan_id === 'pro';
                return (
                  <div
                    key={plan.plan_id}
                    className={`bg-white rounded-2xl p-5 space-y-3 ${isSmart ? 'border border-[#E9E9EB]' : 'border-2 border-[#F0531B]/40'}`}
                  >
                    <div className="flex justify-between items-start">
                      <span className="px-2.5 py-1 rounded-full text-[10px] font-black uppercase tracking-wider bg-[#FFF0E9] text-[#F0531B] border border-[#E9E9EB]">
                        {isSmart ? 'كوتش ذكي' : 'كوتش خاص'}
                      </span>
                      <div className="text-right">
                        <span className="text-2xl font-black text-[#131316]">{plan.amount_egp.toLocaleString('en-US')}</span>
                        <span className="text-xs text-[#6B6B74] font-bold"> ج.م/شهر</span>
                      </div>
                    </div>
                    <h4 className="font-black text-base text-[#131316]">
                      {isSmart ? 'كوتش ذكي من غير حد' : 'متابعة مباشرة مع مدرب'}
                    </h4>
                    <ul className="space-y-2 text-xs text-[#6B6B74] pt-2 border-t border-[#E9E9EB]">
                      {(isSmart
                        ? [
                            'كوتش ذكي من غير حد يومي',
                            'تحليل الأكل بالمصري',
                            'خطة متجددة أسبوعيًا وبدائل التمارين',
                            'التحليلات الكاملة والتصدير',
                          ]
                        : [
                            'كل اللي في باقة الكوتش الذكي',
                            'متابعة مدرب بشري معتمد',
                            'ملاحظات المدرب وخطته ليك',
                            'تواصل مباشر مع المدرب',
                          ]
                      ).map((line) => (
                        <li key={line} className="flex items-center gap-2">
                          <span className="text-[#F0531B] font-bold">✓</span>
                          <span>{line}</span>
                        </li>
                      ))}
                    </ul>
                    <Link
                      href={`/pay?plan=${plan.plan_id}`}
                      onClick={() => setIsOpen(false)}
                      className="block text-center w-full py-2.5 rounded-xl bg-[#F0531B] hover:bg-[#d94815] text-white font-black text-[12px]"
                    >
                      اشترك
                    </Link>
                  </div>
                );
              })}
            </div>

            <div className="bg-[#F4F4F5] border border-[#E9E9EB] rounded-2xl p-4 text-center space-y-1.5">
              <p className="text-sm font-black text-[#131316]">الدفع بإنستاباي</p>
              <p className="text-xs text-[#6B6B74] leading-relaxed">
                تحوّل المبلغ على رقم إنستاباي، ترفع صورة التحويل، ونفعّل باقتك بعد المراجعة.
                {offer?.instapay_number ? ` الرقم: ${offer.instapay_number}` : ''}
              </p>
            </div>

            <button
              type="button"
              onClick={() => setIsOpen(false)}
              className="w-full py-3 bg-[#F4F4F5] hover:bg-[#E9E9EB] text-[#131316] font-bold rounded-xl text-xs transition-colors"
            >
              تمام
            </button>
          </div>
        </div>
      )}
    </>
  );
}
