import { NextResponse } from 'next/server';
import { authenticatedFetch } from '@/lib/api';

/** Creates the app profile for a Supabase-authenticated user (idempotent). */
export async function POST(request: Request) {
  const body = await request.json();

  const res = await authenticatedFetch('/auth/profile', {
    method: 'POST',
    body: JSON.stringify(body),
  });

  const data = await res.json().catch(() => ({}));

  if (!res.ok) {
    const detail = data?.detail;
    const message =
      typeof detail === 'string' ? detail : 'معرفناش نعمل الملف الشخصي. جرّب تاني.';
    return NextResponse.json({ error: message }, { status: res.status });
  }

  return NextResponse.json(data);
}
