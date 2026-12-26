import { NextResponse } from 'next/server';
import { setSessionCookies } from '@/lib/auth';

const BACKEND_URL = process.env.BACKEND_URL || 'http://localhost:8000';

/**
 * Turns a Supabase session created in the browser into httpOnly cookies.
 *
 * The browser never keeps the token where a script can read it after this call;
 * the refresh token stays in a httpOnly cookie too, and lib/api.ts refreshes
 * the access token server-side when it expires.
 */
export async function POST(request: Request) {
  let body: { access_token?: string; refresh_token?: string };
  try {
    body = await request.json();
  } catch {
    return NextResponse.json({ error: 'Invalid request body' }, { status: 400 });
  }

  const accessToken = body.access_token;
  if (!accessToken) {
    return NextResponse.json({ error: 'Missing access_token' }, { status: 400 });
  }

  // Ask the API who this token belongs to before we trust it with a cookie.
  let profileComplete = false;
  let role = 'client';
  let email: string | null = null;

  try {
    const meRes = await fetch(`${BACKEND_URL}/users/me`, {
      headers: { Authorization: `Bearer ${accessToken}` },
      cache: 'no-store',
    });

    if (meRes.ok) {
      const me = await meRes.json();
      profileComplete = true;
      role = me.role || 'client';
      email = me.email || null;
    } else if (meRes.status === 403) {
      // A valid Supabase identity with no app profile yet: send them to onboarding.
      const data = await meRes.json().catch(() => ({}));
      const detail = data?.detail;
      if (detail && typeof detail === 'object') {
        email = detail.email || null;
      }
      profileComplete = false;
    } else if (meRes.status === 401) {
      return NextResponse.json({ error: 'This session is not valid any more.' }, { status: 401 });
    }
  } catch {
    return NextResponse.json({ error: 'Could not reach the API to verify the session.' }, { status: 502 });
  }

  // /users/me carries no admin flag, so the landing screen asks for it here.
  let isAdmin = false;
  if (profileComplete) {
    try {
      const whoRes = await fetch(`${BACKEND_URL}/auth/whoami`, {
        headers: { Authorization: `Bearer ${accessToken}` },
        cache: 'no-store',
      });
      if (whoRes.ok) {
        const who = await whoRes.json();
        isAdmin = Boolean(who?.is_admin);
      }
    } catch {
      // A failed read leaves the visitor on the normal dashboard.
    }
  }

  const res = NextResponse.json({
    success: true,
    profile_complete: profileComplete,
    role,
    email,
    is_admin: isAdmin,
  });
  await setSessionCookies(res, accessToken, body.refresh_token);
  return res;
}
