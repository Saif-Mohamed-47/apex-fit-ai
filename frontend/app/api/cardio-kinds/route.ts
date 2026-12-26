import { NextResponse } from 'next/server';
import { authenticatedFetch } from '@/lib/api';

// The activities the logging screen offers, grouped by where they happen. The
// backend owns the list and the MET behind each one; this only proxies it.
export async function GET() {
  const res = await authenticatedFetch('/cardio-kinds/');
  if (!res.ok) return NextResponse.json({ error: 'Failed to fetch' }, { status: res.status });
  return NextResponse.json(await res.json());
}
