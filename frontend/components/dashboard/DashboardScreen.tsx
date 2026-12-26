import Link from 'next/link';
import ApexMark from '@/components/ApexMark';
import '@/app/dashboard/dashboard.css';
import LevelNutritionPanel, { type LevelDetail, type NutritionTarget, type WeightResult } from '@/components/LevelNutritionPanel';

export type DashboardDay = {
  title: string;
  muscles: string;
  total: number;
  done: number;
};

export type DashboardNutrition = {
  target: number;
  consumed: number;
  protein: number;
  carbs: number;
  fat: number;
  /** What today's logged cardio added to the target, in kcal. */
  cardioKcal?: number;
};

export type DashboardViewModel = {
  name: string;
  initial: string;
  dateLabel: string;
  weight: number | null;
  weightDelta: number | null;
  day: DashboardDay | null;
  nutrition: DashboardNutrition | null;
  remaining: number;
};

function WorkoutRing({ done, total }: { done: number; total: number }) {
  const safeTotal = total > 0 ? total : 1;
  const ratio = Math.max(0, Math.min(done / safeTotal, 1));
  const arc = +(ratio * 100).toFixed(2);

  return (
    <div className="dash-ringbox">
      <div className="dash-ring">
        <svg viewBox="0 0 120 120" aria-hidden="true">
          <circle cx="60" cy="60" r="52" fill="none" stroke="#2A2B31" strokeWidth="11" />
          <circle
            cx="60"
            cy="60"
            r="52"
            fill="none"
            stroke="#F0531B"
            strokeWidth="11"
            strokeLinecap="round"
            pathLength={100}
            strokeDasharray={`${arc} ${100 - arc}`}
            transform="rotate(-90 60 60)"
          />
        </svg>
        <div className="dash-ring-center">
          <b>{done}</b>
          <span>من {total} تمارين</span>
        </div>
      </div>
    </div>
  );
}

