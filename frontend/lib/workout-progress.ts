import { authenticatedFetch } from '@/lib/api';
import type { ExerciseEntry } from '@/lib/types';

/**
 * How many of today's exercises already have a set logged today.
 *
 * This is the single place that answers "how far into today's workout is he".
 * It currently asks the backend for the newest log of each exercise
 * (`/workout-logs/history/{name}?limit=1`) because there is no endpoint that
 * returns today's logs in one call. When that endpoint lands, only this
 * function changes: swap the loop for one request and keep the return shape.
 */
export async function countExercisesDoneToday(exercises: ExerciseEntry[]): Promise<number> {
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
