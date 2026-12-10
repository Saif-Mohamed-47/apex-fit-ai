import { notFound } from 'next/navigation';
import LevelPreview from './level';

export const dynamic = 'force-dynamic';

export default async function LevelPreviewPage({
  searchParams,
}: {
  searchParams: Promise<{ state?: string; math?: string }>;
}) {
  if (process.env.NODE_ENV === 'production' && process.env.ALLOW_DESIGN_PREVIEW !== '1') {
    notFound();
  }
  const { state, math } = await searchParams;
  return <LevelPreview state={state === 'estimated' ? 'estimated' : 'measured'} math={math === '1'} />;
}
