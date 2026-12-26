import { cookies } from 'next/headers';
import { ACCESS_COOKIE, REFRESH_COOKIE, authCookieOptions, ACCESS_MAX_AGE, REFRESH_MAX_AGE } from './auth';

// IMPORTANT: This helper must ONLY be called from server-side contexts
// (Route Handlers, Server Components, Server Actions).
// It relies on 'next/headers' which is not available in Client Components.
const BACKEND_URL = process.env.BACKEND_URL || 'http://localhost:8000';
const SUPABASE_URL = (process.env.NEXT_PUBLIC_SUPABASE_URL || '').replace(/\/$/, '');
const SUPABASE_KEY = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY || '';

/**
 * Trades the refresh token cookie for a fresh Supabase access token.
 *
 * Returns the new access token, or null when there is nothing to refresh with.
 * Called from route handlers only, so it is allowed to write the cookies back.
 */
export async function refreshSupabaseSession(): Promise<string | null> {
import { ACCESS_COOKIE, REFRESH_COOKIE, authCookieOptions, ACCESS_MAX_AGE, REFRESH_MAX_AGE } from './auth';

// IMPORTANT: This helper must ONLY be called from server-side contexts
// (Route Handlers, Server Components, Server Actions).
// It relies on 'next/headers' which is not available in Client Components.
const BACKEND_URL = process.env.BACKEND_URL || 'http://localhost:8000';
const SUPABASE_URL = (process.env.NEXT_PUBLIC_SUPABASE_URL || '').replace(/\/$/, '');
const SUPABASE_KEY = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY || '';

/**
 * Trades the refresh token cookie for a fresh Supabase access token.
 *
 * Returns the new access token, or null when there is nothing to refresh with.
 * Called from route handlers only, so it is allowed to write the cookies back.
 */
export async function refreshSupabaseSession(): Promise<string | null> {
  if (!SUPABASE_URL || !SUPABASE_KEY) return null;

  const cookieStore = await cookies();
  const refreshToken = cookieStore.get(REFRESH_COOKIE)?.value;
  if (!refreshToken) return null;

  try {
    const res = await fetch(`${SUPABASE_URL}/auth/v1/token?grant_type=refresh_token`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        apikey: SUPABASE_KEY,
      },
      body: JSON.stringify({ refresh_token: refreshToken }),
      cache: 'no-store',
    });

    if (!res.ok) {
      return null;
    }

    const data = await res.json();
    if (!data?.access_token) return null;

    cookieStore.set(ACCESS_COOKIE, data.access_token, authCookieOptions(ACCESS_MAX_AGE));
    if (data.refresh_token) {
      cookieStore.set(REFRESH_COOKIE, data.refresh_token, authCookieOptions(REFRESH_MAX_AGE));
    }
    return data.access_token as string;
  } catch {
    return null;
  }
}

async function callBackend(path: string, token: string, options: RequestInit) {
  const headers = new Headers(options.headers || {});
  headers.set('Authorization', `Bearer ${token}`);
  if (!headers.has('Content-Type') && !(options.body instanceof FormData)) {
    headers.set('Content-Type', 'application/json');
  }

  return fetch(`${BACKEND_URL}${path}`, {
    cache: 'no-store',
    ...options,
    headers,
  });
}

/**
 * Calls the API with the user's Supabase access token, refreshing it once when
 * the backend rejects it as expired.
 */
export async function authenticatedFetch(path: string, options: RequestInit = {}) {
  const cookieStore = await cookies();
  let token = cookieStore.get(ACCESS_COOKIE)?.value;

  if (!token) {
    token = (await refreshSupabaseSession()) ?? undefined;
  }

  if (!token) {
    return new Response(JSON.stringify({ error: 'Not authenticated' }), {
      status: 401,
      headers: { 'Content-Type': 'application/json' },
    });
  }

  let response = await callBackend(path, token, options);

  if (response.status === 401) {
    const refreshed = await refreshSupabaseSession();
    if (refreshed) {
      response = await callBackend(path, refreshed, options);
    }
  }

  return response;
}

/**
 * Turns a refused backend call into the JSON error the screens read.
 *
 * The routes used to answer with an English sentence in a plain-text body, which
 * is what a trainee opening a coach route saw. The backend's own message wins
 * when it has one (it is already Arabic); otherwise the caller's fallback does.
 */
export async function backendError(res: Response, fallback: string) {
  const data = await res.json().catch(() => null);
  const detail = data?.detail ?? data?.error;
  // A refusal that carries a code (a shut license, a roster that needs a second
  // yes) keeps it, so the screen can tell "you are not allowed yet" apart from
  // "your session is gone" instead of guessing from the status alone.
  const code =
    detail && typeof detail === 'object' && typeof detail.code === 'string'
      ? (detail.code as string)
      : undefined;
  const sentence = detail && typeof detail === 'object' ? detail.message : detail;
  // The backend's own message is used when it is Arabic; a framework default
  // ("Not authenticated") is English and means nothing to the person reading it.
  const isArabic = typeof sentence === 'string' && /[\u0600-\u06FF]/.test(sentence);
  const message = isArabic ? (sentence as string) : fallback;
  return Response.json(code ? { error: message, code } : { error: message }, { status: res.status });
}
