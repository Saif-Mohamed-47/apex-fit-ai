import { NextResponse } from 'next/server';
import type { NextRequest } from 'next/server';

const ACCESS_COOKIE = 'token';
const REFRESH_COOKIE = 'refresh_token';

// Routes that need a signed-in user. The access token is short lived, so a
// refresh token alone is enough to keep the session (lib/api.ts renews it).
const PROTECTED = ['/dashboard', '/coach', '/onboarding', '/admin'];

export function middleware(request: NextRequest) {
  const { pathname } = request.nextUrl;

  // Next answered a trailing slash on an API route with a 308 before the route
  // ran, so a client had to send the same request twice. Rewriting it to the
  // canonical path serves the handler in one request instead.
  if (pathname.length > 1 && pathname.endsWith('/') && pathname.startsWith('/api/')) {
    const url = request.nextUrl.clone();
    url.pathname = pathname.replace(/\/+$/, '');
    return NextResponse.rewrite(url);
  }

  const hasSession = Boolean(
    request.cookies.get(ACCESS_COOKIE) || request.cookies.get(REFRESH_COOKIE)
  );

  if (PROTECTED.some((prefix) => pathname.startsWith(prefix)) && !hasSession) {
    return NextResponse.redirect(new URL('/auth', request.url));
  }

  if (hasSession && pathname === '/auth') {
    return NextResponse.redirect(new URL('/dashboard', request.url));
  }

  return NextResponse.next();
}

export const config = {
  matcher: ['/dashboard/:path*', '/coach/:path*', '/admin/:path*', '/onboarding', '/auth', '/api/:path*'],
};
