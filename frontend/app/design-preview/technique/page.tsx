import { notFound } from 'next/navigation';
import TechniquePreview from './technique';

export const dynamic = 'force-dynamic';

export default async function TechniquePreviewPage({
  searchParams,
}: {
  searchParams: Promise<{ name?: string; variant?: string }>;
}) {
  if (process.env.NODE_ENV === 'production' && process.env.ALLOW_DESIGN_PREVIEW !== '1') {
    notFound();
  }
  const { name, variant } = await searchParams;
  return <TechniquePreview name={name || 'Bench Press'} variant={(variant as 'dumbbell' | 'machine') || null} />;
}
