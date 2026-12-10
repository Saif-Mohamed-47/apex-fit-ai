import { notFound } from 'next/navigation';
import PricingModal from '@/components/PricingModal';

export const dynamic = 'force-dynamic';

export default function PricingPreviewPage() {
  if (process.env.NODE_ENV === 'production' && process.env.ALLOW_DESIGN_PREVIEW !== '1') {
    notFound();
  }
  return (
    <div className="apx" dir="rtl" lang="ar" style={{ paddingTop: 20 }}>
      <PricingModal defaultOpen />
    </div>
  );
}
