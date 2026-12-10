import { NextResponse } from 'next/server';
import type { NextRequest } from 'next/server';
import { clearAuthCookies } from '@/lib/auth';

/**
 * Where a server component sends a request whose session the API rejected.
 * The auth middleware bounces /auth back to /dashboard while a session cookie
 * exists, so the cookie has to go first: clear it, then land on sign-in.
 */
export async function GET(request: NextRequest) {
  const res = NextResponse.redirect(new URL('/auth', request.url));
  await clearAuthCookies(res);
  return res;
}
