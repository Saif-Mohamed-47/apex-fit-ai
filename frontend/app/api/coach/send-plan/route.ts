import { NextResponse } from 'next/server';
import { authenticatedFetch } from '@/lib/api';

export async function POST(request: Request) {
  const body = await request.json().catch(() => ({}));
  const clientId = body?.client_id;
  if (!clientId) return NextResponse.json({ detail: 'مفيش متدرب محدد' }, { status: 400 });

  const res = await authenticatedFetch(`/coach/clients/${clientId}/send-plan`, {
    method: 'POST',
    body: JSON.stringify({ note: body?.note || null }),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) return NextResponse.json({ detail: data?.detail }, { status: res.status });
  return NextResponse.json(data);
}
