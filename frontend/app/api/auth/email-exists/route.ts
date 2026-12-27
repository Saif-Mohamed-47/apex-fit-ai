import { NextResponse } from 'next/server';

const BACKEND_URL = process.env.BACKEND_URL || 'http://localhost:8000';

/**
 * Tells the sign-in screen whether an address has an account at all.
 *
 * That answer is an oracle: asked about any address, it says whether the person
 * behind it uses the app. So it is limited to five lookups a minute per client,
 * and every answer takes at least the same short time, because a quick "no" and
 * a slow "yes" would leak the same fact the limit is there to protect. A client
 * over the limit gets a bare 429 with no `registered` field, which leaves the
 * screen on its neutral wording instead of telling anyone an address is unknown.
 */

const LIMIT = 5;
const WINDOW_MS = 60_000;
// The lookup itself takes a few milliseconds, which is enough to tell a hit from
// a miss, so every answer is held to this floor.
const ANSWER_FLOOR_MS = 400;

// In memory, like the API's own limiter: the container runs one web process.
const hits = new Map<string, number[]>();

function clientIp(request: Request): string {
  const forwarded = request.headers.get('x-forwarded-for') || '';
  if (forwarded) return forwarded.split(',')[0].trim();
  return request.headers.get('x-real-ip') || 'unknown';
}

function underLimit(ip: string): boolean {
  const now = Date.now();
  const recent = (hits.get(ip) || []).filter((at) => now - at < WINDOW_MS);

  if (recent.length >= LIMIT) {
    hits.set(ip, recent);
    return false;
  }

  recent.push(now);
  hits.set(ip, recent);

  // Without this the map keeps an entry for every address that ever asked.
  if (hits.size > 5_000) {
    for (const [key, times] of hits) {
      if (!times.some((at) => now - at < WINDOW_MS)) hits.delete(key);
    }
  }
  return true;
}

/**
 * True when the address has an account. An unreachable API answers true, which
 * keeps the screen's neutral "wrong password" wording instead of claiming the
 * address is unknown.
 */
async function hasAccount(email: string): Promise<boolean> {
  try {
    const res = await fetch(`${BACKEND_URL}/auth/email-exists?email=${encodeURIComponent(email)}`, {
      cache: 'no-store',
    });
    if (!res.ok) return true;
    const data = await res.json().catch(() => ({}));
    return Boolean(data?.registered);
  } catch {
    return true;
  }
}

const wait = (ms: number) =>
  new Promise<void>((resolve) => {
    setTimeout(resolve, ms);
  });

export async function GET(request: Request) {
  if (!underLimit(clientIp(request))) {
    return NextResponse.json(
      { error: 'too_many_requests' },
      { status: 429, headers: { 'Retry-After': '60', 'Cache-Control': 'no-store' } },
    );
  }

  const email = (new URL(request.url).searchParams.get('email') || '').trim();
  const startedAt = Date.now();
  const registered = email ? await hasAccount(email) : false;

  const spent = Date.now() - startedAt;
  if (spent < ANSWER_FLOOR_MS) await wait(ANSWER_FLOOR_MS - spent);

  return NextResponse.json({ registered }, { headers: { 'Cache-Control': 'no-store' } });
}
