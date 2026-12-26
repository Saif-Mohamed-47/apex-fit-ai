import { NextResponse } from 'next/server';
import { authenticatedFetch } from '@/lib/api';

// What this account may use right now. The screens read this instead of
// guessing from a tier string, so a lock always matches the server's answer.
export async function GET() {
  const res = await authenticatedFetch('/me/entitlements');
  const data = await res.json().catch(() => ({}));
  return NextResponse.json(data, { status: res.status });
}
