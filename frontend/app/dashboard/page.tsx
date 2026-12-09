import { redirect } from 'next/navigation';
import { authenticatedFetch } from '@/lib/api';
import WorkoutSection from '@/components/WorkoutSection';
import RestTimer from '@/components/RestTimer';
import WarmUpCalculator from '@/components/WarmUpCalculator';
import FoodSwapWidget from '@/components/FoodSwapWidget';
import MealForm from '@/components/MealForm';
import ChatWidget from '@/components/ChatWidget';
import ExportPlanPdfButton from '@/components/ExportPlanPdfButton';
import PricingModal from '@/components/PricingModal';
import LogoutButton from '@/components/LogoutButton';
import Link from 'next/link';
import DashboardScreen, { DashboardViewModel } from '@/components/dashboard/DashboardScreen';
import { arabicDate, dayAr, firstName } from '@/lib/ar';
import type { CheckInRecord, ExerciseEntry, MealEntry, ScheduleDay } from '@/lib/types';

export const dynamic = 'force-dynamic';

async function getDashboardData() {
  const today = new Date().toLocaleDateString('en-CA');

  const [workoutRes, mealsRes, nutritionRes, userRes, checkInsRes] = await Promise.all([
    authenticatedFetch('/workout-recommendation/'),
    authenticatedFetch(`/meals/?date=${today}`),
    authenticatedFetch('/nutrition-target/'),
    authenticatedFetch('/users/me'),
    authenticatedFetch('/check-ins/'),
  ]);

  const workoutData = workoutRes.ok ? await workoutRes.json() : null;
  const meals: MealEntry[] = mealsRes.ok ? await mealsRes.json() : [];
  const nutritionData = nutritionRes.ok ? await nutritionRes.json() : null;
  const user = userRes.ok ? await userRes.json() : null;
  const checkIns: CheckInRecord[] = checkInsRes.ok ? await checkInsRes.json() : [];

  return { workoutData, meals, nutritionData, user, checkIns };
}

/**
 * How many of today's exercises already have a set logged today.
 * The backend only exposes per-exercise history, so we ask for the newest
 * log of each exercise of today's session (limit=1) and compare the date.
 */
async function countExercisesDoneToday(exercises: ExerciseEntry[]): Promise<number> {
  if (!exercises.length) return 0;
  const today = new Date().toLocaleDateString('en-CA');

  const results = await Promise.all(
    exercises.map(async (exercise) => {
      try {
        const res = await authenticatedFetch(
          `/workout-logs/history/${encodeURIComponent(exercise.exercise_name)}?limit=1`
        );
        if (!res.ok) return false;
        const logs = await res.json();
        if (!Array.isArray(logs) || logs.length === 0) return false;
        return new Date(logs[0].logged_at).toLocaleDateString('en-CA') === today;
      } catch {
        return false;
      }
    })
  );

  return results.filter(Boolean).length;
}

export default async function DashboardPage() {
  const { workoutData, meals, nutritionData, user, checkIns } = await getDashboardData();

  if (user?.role === 'coach') {
    redirect('/coach/dashboard');
  }

  const mealList: MealEntry[] = Array.isArray(meals) ? meals : [];
  const checkInList: CheckInRecord[] = Array.isArray(checkIns) ? checkIns : [];

  const schedule: ScheduleDay[] = Array.isArray(workoutData?.schedule) ? workoutData.schedule : [];
  const focusDay: ScheduleDay | null = schedule[workoutData?.today_focus_index ?? 0] ?? null;
  const exercises: ExerciseEntry[] = focusDay?.exercises ?? [];
  const totalExercises = exercises.length;
  const doneExercises = await countExercisesDoneToday(exercises);

  const totalCalories = mealList.reduce((sum, meal) => sum + (meal.calories || 0), 0);
  const targetCalories = nutritionData?.target_calories ?? 0;
  const remainingCalories = Math.max(targetCalories - totalCalories, 0);

  const latestCheckIn = checkInList.length > 0 ? checkInList[0] : null;
  const currentWeight: number | null = latestCheckIn?.weight_kg ?? user?.weight_kg ?? null;
  const startWeight = user?.weight_kg ?? currentWeight;
  const weightDelta =
    currentWeight !== null && startWeight !== null && startWeight !== undefined
      ? +(currentWeight - startWeight).toFixed(1)
      : null;

  const day = focusDay
    ? {
        ...dayAr(focusDay.day),
        total: totalExercises,
        done: doneExercises,
      }
    : null;

  const displayName = firstName(user?.full_name, user?.email);

  const vm: DashboardViewModel = {
    name: displayName,
    initial: displayName.slice(0, 1),
    dateLabel: arabicDate(new Date()),
    weight: currentWeight,
    weightDelta,
    day,
    nutrition: nutritionData
      ? {
          target: targetCalories,
          consumed: totalCalories,
          protein: nutritionData.protein_g ?? 0,
          carbs: nutritionData.carbs_g ?? 0,
          fat: nutritionData.fat_g ?? 0,
        }
      : null,
    remaining: remainingCalories,
  };

  return (
    <>
      <DashboardScreen vm={vm} />

      <div className="apex-dash" dir="rtl" lang="ar">
        <div className="dash-shell">
          <div id="workout-section">
            <div className="dash-section-title">تفاصيل التمرينة</div>
            {schedule.length > 0 ? (
              <WorkoutSection
                schedule={schedule}
                split={workoutData?.split ?? ''}
                initialDayIndex={workoutData?.today_focus_index ?? 0}
              />
            ) : (
              <p className="dash-row">مش قادرين نحمل جدول التمرين دلوقتي.</p>
            )}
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
              workoutData={workoutData}
            />
            <LogoutButton />
          </div>
        </div>
      </div>

      <ChatWidget
        userGender={user?.gender || 'male'}
        coachGender={user?.gender === 'female' ? 'female' : 'male'}
        subscriptionTier={user?.subscription_tier || 'free'}
        messagesSentToday={user?.ai_messages_today || 0}
        dailyLimit={user?.ai_daily_limit || 5}
      />
    </>
  );
}
