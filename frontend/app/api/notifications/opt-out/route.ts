import { NextResponse } from 'next/server';
import { authenticatedFetch } from '@/lib/api';

export async function POST() {
  const res = await authenticatedFetch('/notifications/opt-out', { method: 'POST' });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) return NextResponse.json({ detail: data?.detail }, { status: res.status });
  return NextResponse.json(data);
}
