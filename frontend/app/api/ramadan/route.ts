import { NextResponse } from 'next/server';
import { authenticatedFetch } from '@/lib/api';

export async function GET() {
  const res = await authenticatedFetch('/ramadan/');
  if (!res.ok) return NextResponse.json({ error: 'Failed to load' }, { status: res.status });
  return NextResponse.json(await res.json());
}

export async function PUT(request: Request) {
  const body = await request.json();
  const res = await authenticatedFetch('/ramadan/', {
    method: 'PUT',
    body: JSON.stringify(body),
  });
  const data = await res.json().catch(() => ({}));
  // The server's own sentence (a bad time, a fast that is too long) goes back
  // to the screen as it was written: it knows what went wrong.
  if (!res.ok) return NextResponse.json({ detail: data?.detail }, { status: res.status });
  return NextResponse.json(data);
}

export async function DELETE() {
  const res = await authenticatedFetch('/ramadan/', { method: 'DELETE' });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) return NextResponse.json({ detail: data?.detail }, { status: res.status });
  return NextResponse.json(data);
}
