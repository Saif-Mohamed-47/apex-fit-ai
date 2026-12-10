import { NextResponse } from 'next/server';
import { authenticatedFetch } from '@/lib/api';

// Egyptian-Arabic free text -> food items. The backend owns the parsing and
// the calorie numbers; this route only forwards the text.
export async function POST(request: Request) {
  const body = await request.json().catch(() => null);
  const text = typeof body?.text === 'string' ? body.text : '';

  if (!text.trim()) {
    return NextResponse.json({ detail: 'اكتب أكلت إيه الأول.' }, { status: 400 });
  }

  const res = await authenticatedFetch('/nutrition/parse', {
    method: 'POST',
    body: JSON.stringify({ text }),
  });

  const data = await res.json().catch(() => null);

  if (!res.ok) {
    return NextResponse.json(data ?? { detail: 'مش قادرين نحلّل الكلام دلوقتي.' }, { status: res.status });
  }

  return NextResponse.json(data);
}
