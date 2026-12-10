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
import type { LevelDetail, NutritionTarget, WeightResult } from '@/components/LevelNutritionPanel';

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

  const level: LevelDetail = {
    level: 'beginner',
    basis: 'time+strength',
    time_level: 'beginner',
    strength_level: 'intermediate',
    one_rep_max_kg: { squat: 163.3 },
    sessions_per_week: 0.25,
    days_since_last_session: 0,
    notes: [],
  };

  const nutritionTarget: NutritionTarget = {
    protein_g: 181, carbs_g: 221, fat_g: 60, target_calories: 2148,
    calculation: {
      formula: 'Mifflin-St Jeor', bmr: 1829, lifestyle_activity: 'mixed', lifestyle_factor: 1.3,
      lifestyle_kcal_per_day: 2378, training_met: 6.0, training_session_minutes: 60,
      training_days_per_week: 4, training_kcal_per_session: 519, training_kcal_per_day: 297,
      estimated_tdee: 2674, measured_expenditure_kcal: 2601, tdee: 2601,
      expenditure_source: 'measured', goal: 'lose_fat', level: 'beginner',
      rate_of_change_pct_per_week: 0.5, rate_of_change_kg_per_week: 0.41,
      goal_adjustment_kcal: -453, calorie_floor_kcal: 1200, calorie_floor_applied: true,
      protein_g_per_kg: 2.2, protein_capped: false, fat_g_per_kg: 0.73, fat_floor_g: 41,
      fat_ceiling_g: 82, carb_floor_g: 165, carbs_g_per_kg: 2.68, carbs_are_remainder: true,
      calories_from_macros: 2148,
    },
    notes: [],
    is_custom_coach_override: false,
    measured_expenditure: {
      available: true, expenditure_kcal: 2601, confidence: 'medium',
      confidence_note: 'الرقم ده محسوب من وزنك وأكلك، بس البيانات لسه قليلة شوية، فخُده كتقدير قريب مش رقم مظبوط لآخر كالوري.',
      window_days: 21, span_days: 18, weight_entries: 5, weight_entries_excluded: 0,
      intake_days: 15, intake_days_excluded: 0, mean_intake_kcal: 2100,
      weight_change_kg: -1.2, weight_change_per_week_kg: -0.46, missing: [], notes: [],
    },
  };

  // Preview stand-in for the server action: answers like the API does.
  const previewLogWeight = async (): Promise<WeightResult> => ({
    ok: false,
    detail: 'الرقم ده بعيد عن آخر قياس (81.4 كجم يوم 6 ديسمبر) بفارق 12.6 كجم، والقياس مااتسجّلش. راجع الرقم أو الميزان الأول.',
  });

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
        level={level}
        nutritionTarget={nutritionTarget}
        onLogWeight={previewLogWeight}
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
