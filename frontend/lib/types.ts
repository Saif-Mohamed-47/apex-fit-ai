/** The shapes the API returns, as the screens use them. */

export interface ExerciseEntry {
  exercise_name: string;
  target_muscle?: string;
  sets_reps: string;
  alternative?: string;
  starting_weight_note?: string;
  tip?: string;
}

/** The cardio block a session ends with, as the API prescribes it. */
export interface CardioPlan {
  goal: string;
  kind: string;
  kind_name_ar: string;
  intensity: string;
  intensity_ar: string;
  duration_min: number;
  distance_km?: number | null;
  has_distance: boolean;
  detail?: string;
}

export interface ScheduleDay {
  day: string;
  exercises: ExerciseEntry[];
  cardio?: CardioPlan;
}

export interface MealEntry {
  calories: number;
}

export interface CheckInRecord {
  id: number;
  weight_kg: number;
  sleep_hours?: number | null;
  client_notes?: string | null;
  logged_at: string;
}

export interface WorkoutLogEntry {
  exercise_name: string;
  actual_weight_kg: number;
  actual_reps: number;
  logged_at: string;
}

export interface AdaptiveRecommendation {
  recommended_weight_kg: number | null;
  reasoning: string;
  has_history: boolean;
  target_reps?: number | null;
}

export interface PdfUser {
  id?: number | null;
  full_name?: string | null;
  email?: string | null;
  gender?: string | null;
  days_per_week?: number | null;
  goal?: string | null;
  weight_kg?: number | null;
  height_cm?: number | null;
}

export interface PdfNutrition {
  target_calories?: number;
  protein_g?: number;
  carbs_g?: number;
  fat_g?: number;
  is_custom_coach_override?: boolean;
}

export interface PdfWorkoutDay {
  day_name?: string;
  focus?: string;
  exercises?: ExerciseEntry[];
}

export interface PdfWorkout {
  split?: string;
  workout_split?: string;
  schedule?: PdfWorkoutDay[];
}
