import { NextResponse } from 'next/server';
import { authenticatedFetch } from '@/lib/api';

/**
 * Spending a license code: one code, one coach, once.
 *
 * The backend does the checking; this route only carries the code there, so the
 * code is never trusted or remembered in the browser.
 */
export async function POST(request: Request) {
  let body: { code?: string };
  try {
    body = await request.json();
  } catch {
    return NextResponse.json({ error: 'الكود مش مقروء.' }, { status: 400 });
  }

  const res = await authenticatedFetch('/coach/license/redeem', {
    method: 'POST',
    body: JSON.stringify({ code: (body.code || '').trim() }),
  });
  const data = await res.json().catch(() => ({}));
  return NextResponse.json(data, { status: res.status });
}
