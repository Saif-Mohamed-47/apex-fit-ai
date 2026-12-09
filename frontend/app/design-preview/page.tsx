import { notFound } from 'next/navigation';
import DashboardScreen from '@/components/dashboard/DashboardScreen';
import WorkoutSection from '@/components/WorkoutSection';
import RestTimer from '@/components/RestTimer';
import WarmUpCalculator from '@/components/WarmUpCalculator';
import FoodSwapWidget from '@/components/FoodSwapWidget';
import MealForm from '@/components/MealForm';
import PricingModal from '@/components/PricingModal';
import ExportPlanPdfButton from '@/components/ExportPlanPdfButton';
import LogoutButton from '@/components/LogoutButton';
import Link from 'next/link';
import { arabicDate, dayAr } from '@/lib/ar';
import pushDay from './push-fixture.json';
import type { ExerciseEntry } from '@/lib/types';

export const dynamic = 'force-dynamic';

// Screenshot / design-review route for the new dashboard.
// Renders the same components as /dashboard with a fixed sample user, so the
// screen can be reviewed without a backend + login. Disabled in production
// unless ALLOW_DESIGN_PREVIEW=1.
export default function DesignPreviewPage() {
  if (process.env.NODE_ENV === 'production' && process.env.ALLOW_DESIGN_PREVIEW !== '1') {
    notFound();
  }

  const exercises = pushDay as ExerciseEntry[];
  const split = 'Push/Pull/Legs (Intermediate)';
  const nutritionData = { target_calories: 3071, protein_g: 156, carbs_g: 308, fat_g: 95 };
  const user = { id: 1, email: 'saif@example.com', full_name: 'سيف سعد', gender: 'male', weight_kg: 78 };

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
              schedule={[{ day: 'Push (Chest/Shoulders/Triceps)', exercises }]}
              split={split}
              initialDayIndex={0}
            />
          </div>

          <div id="tools">
            <div className="dash-section-title">أدوات سريعة</div>
            <div className="dash-tools">
              <RestTimer />
              <WarmUpCalculator />
            </div>
            <FoodSwapWidget />
            <MealForm />
          </div>

          <div className="dash-section-title">إدارة الحساب</div>
          <div className="dash-tools">
            <Link href="/dashboard/check-in" className="dash-row">
              <div className="dash-row-l">
                <b>تحديث تقرير الأسبوع</b>
                وزن، نوم، وطاقة
              </div>
              <div className="dash-row-n">ابدأ</div>
            </Link>
            <PricingModal />
            <ExportPlanPdfButton
              user={user}
              nutritionData={nutritionData}
              workoutData={{ split, schedule: [{ day_name: 'Push', exercises }] }}
            />
            <LogoutButton />
          </div>
        </div>
      </div>
    </>
  );
}
