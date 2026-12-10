import { NextResponse } from 'next/server';
import { authenticatedFetch } from '@/lib/api';

export async function GET() {
  const res = await authenticatedFetch('/admin/activations');
  const data = await res.json().catch(() => ({}));
  return NextResponse.json(data, { status: res.status });
}
