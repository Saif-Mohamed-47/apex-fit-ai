import { NextResponse } from 'next/server';

const BACKEND_URL = process.env.BACKEND_URL || 'http://localhost:8000';

export const dynamic = 'force-dynamic';

/**
 * The keep-alive the daily check calls.
 *
 * It reaches the API's own database, so a 200 means the web app, the API and
 * Postgres are all answering. It needs no login, because the check must not
 * depend on an auth route where a login problem reads as a dead database, and
 * it returns nothing but the flag.
 */
export async function GET() {
  try {
    const res = await fetch(`${BACKEND_URL}/ping`, { cache: 'no-store' });
    const data = await res.json().catch(() => ({}));
    if (!res.ok || data?.ok !== true) {
      return NextResponse.json({ ok: false }, { status: 503, headers: { 'Cache-Control': 'no-store' } });
    }
    return NextResponse.json({ ok: true }, { headers: { 'Cache-Control': 'no-store' } });
  } catch {
    return NextResponse.json({ ok: false }, { status: 503, headers: { 'Cache-Control': 'no-store' } });
  }
}
