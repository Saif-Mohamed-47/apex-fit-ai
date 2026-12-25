import { NextResponse } from 'next/server';

/**
 * The legacy signup: it created an app account with a password and no email
 * check, which bypassed the real sign-up (Supabase Auth, then the profile
 * screen). The app no longer calls it, so it answers with a closed door instead
 * of quietly making another account that skips that path.
 */
export async function POST() {
  return NextResponse.json(
    { error: 'التسجيل بقى من شاشة "حساب جديد" جوه التطبيق.' },
    { status: 410 },
  );
}
