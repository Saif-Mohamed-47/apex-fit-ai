import { NextResponse } from 'next/server';
import type { NextRequest } from 'next/server';

const ACCESS_COOKIE = 'token';
const REFRESH_COOKIE = 'refresh_token';

// Routes that need a signed-in user. The access token is short lived, so a
// refresh token alone is enough to keep the session (lib/api.ts renews it).
const PROTECTED = ['/dashboard', '/coach', '/onboarding', '/admin', '/pay'];

export function middleware(request: NextRequest) {
  const requested = request.nextUrl.pathname;
  // Next answered a trailing slash with a 308 before the route ran, so a client
  // had to send the same request twice (a POST to /api/workout-logs/ cost an
  // extra round trip). The redirect is off in next.config and the slash is
  // handled here instead. The path is normalized first and every check below
  // runs on the normalized path, so "/dashboard/" is still gated exactly like
  // "/dashboard".
  const pathname =
    requested.length > 1 && requested.endsWith('/') ? requested.replace(/\/+$/, '') : requested;

  const hasSession = Boolean(
    request.cookies.get(ACCESS_COOKIE) || request.cookies.get(REFRESH_COOKIE)
  );

  if (PROTECTED.some((prefix) => pathname.startsWith(prefix)) && !hasSession) {
    return NextResponse.redirect(new URL('/auth', request.url));
  }

  if (hasSession && pathname === '/auth') {
    return NextResponse.redirect(new URL('/dashboard', request.url));
  }

  if (pathname !== requested) {
    const url = request.nextUrl.clone();
    url.pathname = pathname;
    return NextResponse.rewrite(url);
  }

  return NextResponse.next();
}

export const config = {
  // Every page and API route, minus the build output and static files, so a
  // trailing slash is handled the same way everywhere.
  matcher: ['/((?!_next/static|_next/image|favicon.ico|.*\\.(?:png|jpg|jpeg|svg|ico|webp|woff2?)$).*)'],
};
