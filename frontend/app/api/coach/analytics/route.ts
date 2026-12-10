import { NextResponse } from 'next/server';
import { authenticatedFetch } from '@/lib/api';

export async function GET(request: Request) {
  const clientId = new URL(request.url).searchParams.get('client_id');
  const path = clientId ? `/coach/clients/${clientId}/analytics` : '/coach/analytics';
  const res = await authenticatedFetch(path);
  if (!res.ok) return NextResponse.json({ error: 'Failed to load' }, { status: res.status });
  return NextResponse.json(await res.json());
}
