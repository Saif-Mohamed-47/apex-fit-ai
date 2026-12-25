import { NextRequest } from 'next/server';
import { authenticatedFetch, backendError } from '@/lib/api';

export async function GET() {
  const res = await authenticatedFetch('/check-ins/');
  if (!res.ok) {
    return backendError(res, 'مش قادرين نجيب الفحوصات الأسبوعية.');
  }
  const data = await res.json();
  return Response.json(data);
}

export async function POST(req: NextRequest) {
  const body = await req.json();
  const res = await authenticatedFetch('/check-ins/', {
    method: 'POST',
    body: JSON.stringify(body),
  });

  const payload = await res.json().catch(() => null);

  if (!res.ok) {
    // Pass the backend's own message through: a rejected check-in usually
    // explains why (for example a weight that jumps too far from the last one),
    // and the screen shows that sentence as-is instead of a generic failure.
    return Response.json(payload ?? { detail: 'مش قادرين نستقبل التقرير دلوقتي. جرّب تاني.' }, {
      status: res.status,
    });
  }

  return Response.json(payload, { status: 201 });
}
