import { NextRequest, NextResponse } from 'next/server';
import { authenticatedFetch } from '@/lib/api';

export async function GET(req: NextRequest) {
  const search = req.nextUrl.searchParams.get('search') || '';
  const res = await authenticatedFetch(`/admin/users?search=${encodeURIComponent(search)}`);
  const data = await res.json().catch(() => ({}));
  return NextResponse.json(data, { status: res.status });
}
