import { NextRequest, NextResponse } from 'next/server';
import { authenticatedFetch } from '@/lib/api';

export async function GET() {
  const res = await authenticatedFetch('/payments/plan-requests');
  const data = await res.json().catch(() => ({}));
  return NextResponse.json(data, { status: res.status });
}

/**
 * The transfer proof goes up as multipart: the image and the plan in one body.
 *
 * The route does not look at the file: size and type are checked by the API
 * from the bytes themselves, so a client cannot talk its way past the rule.
 */
export async function POST(req: NextRequest) {
  const form = await req.formData().catch(() => null);
  if (!form) {
    return NextResponse.json({ detail: 'الطلب مش مكتمل. جرّب تاني.' }, { status: 400 });
  }

  const res = await authenticatedFetch('/payments/plan-requests', {
    method: 'POST',
    body: form,
  });
  const data = await res.json().catch(() => ({}));
  return NextResponse.json(data, { status: res.status });
}
