import { NextResponse } from 'next/server';
import { authenticatedFetch } from '@/lib/api';

// One code per trainee: GET lists the coach's own codes, POST mints a new one.
export async function GET() {
  const res = await authenticatedFetch('/coach/invites');
  const data = await res.json().catch(() => ({}));
  return NextResponse.json(data, { status: res.status });
}

export async function POST() {
  const res = await authenticatedFetch('/coach/invites', { method: 'POST' });
  const data = await res.json().catch(() => ({}));
  return NextResponse.json(data, { status: res.status });
}
