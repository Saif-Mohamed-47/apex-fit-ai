import { NextResponse } from 'next/server';
import { authenticatedFetch, backendError } from '@/lib/api';

/**
 * Turning a coach account back into a trainee account.
 *
 * Someone who picked the wrong account type at signup should not be stuck with
 * a coach account they never wanted. The backend does the switching and the
 * cleanup; this route only carries the confirmation through, because a coach
 * with a roster is asked twice.
 */
export async function POST(request: Request) {
  let body: { confirm?: boolean };
  try {
    body = await request.json();
  } catch {
    body = {};
  }

  const res = await authenticatedFetch('/coach/step-down', {
    method: 'POST',
    body: JSON.stringify({ confirm: !!body.confirm }),
  });
  if (!res.ok) {
    return backendError(res, 'مش قادرين نحوّل حسابك دلوقتي. جرّب تاني.');
  }
  const data = await res.json().catch(() => ({}));
  return NextResponse.json(data);
}
