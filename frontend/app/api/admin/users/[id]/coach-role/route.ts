import { NextRequest, NextResponse } from 'next/server';
import { authenticatedFetch } from '@/lib/api';

// Grants or removes the coach role. Signing up only creates trainees, so this
// is how a coach account comes to exist.
export async function POST(req: NextRequest, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const body = await req.json();
  const res = await authenticatedFetch(`/admin/users/${id}/coach-role`, {
    method: 'POST',
    body: JSON.stringify(body),
  });
  const data = await res.json().catch(() => ({}));
  return NextResponse.json(data, { status: res.status });
}
