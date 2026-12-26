import { authenticatedFetch } from '@/lib/api';
import type { ExerciseEntry } from '@/lib/types';

/**
 * How many of today's exercises already have a set logged today.
 *
 * This is the single place that answers "how far into today's workout is he".
 * It asks the API for today's logs in one call and counts the plan's own
 * exercises that appear in it. The API decides what "today" means with the
 * app's timezone (`/workout-logs/today`), so the count cannot drift from the
 * screen by a date boundary, and one failed request cannot silently drop a
 * single exercise the way the old request-per-exercise loop could.
 */
export async function countExercisesDoneToday(exercises: ExerciseEntry[]): Promise<number> {
  if (!exercises.length) return 0;

  try {
    const res = await authenticatedFetch('/workout-logs/today');
    if (!res.ok) return 0;
    const data = await res.json();
    const logged: string[] = Array.isArray(data?.exercises)
      ? data.exercises
          .map((item: { exercise_name?: string }) => item?.exercise_name)
          .filter((name: unknown): name is string => typeof name === 'string')
      : [];
    const done = new Set(logged);
    return exercises.filter((exercise) => done.has(exercise.exercise_name)).length;
  } catch {
    return 0;
  }
}
