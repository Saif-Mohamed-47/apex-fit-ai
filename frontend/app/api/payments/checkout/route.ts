import { NextResponse } from 'next/server';
import { authenticatedFetch } from '@/lib/api';

export async function POST(req: Request) {
  const body = await req.json();
  const res = await authenticatedFetch('/payments/checkout', {
    method: 'POST',
    body: JSON.stringify(body),
  });

  // Payments are not open yet: pass the backend's own message through instead of a
  // generic failure, so the user is told the truth.
  let detail = 'الدفع مش متاح حالياً.';
  try {
    const data = await res.json();
    if (data?.detail) detail = data.detail;
  } catch {
    // keep the default message
  }

  return NextResponse.json({ error: detail }, { status: res.status });
}
