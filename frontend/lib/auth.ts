import { NextResponse } from 'next/server';

export const ACCESS_COOKIE = 'token';
export const REFRESH_COOKIE = 'refresh_token';

/** The Supabase access token lives one hour; the refresh token lasts a month. */
export const ACCESS_MAX_AGE = 60 * 60;
export const REFRESH_MAX_AGE = 60 * 60 * 24 * 30;

export function authCookieOptions(maxAge: number) {
  return {
    httpOnly: true,
    secure: process.env.NODE_ENV === 'production',
    // 'lax', not 'strict': a signed-in person who opens a dashboard link from
    // WhatsApp or an email arrives on a cross-site navigation, and 'strict'
    // would hide the cookie on that first request and bounce them to /auth.
    sameSite: 'lax' as const,
    path: '/',
    maxAge,
  };
}

export async function setAuthCookie(res: NextResponse, accessToken: string) {
  res.cookies.set(ACCESS_COOKIE, accessToken, authCookieOptions(ACCESS_MAX_AGE));
}

export async function setSessionCookies(
  res: NextResponse,
  accessToken: string,
  refreshToken?: string | null
) {
  setAuthCookie(res, accessToken);
  if (refreshToken) {
    res.cookies.set(REFRESH_COOKIE, refreshToken, authCookieOptions(REFRESH_MAX_AGE));
  }
}

export async function clearAuthCookies(res: NextResponse) {
  res.cookies.delete(ACCESS_COOKIE);
  res.cookies.delete(REFRESH_COOKIE);
}
