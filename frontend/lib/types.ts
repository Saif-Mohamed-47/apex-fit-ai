/** The shapes the API returns, as the screens use them. */

export interface ExerciseEntry {
  exercise_name: string;
  /** The Arabic name the library ships with, so a new movement is never shown in English. */
  name_ar?: string;
  target_muscle?: string;
  sets_reps: string;
  alternative?: string;
  /** The swaps this trainee can actually do, filtered by their kit. */
  alternatives?: string[];
  equipment?: string[];
  /** Set when this movement replaced one the trainee's kit cannot do. */
  substituted_for?: string;
  substituted_for_ar?: string;
  equipment_missing?: boolean;
  starting_weight_note?: string;
  tip?: string;
}

/** The kit picker: what a trainee owns, grouped the way the screen shows it. */
export interface EquipmentItem {
  key: string;
  name_ar: string;
}

export interface EquipmentGroup {
  key: string;
  name_ar: string;
  items: EquipmentItem[];
}

export interface EquipmentPreset {
  key: string;
  name_ar: string;
  keys: string[];
}

export interface EquipmentCatalog {
  groups: EquipmentGroup[];
  presets: EquipmentPreset[];
}

export interface MyEquipment {
  raw: string | null;
  keys: string[];
  known: boolean;
  catalog: EquipmentCatalog;
}

/** One activity the logging screen offers, as the API describes it. */
export interface CardioKindItem {
  kind: string;
  name_ar: string;
  has_distance: boolean;
  /** The MET the API uses for the estimate; absent in the first-paint fallback. */
  met?: number;
}

export interface CardioKindGroup {
  key: string;
  name_ar: string;
  items: CardioKindItem[];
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