export default function DashboardScreen({
  vm,
  level,
  nutritionTarget,
  onLogWeight,
  unreadCount = 0,
  ramadan = null,
}: {
  vm: DashboardViewModel;
  level?: LevelDetail | null;
  nutritionTarget?: NutritionTarget | null;
  onLogWeight?: (body: { weight_kg: number; measured_on: string; confirm_weight_jump: boolean }) => Promise<WeightResult>;
  unreadCount?: number;
  ramadan?: { enabled: boolean; fastingToday: boolean; iftarTime: string | null } | null;
}) {
  const { day, nutrition } = vm;
  const consumedPercent =
    nutrition && nutrition.target > 0
      ? Math.min((nutrition.consumed / nutrition.target) * 100, 100)
      : 0;

  return (
    <div className="apex-dash apex-dash-top" dir="rtl" lang="ar">
      <div className="dash-shell">
        <div className="dash-deskbar">
          <div className="dash-brand">
            <ApexMark size={24} />
            أبيكس فيت
          </div>
          <nav className="dash-dnav">
            <a href="#top" className="active">
              الرئيسية
            </a>
            <a href="#workout-section">التمرين</a>
            <a href="#nutrition">التغذية</a>
            <a href="#tools">أدواتي</a>
          </nav>
        </div>

        <header className="dash-top">
          <div className="dash-who">
            <div className="dash-avatar">{vm.initial}</div>
            <div>
              <div className="dash-hi">أهلاً {vm.name}</div>
              <div className="dash-date">{vm.dateLabel}</div>
            </div>
          </div>

          <Link href="/dashboard/notifications" className="dash-bell" aria-label="الإشعارات">
            <svg
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.8"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <path d="M18 8a6 6 0 1 0-12 0c0 6-2 7-2 7h16s-2-1-2-7" />
              <path d="M13.7 20a2 2 0 0 1-3.4 0" />
            </svg>
            {unreadCount > 0 && <b>{unreadCount}</b>}
          </Link>
        </header>

        <main className="dash-main">
          <section className="dash-hero" id="top">
            <div className="dash-hlabel">تمرينة النهاردة</div>
            {day ? (
              <>
                <div className="dash-htitle">
                  <b>{day.title}</b>
                  <span>
                    {day.total} تمارين
                    {day.muscles ? ` · ${day.muscles}` : ''}
                  </span>
                </div>
                <WorkoutRing done={day.done} total={day.total} />
                <a className="dash-cta" href="#workout-section">
                  ابدأ التمرينة
                </a>
              </>
            ) : (
              <>
                <div className="dash-htitle">
                  <b>مفيش تمرينة النهاردة</b>
                  <span>يوم راحة</span>
                </div>
                <a className="dash-cta" href="#workout-section">
                  شوف جدول الأسبوع
                </a>
              </>
            )}
          </section>

          {level && nutritionTarget && onLogWeight && (
            <section id="level">
              <LevelNutritionPanel level={level} nutrition={nutritionTarget} onLogWeight={onLogWeight} />
            </section>
          )}

          <section id="nutrition">
            {nutrition ? (
              <>
                <div className="dash-stitle">
                  <b>تغذية النهاردة</b>
                  <span>الهدف {nutrition.target} سعرة</span>
                </div>

                <div className="dash-kcal">
                  <div className="dash-kcal-top">
                    <div className="dash-kcal-label">باقي من سعرات النهاردة</div>
                    <div className="dash-kcal-num">
                      {vm.remaining}
                      <small>سعرة</small>
                    </div>
                  </div>
                  <div className="dash-kcal-bar">
                    <i style={{ width: `${consumedPercent}%` }} />
                  </div>
                  <div className="dash-kcal-sub">
                    <span>اتاكل {nutrition.consumed} سعرة</span>
                    <span>من {nutrition.target}</span>
                  </div>
                  {nutrition.cardioKcal ? (
                    <p className="dash-kcal-note">
                      الكارديو زوّد هدف النهاردة بـ {nutrition.cardioKcal} سعرة
                    </p>
                  ) : null}
                </div>

                <div className="dash-cards">
                  <div className="dash-card">
                    <div className="dash-card-k">
                      <i />
                      بروتين
                    </div>
                    <div className="dash-card-v">
                      {nutrition.protein}
                      <small>جم</small>
                    </div>
                    <div className="dash-card-bar">
                      <i style={{ width: '23%' }} />
                    </div>
                  </div>
                  <div className="dash-card">
                    <div className="dash-card-k">
                      <i className="t2" />
                      كارب
                    </div>
                    <div className="dash-card-v">
                      {nutrition.carbs}
                      <small>جم</small>
                    </div>
                    <div className="dash-card-bar">
                      <i className="t2" style={{ width: '45%' }} />
                    </div>
                  </div>
                  <div className="dash-card">
                    <div className="dash-card-k">
                      <i className="t3" />
                      دهون
                    </div>
                    <div className="dash-card-v">
                      {nutrition.fat}
                      <small>جم</small>
                    </div>
                    <div className="dash-card-bar">
                      <i className="t3" style={{ width: '31%' }} />
                    </div>
                  </div>
                </div>
              </>
            ) : (
              <div className="dash-stitle">
                <b>تغذية النهاردة</b>
                <span>مش متاحة دلوقتي</span>
              </div>
            )}

            <Link href="/dashboard/food" className="dash-row" style={{ textDecoration: 'none' }}>
              <div className="dash-row-l">
                <b>سجّل أكل بالكلام</b>
                اكتب «أكلت إيه» وإحنا نحسبها
              </div>
              <div className="dash-row-n">
                <svg
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  style={{ width: 20, height: 20, color: '#F0531B' }}
                  aria-hidden="true"
                >
                  <path d="m14 6-6 6 6 6" />
                </svg>
              </div>
            </Link>

            <Link href="/dashboard/ramadan" className="dash-row" style={{ textDecoration: 'none' }}>
              <div className="dash-row-l">
                <b>وضع رمضان</b>
                {ramadan?.enabled
                  ? ramadan.fastingToday
                    ? `صايم النهاردة${ramadan.iftarTime ? ` · الفطار ${ramadan.iftarTime}` : ''}`
                    : 'مفعّل · مفطر النهاردة'
                  : 'مواعيد الصيام وتوزيع الأكل عليها'}
              </div>
              <div className="dash-row-n">
                <svg
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  style={{ width: 20, height: 20, color: '#F0531B' }}
                  aria-hidden="true"
                >
                  <path d="m14 6-6 6 6 6" />
                </svg>
              </div>
            </Link>

            {vm.weight !== null && (
              <div className="dash-row">
                <div className="dash-row-l">
                  <b>وزنك الحالي</b>
                  آخر قياس
                </div>
                <div className="dash-row-n">
                  {vm.weight}
                  <small>كجم</small>
                  {vm.weightDelta !== null && vm.weightDelta !== 0 && (
                    <span className="dash-delta">
                      {vm.weightDelta > 0 ? `+${vm.weightDelta}` : vm.weightDelta} كجم
                    </span>
                  )}
                </div>
              </div>
            )}
          </section>
        </main>
      </div>
    </div>
  );
}
