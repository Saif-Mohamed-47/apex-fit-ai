import { redirect } from 'next/navigation';
import { authenticatedFetch } from '@/lib/api';
import WorkoutSection from '@/components/WorkoutSection';
import RestTimer from '@/components/RestTimer';
import WarmUpCalculator from '@/components/WarmUpCalculator';
import FoodSwapWidget from '@/components/FoodSwapWidget';
import ChatWidget from '@/components/ChatWidget';
import ExportPlanPdfButton from '@/components/ExportPlanPdfButton';
import PricingModal from '@/components/PricingModal';
import LogoutButton from '@/components/LogoutButton';
import CoachJoinCard from '@/components/CoachJoinCard';
import TrainingProfileCard from '@/components/TrainingProfileCard';
import Link from 'next/link';
import DashboardScreen, { DashboardViewModel } from '@/components/dashboard/DashboardScreen';
import type { LevelDetail, NutritionTarget, WeightResult } from '@/components/LevelNutritionPanel';
import { arabicDate, dayAr, firstName } from '@/lib/ar';
import { countExercisesDoneToday } from '@/lib/workout-progress';
import type { CheckInRecord, ExerciseEntry, MealEntry, ScheduleDay } from '@/lib/types';

export const dynamic = 'force-dynamic';

async function logWeight(body: {
  weight_kg: number;
  measured_on: string;
  confirm_weight_jump: boolean;
}): Promise<WeightResult> {
  'use server';
  const res = await authenticatedFetch('/weight-entries/', {
    method: 'POST',
    body: JSON.stringify(body),
  });
  if (res.ok) return { ok: true };
  const data = await res.json().catch(() => null);
  return {
    ok: false,
    detail:
      typeof data?.detail === 'string' ? data.detail : 'القياس مااتسجّلش. جرّب تاني.',
  };
}

async function getDashboardData() {
  const today = new Date().toLocaleDateString('en-CA');

  // If the backend is down the fetch itself throws, so the whole block is guarded:
  // the page then shows its own Arabic error instead of Next's server error page.
  let workoutRes, mealsRes, nutritionRes, userRes, checkInsRes;
  try {
    [workoutRes, mealsRes, nutritionRes, userRes, checkInsRes] = await Promise.all([
      authenticatedFetch('/workout-recommendation/'),
      authenticatedFetch(`/meals/?date=${today}`),
      authenticatedFetch('/nutrition-target/'),
      authenticatedFetch('/users/me'),
      authenticatedFetch('/check-ins/'),
    ]);
  } catch {
    return { workoutData: null, meals: [], nutritionData: null, user: null, checkIns: [] };
  }

  // A rejected session goes back to sign-in, not to a "server is down" message.
  // 403 belongs here too: /users/me answers it for a token the API will not accept.
  if (userRes.status === 401 || userRes.status === 403) redirect('/api/auth/expired');

  // A 500 can answer with HTML, so a failed parse must not take the screen down.
  const workoutData = workoutRes.ok ? await workoutRes.json().catch(() => null) : null;
  const meals: MealEntry[] = mealsRes.ok ? await mealsRes.json().catch(() => []) : [];
  const nutritionData = nutritionRes.ok ? await nutritionRes.json().catch(() => null) : null;
  const user = userRes.ok ? await userRes.json().catch(() => null) : null;

  // Only an admin sees the console shortcut, and only the API decides that.
  let isAdmin = false;
  try {
    const whoRes = await authenticatedFetch('/auth/whoami');
    if (whoRes.ok) {
      const who = await whoRes.json().catch(() => null);
      isAdmin = Boolean(who?.is_admin);
    }
  } catch {
    // A failed read just hides the shortcut.
  }
  const checkIns: CheckInRecord[] = checkInsRes.ok ? await checkInsRes.json().catch(() => []) : [];

  return { workoutData, meals, nutritionData, user, checkIns, isAdmin };
}

