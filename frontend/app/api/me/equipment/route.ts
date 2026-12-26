import { NextResponse } from 'next/server';
import { authenticatedFetch } from '@/lib/api';

// What the saved equipment value means, plus the catalogue the picker draws.
export async function GET() {
  const res = await authenticatedFetch('/users/me/equipment');
  if (!res.ok) return NextResponse.json({ error: 'Failed to fetch' }, { status: res.status });
  return NextResponse.json(await res.json());
}
