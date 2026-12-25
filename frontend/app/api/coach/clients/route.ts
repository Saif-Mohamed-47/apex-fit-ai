import { authenticatedFetch, backendError } from '@/lib/api';

export async function GET() {
  const res = await authenticatedFetch('/coach/clients');
  if (!res.ok) {
    return backendError(res, 'مش قادرين نجيب قائمة المتدربين.');
  }
  const data = await res.json();
  return Response.json(data);
}
