import { notFound } from 'next/navigation';
import '@/app/dashboard/dashboard.css';
import WorkoutLogger from '@/components/WorkoutLogger';
import ProgressChart from '@/components/ProgressChart';

export const dynamic = 'force-dynamic';

// Design-review route: the logging card and the progress chart as they appear
// inside an exercise card on the dashboard, with a fixed exercise so both
// states can be screenshotted without a click.
export default function ExerciseLoggingPreviewPage() {
  if (process.env.NODE_ENV === 'production' && process.env.ALLOW_DESIGN_PREVIEW !== '1') {
    notFound();
  }
  return (
    <div className="apx" dir="rtl" lang="ar">
      <div className="mx-auto max-w-2xl px-3 py-5">
        <div className="bg-[#F4F4F5] p-4 rounded-2xl space-y-3">
          <WorkoutLogger exercise_name="Bench Press" />
          <ProgressChart exercise_name="Bench Press" />
        </div>
      </div>
    </div>
  );
}
