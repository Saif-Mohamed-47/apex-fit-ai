import { NextRequest, NextResponse } from 'next/server';
import { authenticatedFetch } from '@/lib/api';

// The cardio block a trainee logs, and today's totals. Same proxy shape as the
// workout log: the browser never holds the API token.

export async function POST(req: NextRequest) {
  const body = await req.json();

  const res = await authenticatedFetch('/cardio-logs/', {
    method: 'POST',
    body: JSON.stringify(body),
  });

  return NextResponse.json(await res.json(), { status: res.status });
}

export async function GET() {
  const res = await authenticatedFetch('/cardio-logs/today');
  if (!res.ok) return NextResponse.json({ error: 'Failed to fetch' }, { status: res.status });
  return NextResponse.json(await res.json());
}
