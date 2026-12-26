import { NextRequest, NextResponse } from 'next/server';
import { authenticatedFetch } from '@/lib/api';

export async function GET() {
  const res = await authenticatedFetch('/coach/license-requests');
  const data = await res.json().catch(() => ({}));
  return NextResponse.json(data, { status: res.status });
}

/**
 * The transfer proof goes up as multipart: the plan and the image in one body.
 *
 * The route does not look at the file and does not carry a price: the API reads
 * the type from the bytes and the amount from its own price list, so a client
 * cannot buy a year for the price of a month.
 */
export async function POST(req: NextRequest) {
  const form = await req.formData().catch(() => null);
  if (!form) {
    return NextResponse.json({ detail: 'الطلب مش مكتمل. جرّب تاني.' }, { status: 400 });
  }

  const res = await authenticatedFetch('/coach/license-requests', {
    method: 'POST',
    body: form,
  });
  const data = await res.json().catch(() => ({}));
  return NextResponse.json(data, { status: res.status });
}
