import { redirect } from 'next/navigation';
import { authenticatedFetch } from '@/lib/api';
import PlanPayScreen from '@/components/PlanPayScreen';

export const dynamic = 'force-dynamic';

/**
 * The payment screen. Server-rendered so the price, the number and this
 * account's own requests come from the API with the session, never from a
 * client-side guess.
 */
export default async function PayPage({
  searchParams,
}: {
  searchParams: Promise<{ plan?: string }>;
}) {
  const { plan } = await searchParams;

  let offer = null;
  let user = null;
  let signedOut = false;
  try {
    const [offerRes, userRes] = await Promise.all([
      authenticatedFetch('/payments/plan-offer'),
      authenticatedFetch('/users/me'),
    ]);
    signedOut = offerRes.status === 401;
    if (offerRes.ok) offer = await offerRes.json();
    if (userRes.ok) user = await userRes.json();
  } catch {
    offer = null;
  }

  // redirect() throws on purpose, so it stays outside the try: inside, the
  // catch would swallow the redirect and show an error page instead.
  if (signedOut) {
    redirect('/auth');
  }

  if (!offer) {
    return (
      <div className="min-h-screen flex items-center justify-center p-6" dir="rtl" lang="ar">
        <div className="rounded-2xl border border-[#E9E9EB] bg-white p-6 text-center space-y-2">
          <p className="font-black text-[#131316]">مش قادرين نفتح صفحة الدفع دلوقتي.</p>
          <p className="text-[12px] text-[#6B6B74]">جرّب تحدّث الصفحة بعد شوية.</p>
        </div>
      </div>
    );
  }

  return <PlanPayScreen offer={offer} initialPlan={plan || ''} gender={user?.gender} />;
}
