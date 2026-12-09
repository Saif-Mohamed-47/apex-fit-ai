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
        className="px-3.5 py-2.5 bg-gradient-to-r from-amber-500/20 to-orange-500/20 hover:from-amber-500/30 hover:to-orange-500/30 text-amber-300 font-bold rounded-xl text-xs flex items-center gap-1.5 border border-amber-500/40 shadow-[0_0_15px_rgba(245,158,11,0.2)] transition-all shrink-0"
      >
        <span>👑</span>
        <span className="hidden sm:inline">باقات الاشتراك والمدرب VIP</span>
        <span className="sm:hidden">باقات VIP</span>
      </button>

      {isOpen && (
        <div className="fixed inset-0 z-[100] flex items-center justify-center p-3 sm:p-6 bg-black/85 backdrop-blur-md">
          <div className="relative w-full max-w-3xl max-h-[92vh] overflow-y-auto bg-[#0E1013] border border-white/15 rounded-3xl shadow-2xl p-5 sm:p-8 space-y-6 text-white custom-scrollbar">
            <div className="flex items-center justify-between pb-4 border-b border-white/10">
              <div className="flex items-center gap-2.5">
                <span className="w-10 h-10 rounded-2xl bg-amber-500/20 text-amber-300 border border-amber-500/30 flex items-center justify-center text-xl shrink-0">
                  👑
                </span>
                <div>
                  <h3 className="font-black text-xl text-white">باقات اشتراك Apex Fit AI</h3>
                  <p className="text-xs text-gray-400">تعرّف على الباقات المتاحة قريباً</p>
                </div>
              </div>
              <button
                type="button"
                onClick={() => setIsOpen(false)}
                className="w-9 h-9 rounded-full bg-white/10 hover:bg-white/20 text-gray-300 hover:text-white flex items-center justify-center font-bold text-lg transition-colors"
              >
                ✕
              </button>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="bg-[#141619] rounded-2xl border border-blue-500/40 p-5 space-y-3">
                <div className="flex justify-between items-start">
                  <span className="px-2.5 py-1 rounded-full text-[10px] font-black uppercase tracking-wider bg-blue-500/20 text-blue-300 border border-blue-500/30">
                    ⚡ باقة المحترفين (Pro)
                  </span>
                  <div className="text-right">
                    <span className="text-2xl font-black text-white">199</span>
                    <span className="text-xs text-gray-400 font-bold"> ج.م/شهر</span>
                  </div>
                </div>
                <h4 className="font-black text-base text-white">Apex Pro Athlete</h4>
                <ul className="space-y-2 text-xs text-gray-300 pt-2 border-t border-white/5">
                  <li className="flex items-center gap-2">
                    <span className="text-blue-400 font-bold">✓</span>
                    <span>كوتش ذكاء اصطناعي غير محدود 24/7</span>
                  </li>
                  <li className="flex items-center gap-2">
                    <span className="text-blue-400 font-bold">✓</span>
                    <span>مكتبة صور التمارين والبدائل الكاملة</span>
                  </li>
                  <li className="flex items-center gap-2">
                    <span className="text-blue-400 font-bold">✓</span>
                    <span>تصدير خطة التمارين والتغذية PDF</span>
                  </li>
                </ul>
              </div>

              <div className="bg-gradient-to-b from-[#1C1814] to-[#141619] rounded-2xl border-2 border-amber-500/60 p-5 space-y-3">
                <div className="flex justify-between items-start">
                  <span className="px-2.5 py-1 rounded-full text-[10px] font-black uppercase tracking-wider bg-amber-500/20 text-amber-300 border border-amber-500/30">
                    👑 كوتش خاص VIP
                  </span>
                  <div className="text-right">
                    <span className="text-2xl font-black text-amber-300">499</span>
                    <span className="text-xs text-gray-400 font-bold"> ج.م/شهر</span>
                  </div>
                </div>
                <h4 className="font-black text-base text-white">Private Coach 1-on-1</h4>
                <ul className="space-y-2 text-xs text-gray-300 pt-2 border-t border-white/5">
                  <li className="flex items-center gap-2">
                    <span className="text-amber-400 font-bold">✓</span>
                    <span>متابعة أسبوعية مع مدرب معتمد</span>
                  </li>
                  <li className="flex items-center gap-2">
                    <span className="text-amber-400 font-bold">✓</span>
                    <span>تعديل مباشر للسعرات والماكروز</span>
                  </li>
                  <li className="flex items-center gap-2">
                    <span className="text-amber-400 font-bold">✓</span>
                    <span>شامل كافة مميزات باقة Pro</span>
                  </li>
                </ul>
              </div>
            </div>

            <div className="bg-[#121418] border border-amber-500/30 rounded-2xl p-4 text-center space-y-1.5">
              <p className="text-sm font-black text-amber-300">الدفع لسه مش متاح</p>
              <p className="text-xs text-gray-400 leading-relaxed">
                بنجهّز طرق الدفع (فودافون كاش / إنستاباي). لحد ما تفتح، حسابك الحالي شغال زي ما هو، ومفيش أي مبلغ هيتخصم.
              </p>
            </div>

            <button
              type="button"
              onClick={() => setIsOpen(false)}
              className="w-full py-3 bg-white/10 hover:bg-white/20 text-white font-bold rounded-xl text-xs transition-all"
            >
              تمام، هرجع بعدين
            </button>
          </div>
        </div>
      )}
    </>
  );
}
