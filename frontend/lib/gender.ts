/**
 * Second-person Arabic that follows the account's gender.
 *
 * Egyptian Arabic changes the second person in two places: the verb ending
 * ("اعمل" → "اعملي") and a handful of participles ("قادر" → "قادرة"). Nouns
 * and third-person verbs read the same for everyone, so they are left alone.
 *
 * The map is curated rather than derived: a rule that adds a ي to anything
 * that looks like a verb would mangle the words that are not one, and coaching
 * copy that says the wrong thing is worse than copy that says it in the
 * masculine. A word that is not listed is returned unchanged, so adding a new
 * tip never breaks; it just keeps the masculine form until it is listed here.
 */

export type Gender = 'male' | 'female';

const FEMININE: Record<string, string> = {
  // imperatives the coaching copy uses
  'ضم': 'ضمّي',
  'اضبط': 'اضبطي',
  'ابدأ': 'ابدئي',
  'ابدأي': 'ابدئي',
  'نزّل': 'نزّلي',
  'افتح': 'افتحي',
  'حط': 'حطي',
  'ارفع': 'ارفعي',
  'ثبت': 'ثبتي',
  'ركز': 'ركزي',
  'تحكم': 'تحكمي',
  'شوف': 'شوفي',
  'اتأكد': 'اتأكدي',
  'خليك': 'خليكي',
  'خلي': 'خلي',
  'جرب': 'جربي',
  'استخدم': 'استخدمي',
  'خد': 'خدي',
  'حافظ': 'حافظي',
  'اعمل': 'اعملي',
  'كمّل': 'كمّلي',
  'انزل': 'انزلي',
  'باعد': 'باعدي',
  'شد': 'شدي',
  'قول': 'قولي',
  'اسأل': 'اسألي',
  'فكر': 'فكري',
  'راجع': 'راجعي',
  'نظم': 'نظمي',
  'خطط': 'خططي',
  'سجل': 'سجلي',
  'ابعت': 'ابعتي',
  'اطلع': 'اطلعي',
  'اشرب': 'اشربي',
  'نام': 'نامي',
  'ارتاح': 'ارتاحي',
  'قلل': 'قللي',
  'زود': 'زودي',
  'حاول': 'حاولي',
  'قف': 'قفي',
  'وقف': 'وقفي',
  'قدم': 'قدمي',
  'اكتب': 'اكتبي',
  'اكتبلي': 'اكتبيلي',
  'متنسى': 'متتنسيش',
  'متبطل': 'متبطليش',
  'متستعجل': 'متستعجليش',
  'افتكر': 'افتكري',
  'بص': 'بصي',
  'خدها': 'خديها',
  // second-person verbs
  'تقدر': 'تقدري',
  'تعمل': 'تعملي',
  'تتمرن': 'تتمرني',
  'تحس': 'تحسي',
  'تعرف': 'تعرفي',
  'تحتاج': 'تحتاجي',
  'تنسى': 'تتنسيش',
  'تخاف': 'تخافي',
  'تلاقي': 'تلاقي',
  'تشوف': 'تشوفي',
  'تحط': 'تحطي',
  'تستخدم': 'تستخدمي',
  'تزود': 'تزودي',
  'تبدأ': 'تبدئي',
  'تحاول': 'تحاولي',
  'تستنى': 'تستني',
  // participles and adjectives
  'مسجل': 'مسجلة',
  'مسجلتش': 'مسجلتيش',
  'حاسس': 'حاسة',
  'قادر': 'قادرة',
  'متأكد': 'متأكدة',
  'مرتاح': 'مرتاحة',
  'محتاج': 'محتاجة',
  'جاهز': 'جاهزة',
  'مستعد': 'مستعدة',
  'عايز': 'عايزة',
  'بتاعك': 'بتاعك',
};

const WORD = /[\u0621-\u064A\u0660-\u0669]+/g;

/** The same sentence, addressed to this account's gender. */
export function forGender(text: string | null | undefined, gender?: string | null): string {
  const value = text ?? '';
  if (!value) return '';
  if (String(gender || '').trim().toLowerCase() !== 'female') return value;

  return value.replace(WORD, (word) => {
    const direct = FEMININE[word];
    if (direct) return direct;
    // "وانزل" / "فابدأ": the conjunction rides on the same verb.
    const first = word[0];
    if (first === 'و' || first === 'ف') {
      const rest = FEMININE[word.slice(1)];
      if (rest) return first + rest;
    }
    return word;
  });
}
