import { notFound } from 'next/navigation';
import DashboardScreen from '@/components/dashboard/DashboardScreen';
import WorkoutSection from '@/components/WorkoutSection';
import { arabicDate, dayAr } from '@/lib/ar';
import pushDay from './push-fixture.json';
import type { ExerciseEntry } from '@/lib/types';

export const dynamic = 'force-dynamic';

// Screenshot / design-review route for the new dashboard.
// Renders the exact same components as /dashboard with a fixed sample user,
// so the screen can be reviewed without a backend + login. Disabled in production.
export default function DesignPreviewPage() {
  if (process.env.NODE_ENV === 'production' && process.env.ALLOW_DESIGN_PREVIEW !== '1') {
    notFound();
  }

  const exercises = pushDay as ExerciseEntry[];
  const split = 'Push/Pull/Legs (Intermediate)';

  return (
    <>
      <DashboardScreen
        vm={{
          name: 'سيف',
          initial: 'س',
          dateLabel: arabicDate(new Date()),
          weight: 78,
          weightDelta: 0,
          day: {
            ...dayAr('Push (Chest/Shoulders/Triceps)'),
            total: exercises.length,
            done: 3,
          },
          nutrition: {
            target: 3071,
            consumed: 1240,
            protein: 156,
            carbs: 308,
            fat: 95,
          },
          remaining: 1831,
        }}
      />

      <div className="apex-dash" dir="rtl" lang="ar">
        <div className="dash-shell">
          <div id="workout-section">
            <div className="dash-section-title">تفاصيل التمرينة</div>
            <WorkoutSection
              schedule={[{ day: 'Push (Chest/Shoulders/Triceps)', exercises: pushDay }]}
              split={split}
              initialDayIndex={0}
            />
          </div>
        </div>
      </div>
    </>
  );
}
