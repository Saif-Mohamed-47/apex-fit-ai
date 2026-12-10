import { NextResponse } from 'next/server';
import { authenticatedFetch } from '@/lib/api';

export async function GET() {
  const res = await authenticatedFetch('/admin/users.csv');
  if (!res.ok) return NextResponse.json({ error: 'Failed to export' }, { status: res.status });
  const csv = await res.text();
  return new NextResponse(csv, {
    status: 200,
    headers: {
      'Content-Type': 'text/csv; charset=utf-8',
      'Content-Disposition': 'attachment; filename="apex-fit-users.csv"',
    },
  });
}
