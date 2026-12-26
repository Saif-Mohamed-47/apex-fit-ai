import { NextResponse } from 'next/server';
import { authenticatedFetch } from '@/lib/api';

// The coach license: the plans, the InstaPay number, and this coach's requests.
export async function GET() {
  const res = await authenticatedFetch('/coach/license-offer');
  const data = await res.json().catch(() => ({}));
  return NextResponse.json(data, { status: res.status });
}