export default async function DashboardPage() {
  const { workoutData, meals, nutritionData, user, checkIns, isAdmin } = await getDashboardData();

  if (user?.role === 'coach') {
    redirect('/coach/dashboard');
  }

  // No user means the API answered with something we could not read. Say that
  // instead of drawing a dashboard full of zeros that looks like real numbers.
  if (!user) {
    return (
      <main className="apx" dir="rtl" lang="ar">
        <div className="mx-auto w-full max-w-[560px] px-[18px] py-16">
          <h1 className="apx-h1">مش قادرين نفتح لوحتك دلوقتي</h1>
          <p className="apx-sub mt-2">
            بياناتك زي ما هي، بس السيرفر مش رادّ. جرّب تحدّث الصفحة بعد شوية.
          </p>
          <div className="mt-5 flex flex-wrap items-center gap-4">
            <a href="/dashboard" className="apx-link" style={{ textDecoration: 'none' }}>
              جرّب تاني
            </a>
            {/* A dashboard that will not open must still let the person out. */}
            <LogoutButton />
          </div>
        </div>
      </main>
    );
  }

  const mealList: MealEntry[] = Array.isArray(meals) ? meals : [];
  const checkInList: CheckInRecord[] = Array.isArray(checkIns) ? checkIns : [];

  const schedule: ScheduleDay[] = Array.isArray(workoutData?.schedule) ? workoutData.schedule : [];
  const focusDay: ScheduleDay | null = schedule[workoutData?.today_focus_index ?? 0] ?? null;
  const exercises: ExerciseEntry[] = focusDay?.exercises ?? [];
  const totalExercises = exercises.length;
  const doneExercises = await countExercisesDoneToday(exercises);

  const totalCalories = mealList.reduce((sum, meal) => sum + (meal.calories || 0), 0);
  // Cardio logged today raises today's budget: the API sends both the plan's
  // target and the raised one, and the screen spends against the raised one.
  const cardioKcal = nutritionData?.cardio?.burned_kcal ?? 0;
  const targetCalories = nutritionData?.adjusted_target_calories ?? nutritionData?.target_calories ?? 0;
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
          cardioKcal,
        }
      : null,
    remaining: remainingCalories,
  };

  const levelDetail: LevelDetail | null = user?.training_level_detail ?? null;
  const nutritionTarget: NutritionTarget | null =
    nutritionData?.calculation && nutritionData?.measured_expenditure ? (nutritionData as NutritionTarget) : null;

  let unreadCount = 0;
  try {
    const notificationsRes = await authenticatedFetch('/notifications/');
    if (notificationsRes.ok) {
      const notificationsData = await notificationsRes.json();
      // TODO(backend): drop this fallback once the API sends `unread_count` on the list and
      // `read_at` on each message. Until then a message with no `read_at` counts as unread.
      unreadCount =
        typeof notificationsData?.unread_count === 'number'
          ? notificationsData.unread_count
          : Array.isArray(notificationsData?.messages)
            ? notificationsData.messages.filter((message: { read_at?: string | null }) => !message.read_at).length
            : 0;
    }
  } catch {
    // The bell is a shortcut, not the screen: a failed read leaves it empty.
  }

  let ramadan: { enabled: boolean; fastingToday: boolean; iftarTime: string | null } | null = null;
  try {
    const ramadanRes = await authenticatedFetch('/ramadan/');
    if (ramadanRes.ok) {
      const ramadanData = await ramadanRes.json();
      const settings = ramadanData?.settings ?? null;
      const status = ramadanData?.status ?? null;
      ramadan = {
        enabled: Boolean(ramadanData?.enabled ?? settings?.enabled),
        fastingToday: Boolean(status?.fasting_today),
        iftarTime: settings?.iftar_time ?? null,
      };
    }
  } catch {
    // Ramadan is a shortcut on the dashboard: a failed read just leaves the row generic.
  }

  return (
    <>
      <DashboardScreen
        unreadCount={unreadCount}
        ramadan={ramadan}
        vm={vm}
        level={levelDetail}
        nutritionTarget={nutritionTarget}
        onLogWeight={logWeight}
      />

      <div className="apex-dash" dir="rtl" lang="ar">
        <div className="dash-shell">
          <div id="workout-section">
            <div className="dash-section-title">تفاصيل التمرينة</div>
            {schedule.length > 0 ? (
              <WorkoutSection
                schedule={schedule}
                split={workoutData?.split ?? ''}
                initialDayIndex={workoutData?.today_focus_index ?? 0}
                gender={user?.gender || 'male'}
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
          </div>

          <div className="dash-section-title">إدارة الحساب</div>
          <div className="dash-tools">
            {isAdmin && (
              <Link href="/admin" className="dash-row">
                <div className="dash-row-l">
                  <b>الإدارة</b>
                  أرقام المشروع، الحسابات، والأكواد
                </div>
                <div className="dash-row-n">افتح</div>
              </Link>
            )}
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
            <CoachJoinCard coachId={user?.coach_id ?? null} />
            <TrainingProfileCard
              injuries={user?.injuries}
              equipment={user?.available_equipment}
              preferredDays={user?.preferred_days}
              preferredTimes={user?.preferred_times}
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
