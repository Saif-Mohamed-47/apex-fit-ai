import { NextResponse } from 'next/server';
import { authenticatedFetch } from '@/lib/api';

// The owner mints license codes here; each one switches on one coach.
export async function GET() {
  const res = await authenticatedFetch('/admin/license-codes');
  const data = await res.json().catch(() => ({}));
  return NextResponse.json(data, { status: res.status });
}

export async function POST(request: Request) {
  const body = await request.json().catch(() => ({}));
  const res = await authenticatedFetch('/admin/license-codes', {
    method: 'POST',
    body: JSON.stringify(body),
  });
  const data = await res.json().catch(() => ({}));
  return NextResponse.json(data, { status: res.status });
}
