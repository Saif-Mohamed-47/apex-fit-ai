import { notFound } from 'next/navigation';
import PreviewSession from './session';

export const dynamic = 'force-dynamic';

// Design-review helper: drops a throwaway session cookie so the signed-in
// screens can be screenshotted without a real login. Disabled in production
// unless ALLOW_DESIGN_PREVIEW=1, same as the other preview routes.
export default function PreviewSessionPage() {
  if (process.env.NODE_ENV === 'production' && process.env.ALLOW_DESIGN_PREVIEW !== '1') {
    notFound();
  }

  return <PreviewSession />;
}
