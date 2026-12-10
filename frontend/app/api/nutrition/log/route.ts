import { NextResponse } from 'next/server';
import { authenticatedFetch } from '@/lib/api';

// Saves the reviewed items and returns the day's remaining totals.
export async function POST(request: Request) {
  const body = await request.json().catch(() => null);
  const items = Array.isArray(body?.items) ? body.items : [];
  const text = typeof body?.text === 'string' && body.text.trim() ? body.text.trim() : null;

  if (items.length === 0) {
    return NextResponse.json({ detail: 'مفيش أكل نسجّله.' }, { status: 400 });
  }

  const res = await authenticatedFetch('/nutrition/log', {
    method: 'POST',
    body: JSON.stringify(text ? { items, text } : { items }),
  });

  const data = await res.json().catch(() => null);

  if (!res.ok) {
    return NextResponse.json(data ?? { detail: 'مش قادرين نسجّل الأكل دلوقتي.' }, { status: res.status });
  }

  return NextResponse.json(data ?? { ok: true });
}
