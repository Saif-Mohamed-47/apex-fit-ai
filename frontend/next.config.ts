import type { NextConfig } from "next";

// The app ships no third-party scripts. The policy below still allows inline
// script and style because Next.js puts its own hydration script in the page and
// the screens use inline styles; what it blocks is a script or frame from
// somewhere else, which is the part that turns a stray string into an attack.
const contentSecurityPolicy = [
  "default-src 'self'",
  "script-src 'self' 'unsafe-inline' 'unsafe-eval'",
  "style-src 'self' 'unsafe-inline'",
  "img-src 'self' data: blob: https:",
  "font-src 'self' data:",
  "connect-src 'self' https://*.supabase.co wss://*.supabase.co",
  "form-action 'self'",
  "frame-ancestors 'none'",
  "base-uri 'self'",
  "object-src 'none'",
].join('; ');

const securityHeaders = [
  // A browser that guesses a content type can be talked into running an image
  // as a script; this stops the guess.
  { key: 'X-Content-Type-Options', value: 'nosniff' },
  // Nobody frames the app: that is what clickjacking needs.
  { key: 'X-Frame-Options', value: 'DENY' },
  { key: 'Content-Security-Policy', value: contentSecurityPolicy },
  { key: 'Referrer-Policy', value: 'strict-origin-when-cross-origin' },
  { key: 'Permissions-Policy', value: 'camera=(), microphone=(), geolocation=(), payment=()' },
  { key: 'Strict-Transport-Security', value: 'max-age=63072000; includeSubDomains; preload' },
];

const nextConfig: NextConfig = {
  // The router used to answer a trailing slash with a 308 before the route ran.
  // middleware.ts strips the slash instead, so a POST is served once.
  skipTrailingSlashRedirect: true,
  async headers() {
    return [{ source: '/:path*', headers: securityHeaders }];
  },
};

export default nextConfig;
