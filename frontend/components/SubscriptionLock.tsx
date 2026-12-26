'use client';

import Link from 'next/link';

/**
 * A paid feature that this account cannot use yet.
 *
 * The rule is the server's: this card only explains the refusal it received.
 * It replaces the feature instead of hiding it, so a free account sees what the
 * plan would open and has one button to act on.
 */
export default function SubscriptionLock({
  title,
  message,
  planId,
  priceEgp,
  requiredLabel,
  compact = false,
}: {
  title: string;
  message?: string;
  planId?: string | null;
  priceEgp?: number | null;
  requiredLabel?: string | null;
  compact?: boolean;
}) {
  return (
    <div
      className={`rounded-2xl border border-[#F0531B]/30 bg-[#FFF7F3] ${compact ? 'p-3' : 'p-4'} space-y-2`}
      dir="rtl"
      lang="ar"
    >
      <div className="flex items-start gap-2">
        <span className="text-[15px] leading-none mt-0.5">🔒</span>
        <div className="min-w-0">
          <p className="text-[12.5px] font-black text-[#131316]">{title}</p>
          <p className="text-[11.5px] text-[#6B6B74] mt-1 leading-relaxed">
            {message ||
              `الميزة دي في باقة ${requiredLabel || 'مدفوعة'}${priceEgp ? ` بـ ${priceEgp} جنيه في الشهر` : ''}.`}
          </p>
        </div>
      </div>
      <Link
        href={`/pay${planId ? `?plan=${planId}` : ''}`}
        className="inline-block px-4 py-2 rounded-xl bg-[#F0531B] hover:bg-[#d94815] text-white font-black text-[11.5px]"
      >
        اشترك وفعّلها
      </Link>
    </div>
  );
}
