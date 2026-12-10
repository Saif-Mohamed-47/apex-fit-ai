import { notFound } from 'next/navigation';
import FormGuidePreview from './form-guide';

export const dynamic = 'force-dynamic';

export default async function FormGuidePreviewPage({
  searchParams,
}: {
  searchParams: Promise<{ name?: string }>;
}) {
  if (process.env.NODE_ENV === 'production' && process.env.ALLOW_DESIGN_PREVIEW !== '1') {
    notFound();
  }
  const { name } = await searchParams;
  return <FormGuidePreview name={name || 'Bench Press'} />;
}
