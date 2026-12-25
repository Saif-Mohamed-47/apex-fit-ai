import { authenticatedFetch, backendError } from '@/lib/api';

export async function GET() {
  const res = await authenticatedFetch('/coach/invite-code', {
    method: 'POST',
  });
  if (!res.ok) {
    return backendError(res, 'مش قادرين نجيب كود الدعوة.');
  }
  const data = await res.json();
  return Response.json(data);
}
