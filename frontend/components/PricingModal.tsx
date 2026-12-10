'use client';

import { useState, useEffect } from 'react';

/**
 * Plan showcase. Payments are not available yet, so this modal never collects
 * card data and never claims an activation: it explains what each plan will
 * include and says plainly that checkout is not open.
 */
export default function PricingModal() {
  const [isOpen, setIsOpen] = useState(false);

  useEffect(() => {
    const handleOpen = () => setIsOpen(true);
    window.addEventListener('open-pricing-modal', handleOpen);
    return () => window.removeEventListener('open-pricing-modal', handleOpen);
  }, []);

  return (
    <>
      <button
        type="button"
        onClick={() => setIsOpen(true)}
        className="px-3.5 py-2.5 bg-[#FFF0E9] hover:bg-[#FFE1D4] text-[#F0531B] font-bold rounded-xl text-xs flex items-center gap-1.5 border border-[#F0531B]/25 transition-all shrink-0"
      >
        <span className="hidden sm:inline">باقات الاشتراك والمدرب VIP</span>
        <span className="sm:hidden">باقات VIP</span>
      </button>

      {isOpen && (
        <div className="fixed inset-0 z-[100] flex items-center justify-center p-3 sm:p-6 bg-black/40 backdrop-blur-md">
          <div className="relative w-full max-w-3xl max-h-[92vh] overflow-y-auto bg-white border border-[#E9E9EB] rounded-3xl shadow-2xl p-5 sm:p-8 space-y-6 text-[#131316] custom-scrollbar">
            <div className="flex items-center justify-between pb-4 border-b border-[#E9E9EB]">
              <div className="flex items-center gap-2.5">
                <span className="w-10 h-10 rounded-2xl bg-[#FFF0E9] text-[#131316] border border-[#F0531B]/25 flex items-center justify-center text-xl shrink-0">
                  👑
                </span>
                <div>
                  <h3 className="font-black text-xl text-[#131316]">باقات اشتراك Apex Fit AI</h3>
                  <p className="text-xs text-[#7B7B84]">تعرّف على الباقات المتاحة قريباً</p>
                </div>
              </div>
              <button
                type="button"
                onClick={() => setIsOpen(false)}
                className="w-9 h-9 rounded-full bg-[#F4F4F5] hover:bg-[#E9E9EB] text-[#7B7B84] hover:text-[#131316] flex items-center justify-center font-bold text-lg transition-colors"
              >
                ✕
              </button>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="bg-white rounded-2xl border border-[#E9E9EB] p-5 space-y-3">
                <div className="flex justify-between items-start">
                  <span className="px-2.5 py-1 rounded-full text-[10px] font-black uppercase tracking-wider bg-[#FFF0E9] text-[#F0531B] border border-[#E9E9EB]">
                    باقة المحترفين (Pro)
                  </span>
                  <div className="text-right">
                    <span className="text-2xl font-black text-[#131316]">199</span>
                    <span className="text-xs text-[#7B7B84] font-bold"> ج.م/شهر</span>
                  </div>
                </div>
                <h4 className="font-black text-base text-[#131316]">Apex Pro Athlete</h4>
                <ul className="space-y-2 text-xs text-[#7B7B84] pt-2 border-t border-[#E9E9EB]">
                  <li className="flex items-center gap-2">
                    <span className="text-[#F0531B] font-bold">✓</span>
                    <span>كوتش ذكاء اصطناعي غير محدود 24/7</span>
                  </li>
                  <li className="flex items-center gap-2">
                    <span className="text-[#F0531B] font-bold">✓</span>
                    <span>مكتبة صور التمارين والبدائل الكاملة</span>
                  </li>
                  <li className="flex items-center gap-2">
                    <span className="text-[#F0531B] font-bold">✓</span>
                    <span>تصدير خطة التمارين والتغذية PDF</span>
                  </li>
                </ul>
              </div>

              <div className="bg-gradient-to-b from-[#1C1814] to-[#141619] rounded-2xl border-2 border-[#F0531B]/40 p-5 space-y-3">
                <div className="flex justify-between items-start">
                  <span className="px-2.5 py-1 rounded-full text-[10px] font-black uppercase tracking-wider bg-[#FFF0E9] text-[#131316] border border-[#F0531B]/25">
                    كوتش خاص VIP
                  </span>
                  <div className="text-right">
                    <span className="text-2xl font-black text-[#131316]">499</span>
                    <span className="text-xs text-[#7B7B84] font-bold"> ج.م/شهر</span>
                  </div>
                </div>
                <h4 className="font-black text-base text-[#131316]">Private Coach 1-on-1</h4>
                <ul className="space-y-2 text-xs text-[#7B7B84] pt-2 border-t border-[#E9E9EB]">
                  <li className="flex items-center gap-2">
                    <span className="text-[#F0531B] font-bold">✓</span>
                    <span>متابعة أسبوعية مع مدرب معتمد</span>
                  </li>
                  <li className="flex items-center gap-2">
                    <span className="text-[#F0531B] font-bold">✓</span>
                    <span>تعديل مباشر للسعرات والماكروز</span>
                  </li>
                  <li className="flex items-center gap-2">
                    <span className="text-[#F0531B] font-bold">✓</span>
                    <span>شامل كافة مميزات باقة Pro</span>
                  </li>
                </ul>
              </div>
            </div>

            <div className="bg-[#F4F4F5] border border-[#F0531B]/25 rounded-2xl p-4 text-center space-y-1.5">
              <p className="text-sm font-black text-[#131316]">الدفع لسه مش متاح</p>
              <p className="text-xs text-[#7B7B84] leading-relaxed">
                بنجهّز طرق الدفع (فودافون كاش / إنستاباي). لحد ما تفتح، حسابك الحالي شغال زي ما هو، ومفيش أي مبلغ هيتخصم.
              </p>
            </div>

            <button
              type="button"
              onClick={() => setIsOpen(false)}
              className="w-full py-3 bg-[#F4F4F5] hover:bg-[#E9E9EB] text-[#131316] font-bold rounded-xl text-xs transition-colors"
            >
              تمام، هرجع بعدين
            </button>
          </div>
        </div>
      )}
    </>
  );
}
