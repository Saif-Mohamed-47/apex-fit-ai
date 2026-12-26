import { NextRequest } from 'next/server';
import { authenticatedFetch } from '@/lib/api';

/**
 * The screenshot itself, streamed through the session's token.
 *
 * The image never becomes a public file: the API decides who may read it (its
 * owner or an admin), and this route only carries the bytes back with no-store
 * so a shared device does not keep someone's transfer on disk.
 */
export async function GET(
  _req: NextRequest,
  { params }: { params: Promise<{ id: string }> }
) {
  const { id } = await params;
  const res = await authenticatedFetch(`/payments/plan-requests/${encodeURIComponent(id)}/proof`);

  if (!res.ok) {
    return new Response(null, { status: res.status });
  }

  return new Response(res.body, {
    status: 200,
    headers: {
      'Content-Type': res.headers.get('content-type') || 'application/octet-stream',
      'Cache-Control': 'no-store',
    },
  });
}
