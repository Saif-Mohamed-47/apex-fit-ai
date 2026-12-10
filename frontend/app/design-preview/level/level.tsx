'use client';

import { useState } from 'react';
import LevelNutritionPanel, {
  type LevelDetail,
  type NutritionTarget,
  type WeightResult,
} from '@/components/LevelNutritionPanel';

const LEVEL: LevelDetail = {
  level: 'beginner',
  basis: 'time+strength',
  time_level: 'beginner',
  strength_level: 'intermediate',
  one_rep_max_kg: { squat: 163.3 },
  sessions_per_week: 0.25,
  days_since_last_session: 0,
  notes: [],
};

const MEASURED: NutritionTarget = {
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
  notes: ['حسبنا الحرق من وزنك وأكلك المسجّل بدل المعادلة، فكمّل تسجيلهم.'],
  is_custom_coach_override: false,
  measured_expenditure: {
    available: true, expenditure_kcal: 2601, confidence: 'medium',
    confidence_note: 'الرقم ده محسوب من وزنك وأكلك، بس البيانات لسه قليلة شوية، فخُده كتقدير قريب مش رقم مظبوط لآخر كالوري.',
    window_days: 21, span_days: 18, weight_entries: 5, weight_entries_excluded: 0,
    intake_days: 15, intake_days_excluded: 0, mean_intake_kcal: 2100,
    weight_change_kg: -1.2, weight_change_per_week_kg: -0.46, missing: [], notes: [],
  },
};

const ESTIMATED: NutritionTarget = {
  protein_g: 180, carbs_g: 235, fat_g: 62, target_calories: 2217,
  calculation: {
    formula: 'Mifflin-St Jeor', bmr: 1825, lifestyle_activity: 'mixed', lifestyle_factor: 1.3,
    lifestyle_kcal_per_day: 2372, training_met: 6.0, training_session_minutes: 60,
    training_days_per_week: 4, training_kcal_per_session: 517, training_kcal_per_day: 295,
    estimated_tdee: 2668, measured_expenditure_kcal: null, tdee: 2668,
    expenditure_source: 'estimated', goal: 'lose_fat', level: 'beginner',
    rate_of_change_pct_per_week: 0.5, rate_of_change_kg_per_week: 0.41,
    goal_adjustment_kcal: -451, calorie_floor_kcal: 1200, calorie_floor_applied: false,
    protein_g_per_kg: 2.2, protein_capped: false, fat_g_per_kg: 0.76, fat_floor_g: 41,
    fat_ceiling_g: 82, carb_floor_g: 164, carbs_g_per_kg: 2.87, carbs_are_remainder: true,
    calories_from_macros: 2218,
  },
  notes: [],
  is_custom_coach_override: false,
  measured_expenditure: {
    available: false, expenditure_kcal: null, confidence: 'insufficient',
    confidence_note: 'لسه مفيش وزن وأكل مسجلين كفاية، فالأرقام دي بالمعادلة مش بقياسك.',
    window_days: 21, span_days: 0, weight_entries: 0, weight_entries_excluded: 0,
    intake_days: 0, intake_days_excluded: 0, mean_intake_kcal: null,
    weight_change_kg: null, weight_change_per_week_kg: null,
    missing: [
      'قياسات الوزن: 0 من 4، ناقص 4 قياسات.',
      'المدة بين أول وآخر قياس: 0 يوم من 14، ناقص 14 يوم.',
      'أيام فيها أكل مسجّل: 0 من 10، ناقص 10 أيام.',
    ],
    notes: ['مفيش بيانات كفاية لقياس الحرق، فالأرقام اللي شايفها لسه بالمعادلة.'],
  },
};

const LAST_WEIGHT = 81.4;
const LAST_DATE = '2026-12-06';

export default function LevelPreview({ state, math }: { state: 'measured' | 'estimated'; math?: boolean }) {
  const [logged, setLogged] = useState<string[]>([]);

  const logWeight = async (body: {
    weight_kg: number;
    measured_on: string;
    confirm_weight_jump: boolean;
  }): Promise<WeightResult> => {
    await new Promise((r) => setTimeout(r, 350));
    if (body.measured_on > '2026-12-10') {
      return {
        ok: false,
        detail: `التاريخ اللي اخترته (${body.measured_on}) لسه مجاش. سجّل وزن النهاردة، أو ارجع لتاريخ فات.`,
      };
    }
    const diff = Math.abs(body.weight_kg - LAST_WEIGHT);
    if (!body.confirm_weight_jump && diff > 3) {
      return {
        ok: false,
        detail: `الرقم ده بعيد عن آخر قياس (${LAST_WEIGHT} كجم يوم ${LAST_DATE}) بفارق ${diff.toFixed(1)} كجم، والقياس مااتسجّلش. راجع الرقم أو الميزان الأول.`,
      };
    }
    setLogged((prev) => [...prev, `${body.weight_kg} كجم · ${body.measured_on}`]);
    return { ok: true };
  };

  return (
    <div className="apx" dir="rtl" lang="ar" style={{ paddingTop: 20 }}>
      <div className="mx-auto max-w-md space-y-4">
        <LevelNutritionPanel
          level={state === 'measured' ? LEVEL : { ...LEVEL, basis: 'time', strength_level: null, one_rep_max_kg: {} }}
          nutrition={state === 'measured' ? MEASURED : ESTIMATED}
          onLogWeight={logWeight}
          startOpen={math}
        />
        {logged.length > 0 && (
          <div className="rounded-2xl bg-white border border-[#E9E9EB] p-4 text-[11.5px] text-[#7B7B84]">
            سجل:{' '}
            {logged.map((l) => (
              <span key={l} className="text-[#131316] font-bold"> {l} </span>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
