import { NextResponse } from 'next/server';
import { authenticatedFetch } from '@/lib/api';

// The price list, the InstaPay number, and what happened to this account's last
// request. Everything here comes from the backend; the screen invents nothing.
export async function GET() {
  const res = await authenticatedFetch('/payments/plan-offer');
  const data = await res.json().catch(() => ({}));
  return NextResponse.json(data, { status: res.status });
}
