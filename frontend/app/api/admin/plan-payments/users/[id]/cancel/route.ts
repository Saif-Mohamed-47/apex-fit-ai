import { NextRequest, NextResponse } from 'next/server';
import { authenticatedFetch } from '@/lib/api';

export async function POST(
  req: NextRequest,
  { params }: { params: Promise<{ id: string }> }
) {
  const { id } = await params;
  const body = await req.json().catch(() => ({}));
  const res = await authenticatedFetch(
    `/admin/plan-payments/users/${encodeURIComponent(id)}/cancel`,
    { method: 'POST', body: JSON.stringify({ reason: body?.reason ?? '' }) }
  );
  const data = await res.json().catch(() => ({}));
  return NextResponse.json(data, { status: res.status });
}
