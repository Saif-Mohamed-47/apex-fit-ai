import { notFound } from 'next/navigation';
import { authenticatedFetch } from '@/lib/api';
import ClientAnalytics from './client-analytics';

// The id in the address has to be a client of this coach. Anything else is a 404,
// so a wrong address says so instead of drawing an empty screen.
export default async function Page({ params }: { params: Promise<{ clientId: string }> }) {
  const { clientId } = await params;
  const id = Number(clientId);
  if (!Number.isInteger(id) || id <= 0) notFound();

  const res = await authenticatedFetch(`/coach/clients/${id}`);
  // Only a real 404 means the trainee is not there. Anything else is a server
  // problem, and telling a coach their trainee is gone when the API is down is
  // worse than saying the numbers did not load.
  if (res.status === 404) notFound();
  if (!res.ok) {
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
              رجوع للستة
            </a>
          </div>
        </div>
      </main>
    );
  }

  return <ClientAnalytics />;
}
