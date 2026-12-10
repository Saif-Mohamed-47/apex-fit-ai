import { NextRequest, NextResponse } from 'next/server';
import { authenticatedFetch } from '@/lib/api';

export async function PUT(req: NextRequest) {
  const body = await req.json();
  const res = await authenticatedFetch('/users/me/training-profile', {
    method: 'PUT',
    body: JSON.stringify(body),
  });
  const data = await res.json().catch(() => ({}));
  return NextResponse.json(data, { status: res.status });
}
