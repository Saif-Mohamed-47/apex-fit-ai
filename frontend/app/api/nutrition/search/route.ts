import { NextResponse } from 'next/server';
import { authenticatedFetch } from '@/lib/api';

export async function GET(request: Request) {
  const { searchParams } = new URL(request.url);
  const q = (searchParams.get('q') || '').trim();

  const res = await authenticatedFetch(`/nutrition/search?q=${encodeURIComponent(q)}`);

  const data = await res.json().catch(() => null);

  if (!res.ok) {
    return NextResponse.json(data ?? { detail: 'البحث مش شغال دلوقتي.' }, { status: res.status });
  }

  return NextResponse.json(data);
}
