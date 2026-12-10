import { notFound } from 'next/navigation';
import ExportPlanPdfButton from '@/components/ExportPlanPdfButton';
import plan from '../plan-fixture.json';
import type { PdfWorkout, PdfWorkoutDay } from '@/lib/types';

export const dynamic = 'force-dynamic';

export default function ExportPdfPreviewPage() {
  if (process.env.NODE_ENV === 'production' && process.env.ALLOW_DESIGN_PREVIEW !== '1') {
    notFound();
  }
  const workoutData = plan as PdfWorkout & { schedule: PdfWorkoutDay[] };
  return (
    <div className="apx" dir="rtl" lang="ar" style={{ paddingTop: 20 }}>
      <ExportPlanPdfButton
        defaultOpen
        user={{ full_name: 'Saif Saad', email: 'saif@example.com', gender: 'male', weight_kg: 78, height_cm: 178, goal: 'lose_fat', days_per_week: 4 }}
        nutritionData={{ target_calories: 3071, protein_g: 156, carbs_g: 308, fat_g: 95 }}
        workoutData={workoutData}
      />
    </div>
  );
}
