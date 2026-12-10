import { NextResponse } from 'next/server';
import { authenticatedFetch } from '@/lib/api';

// The activation screen: price, where to transfer, and what happens next.
export async function POST() {
  const res = await authenticatedFetch('/coach/activate', { method: 'POST' });
  const data = await res.json().catch(() => ({}));
  return NextResponse.json(data, { status: res.status });
}
