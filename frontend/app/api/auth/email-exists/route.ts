import { NextResponse } from 'next/server';

const BACKEND_URL = process.env.BACKEND_URL || 'http://localhost:8000';

/** Tells the sign-in screen whether an address has an account at all. */
export async function GET(request: Request) {
  const email = new URL(request.url).searchParams.get('email') || '';
  if (!email) return NextResponse.json({ registered: false });

  try {
    const res = await fetch(`${BACKEND_URL}/auth/email-exists?email=${encodeURIComponent(email)}`, {
      cache: 'no-store',
    });
    // If the lookup itself fails, the sign-in screen keeps its neutral wording.
    if (!res.ok) return NextResponse.json({ registered: true });
    const data = await res.json().catch(() => ({}));
    return NextResponse.json({ registered: Boolean(data?.registered) });
  } catch {
    return NextResponse.json({ registered: true });
  }
}
