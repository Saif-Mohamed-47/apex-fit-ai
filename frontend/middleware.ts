import { NextResponse } from 'next/server';
import type { NextRequest } from 'next/server';

const ACCESS_COOKIE = 'token';
const REFRESH_COOKIE = 'refresh_token';

// Routes that need a signed-in user. The access token is short lived, so a
// refresh token alone is enough to keep the session (lib/api.ts renews it).
const PROTECTED = ['/dashboard', '/coach', '/onboarding', '/admin'];

export function middleware(request: NextRequest) {
  const { pathname } = request.nextUrl;

  // Next answered a trailing slash with a 308 before the route ran, so a client
  // had to send the same request twice (a POST to /api/workout-logs/ cost an
  // extra round trip). The redirect is turned off in next.config and the slash
  // is stripped here instead, which serves the same page or handler in one
  // request.
  if (pathname.length > 1 && pathname.endsWith('/')) {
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
  // Every page and API route, minus the build output and static files, so a
  // trailing slash is handled the same way everywhere.
  matcher: ['/((?!_next/static|_next/image|favicon.ico|.*\\.(?:png|jpg|jpeg|svg|ico|webp|woff2?)$).*)'],
};
