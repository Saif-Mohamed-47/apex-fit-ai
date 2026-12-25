import { NextRequest } from 'next/server';
import { authenticatedFetch, backendError } from '@/lib/api';

export async function GET(req: NextRequest, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const res = await authenticatedFetch(`/coach/clients/${id}`);
  if (!res.ok) {
    return backendError(res, 'مش قادرين نجيب بيانات المتدرب.');
  }
  const data = await res.json();
  return Response.json(data);
}

export async function DELETE(req: NextRequest, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const res = await authenticatedFetch(`/coach/clients/${id}`, {
    method: 'DELETE',
  });
  if (!res.ok) {
    return backendError(res, 'مش قادرين نشيل المتدرب.');
  }
  const data = await res.json();
  return Response.json(data);
}
