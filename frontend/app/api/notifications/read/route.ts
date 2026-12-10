import { NextResponse } from 'next/server';
import { authenticatedFetch } from '@/lib/api';

// TODO(backend): the API is getting a mark-read endpoint. This proxies the shape we expect:
// POST /notifications/read with { ids: number[] | null }, where null means every message.
// Until it exists this route answers with whatever the API says, and the screen keeps its
// own state, so nothing breaks. Remove this note when the endpoint lands.
export async function POST(request: Request) {
  const body = await request.json().catch(() => ({}));
  const ids = Array.isArray(body?.ids) ? (body.ids as number[]) : null;

  const res = await authenticatedFetch('/notifications/read', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ ids }),
  });

  const data = await res.json().catch(() => ({}));
  return NextResponse.json(data, { status: res.status });
}
