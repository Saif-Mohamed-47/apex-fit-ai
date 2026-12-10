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
  if (!res.ok) notFound();

  return <ClientAnalytics />;
}
