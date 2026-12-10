import { notFound, redirect } from 'next/navigation';
import { authenticatedFetch } from '@/lib/api';
import ClientAnalytics from './client-analytics';

// The id in the address has to be a client of this coach. Anything else is a 404,
// so a wrong address says so instead of drawing an empty screen.
export default async function Page({ params }: { params: Promise<{ clientId: string }> }) {
  const { clientId } = await params;
  const id = Number(clientId);
  if (!Number.isInteger(id) || id <= 0) notFound();

  // The fetch itself throws when the backend is unreachable, so the call is guarded:
  // the coach then sees our own Arabic screen instead of Next's server error page.
  let res;
  try {
    res = await authenticatedFetch(`/coach/clients/${id}`);
  } catch {
    return <AnalyticsError id={id} />;
  }
  // An expired session goes back to sign-in, not to a "server is down" message.
  if (res.status === 401) redirect('/api/auth/expired');
  // Only a real 404 means the trainee is not there. Anything else is a server
  // problem, and telling a coach their trainee is gone when the API is down is
  // worse than saying the numbers did not load.
  if (res.status === 404) notFound();
  if (!res.ok) {
    return <AnalyticsError id={id} />;
  }

  return <ClientAnalytics />;
}

function AnalyticsError({ id }: { id: number }) {
  return (
    <main className="apx" dir="rtl" lang="ar">
      <div className="mx-auto w-full max-w-[560px] px-[18px] py-16">
        <h1 className="apx-h1">مش قادرين نجيب بيانات المتدرب دلوقتي</h1>
        <p className="apx-sub mt-2">
          السيرفر مش رادّ. المتدرب زي ما هو، بس الأرقام مش ظاهرة. جرّب تحدّث الصفحة، ولو المشكلة كملت
          كلّمنا.
        </p>
        <div className="mt-5 flex items-center gap-5">
          <a href={`/coach/analytics/${id}`} className="apx-link" style={{ textDecoration: 'none' }}>
            جرّب تاني
          </a>
          <a href="/coach/dashboard" className="apx-link" style={{ textDecoration: 'none' }}>
            رجوع للقائمة
          </a>
        </div>
      </div>
    </main>
  );
}
