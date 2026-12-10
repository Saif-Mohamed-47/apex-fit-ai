import { NextRequest, NextResponse } from 'next/server';
import { authenticatedFetch } from '@/lib/api';

export async function GET() {
  const res = await authenticatedFetch('/weight-entries/?limit=30');
  if (!res.ok) {
    return NextResponse.json({ detail: 'Failed to load weight entries' }, { status: res.status });
  }
  return NextResponse.json(await res.json());
}

export async function POST(req: NextRequest) {
  const body = await req.json();
  const res = await authenticatedFetch('/weight-entries/', {
    method: 'POST',
    body: JSON.stringify(body),
  });
  return NextResponse.json(await res.json(), { status: res.status });
}
