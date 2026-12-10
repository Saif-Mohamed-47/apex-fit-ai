'use client';

import { useState } from 'react';
import Image from 'next/image';
import Link from 'next/link';
import ApexLogo from '@/components/ApexLogo';

const INK = '#131316';
const MUTED = '#7B7B84';
const PRIMARY = '#F0531B';
const LINE = '#E9E9EB';

type IconName =
  | 'dumbbell'
  | 'chart'
  | 'chat'
  | 'timer'
  | 'file'
  | 'meal'
  | 'shield'
  | 'coach'
  | 'check'
  | 'x'
  | 'minus'
  | 'plus'
  | 'arrow';

function Icon({ name, className = 'w-5 h-5' }: { name: IconName; className?: string }) {
  const paths: Record<IconName, React.ReactNode> = {
    dumbbell: (
      <>
        <path d="M4 9v6M7 7v10M17 7v10M20 9v6M7 12h10" />
      </>
    ),
    chart: (
      <>
        <path d="M4 19h16M7.5 19V10M12 19V5.5M16.5 19v-6" />
      </>
    ),
    chat: (
      <>
        <path d="M4 6.5A2.5 2.5 0 016.5 4h11A2.5 2.5 0 0120 6.5v7a2.5 2.5 0 01-2.5 2.5H10l-6 4z" />
      </>
    ),
    timer: (
      <>
        <circle cx="12" cy="13.5" r="7.5" />
        <path d="M12 9.5v4l2.5 1.5M9 2.5h6" />
      </>
    ),
    file: (
      <>
        <path d="M7 3.5h7l4 4v13H7z" />
        <path d="M14 3.5v4h4M10 12h5M10 16h5" />
      </>
    ),
    meal: (
      <>
        <path d="M6 3v7a2.5 2.5 0 005 0V3M8.5 12.5V21M16.5 3v18M14 3h5v6h-5z" />
      </>
    ),
    shield: (
      <>
        <path d="M12 3l7.5 3v6c0 4.2-3.1 7.4-7.5 9-4.4-1.6-7.5-4.8-7.5-9V6z" />
      </>
    ),
    coach: (
      <>
        <circle cx="9" cy="8" r="3.2" />
        <path d="M3 20c0-3.1 2.7-5.2 6-5.2s6 2.1 6 5.2" />
        <path d="M16.5 5.5a3.2 3.2 0 010 5.9M18 14.4c2 .7 3.4 2.4 3.4 4.6" />
      </>
    ),
    check: (
      <>
        <path d="M5 12.5l4.5 4.5L19 7" />
      </>
    ),
    x: (
      <>
        <path d="M6 6l12 12M18 6L6 18" />
      </>
    ),
    minus: (
      <>
        <path d="M5 12h14" />
      </>
    ),
    plus: (
      <>
        <path d="M12 5v14M5 12h14" />
      </>
    ),
    arrow: (
      <>
        <path d="M19 12H5M11 18l-6-6 6-6" />
      </>
    ),
  };

  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.7"
      strokeLinecap="round"
      strokeLinejoin="round"
      className={className}
      aria-hidden="true"
    >
      {paths[name]}
    </svg>
  );
}

export default function LandingPage() {
  const [activeSplitTab, setActiveSplitTab] = useState<'ppl' | 'upper_lower' | 'arnold' | 'full_body'>('ppl');
  const [expandedFaq, setExpandedFaq] = useState<number | null>(0);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const splitsData = {
    ppl: {
      title: 'بوش / بول / ليجز',
      short: 'بوش بول ليجز',
      subtitle: 'التقسيمة الأكثر فاعلية لبناء الكتلة العضلية مع ضمان استشفاء تام لكل مجموعة عضلية.',
      days: [
        { name: 'اليوم الأول: دفع', focus: 'صدر، أكتاف أمامية وجانبية، ترايسبس' },
        { name: 'اليوم الثاني: سحب', focus: 'ظهر كامل، ترابيس، بايسبس، كتف خلفي' },
        { name: 'اليوم الثالث: أرجل', focus: 'فخذ أمامية، خلفيات، سمانة، بطن' },
        { name: 'اليوم الرابع: راحة أو تكرار الدورة', focus: 'استشفاء عضلي، كارديو خفيف، نوم كافي' },
      ],
      badge: 'الأكثر شعبية',
    },
    upper_lower: {
      title: 'أبر / لور',
      short: 'أبر لور',
      subtitle: 'مناسب لمن يتمرن أربعة أيام في الأسبوع مع تركيز مضاعف على القوة والتحميل الدوري للأوزان.',
      days: [
        { name: 'اليوم الأول: جسم علوي أ', focus: 'صدر مستوي، سحب ظهر بالبار، ضغط كتف' },
        { name: 'اليوم الثاني: جسم سفلي أ', focus: 'سكوات ثقيل، رومانيان ديدليفت، سمانة' },
        { name: 'اليوم الثالث: جسم علوي ب', focus: 'بنش مائل بالدمبل، تجديف بالكابل، باي وتراي' },
        { name: 'اليوم الرابع: جسم سفلي ب', focus: 'ليج بريس، هيب ثرست، طعنات بالدمبل' },
      ],
      badge: 'أربعة أيام تمرين',
    },
    arnold: {
      title: 'أرنولد',
      short: 'أرنولد',
      subtitle: 'نظام أساطير العصر الذهبي، تركيز على التناسق العضلي والضخ العالي.',
      days: [
        { name: 'اليوم الأول: صدر وظهر', focus: 'سوبر سيت للصدر والظهر بأقصى ضخ دم' },
        { name: 'اليوم الثاني: أكتاف وذراعين', focus: 'بايسبس، ترايسبس، وأكتاف بثلاثة رؤوس' },
        { name: 'اليوم الثالث: أرجل وبطن', focus: 'تمارين مكثفة لأسفل الجسم بتكرارات عالية' },
      ],
      badge: 'للمستوى المتقدم',
    },
    full_body: {
      title: 'فول بودي',
      short: 'فول بودي',
      subtitle: 'مناسب للمبتدئين أو أصحاب الجداول المزدحمة، ثلاثة أيام في الأسبوع لتحفيز بناء العضل.',
      days: [
        { name: 'اليوم الأول: تمرين كامل أ', focus: 'سكوات، بنش برس، سحب ظهر أرضي' },
        { name: 'اليوم الثاني: راحة استشفائية', focus: 'تغذية متكاملة وحساب ماكروز دقيق' },
        { name: 'اليوم الثالث: تمرين كامل ب', focus: 'ديدليفت، ضغط عسكري، طعنات بالدمبل' },
      ],
      badge: 'مناسب للمبتدئين',
    },
  };

  const exerciseShowcase = [
    {
      name: 'بنش برس بالبار',
      target: 'عضلات الصدر، الكتف الأمامي، والترايسبس',
      sets: '3 إلى 4 مجموعات × 6 إلى 10 عدات',
      image: '/images/exercises/bench_press.jpg',
      badge: 'بناء الكتلة والقوة',
    },
    {
      name: 'ديدليفت',
      target: 'السلسلة الخلفية، الظهر السفلي، والهامسترنجز',
      sets: '3 مجموعات × 5 إلى 8 عدات',
      image: '/images/exercises/deadlift.jpg',
      badge: 'القوة الانفجارية',
    },
    {
      name: 'سكوات حر بالبار',
      target: 'الفخذ الأمامية، المؤخرة، والجذع',
      sets: '4 مجموعات × 6 إلى 10 عدات',
      image: '/images/exercises/squat.jpg',
      badge: 'عمود التدريب الأساسي',
    },
    {
      name: 'أرنولد برس للأكتاف',
      target: 'الرؤوس الثلاثة لعضلات الكتف',
      sets: '3 مجموعات × 10 إلى 12 عدة',
      image: '/images/exercises/arnold_press.jpg',
      badge: 'شكل ثلاثي الأبعاد',
    },
    {
      name: 'هيب ثرست بالأوزان',
      target: 'الجلوتس، أوتار الركبة، وأسفل الظهر',
      sets: '4 مجموعات × 8 إلى 12 عدة',
      image: '/images/exercises/hip_thrust.jpg',
      badge: 'مخصص للرجال والنساء',
    },
    {
      name: 'تفتيح الصدر بالكابل',
      target: 'عضلات الصدر الداخلية وعزل الألياف',
      sets: '3 مجموعات × 12 إلى 15 عدة',
      image: '/images/exercises/cable_flyes.jpg',
      badge: 'عزل وضخ عضلي',
    },
  ];

  const features = [
    {
      icon: 'dumbbell' as IconName,
      title: 'جداول تدريب مخصصة للهدف',
      body: 'توزيع مدروس للمجموعات والعدات بحسب مستواك وأيام تمرينك: بوش / بول / ليجز، أبر / لور، أو أرنولد، مع تخصيص كامل للرجال والنساء.',
    },
    {
      icon: 'meal' as IconName,
      title: 'حساب الماكروز بدقة الغرام',
      body: 'حساب احتياجك اليومي من السعرات، وتوزيع البروتين والكاربوهيدرات والدهون الصحية بدقة، مع بدائل أكل لو ناقصك بروتين في يومك.',
    },
    {
      icon: 'chart' as IconName,
      title: 'زيادة تدريجية محسوبة في الأحمال',
      body: 'محرك يقترح عليك أوزان وعدات مجموعتك الجاية بناءً على أداء آخر تمرين، عشان تمنع الثبات العضلي وتكسر أرقامك.',
    },
    {
      icon: 'chat' as IconName,
      title: 'كوتش ذكي في أي وقت',
      body: 'اسأله عن بديل للجهاز المشغول بالدمبل، أو تكنيك التمارين، أو تظبيط وجبة قبل التمرين، وهيرد عليك في اللحظة.',
    },
    {
      icon: 'timer' as IconName,
      title: 'مؤقت راحة بنغمات تنبيه',
      body: 'عداد تنازلي للراحة بين المجموعات مع نغمات تنبيه صوتية واهتزاز الموبايل، عشان تدخل المجموعة الجاية بتركيز كامل.',
    },
    {
      icon: 'file' as IconName,
      title: 'تصدير خطتك كملف PDF',
      body: 'اطبع جدول تمرينك والدايت كامل بضغطة واحدة، وتقدر تحتفظ بيه على موبايلك أوفلاين في الجيم أو تطبعه ورقة.',
    },
  ];

  const comparisonRows = [
    {
      feature: 'بوابة حية لربط كوتشك وتعديل الخطة معاه',
      ours: 'موجودة في المنصة',
      apps: 'مش موجودة',
      random: 'مش موجودة',
    },
    {
      feature: 'حساب الماكروز بالجرام حسب تغيراتك اليومية',
      ours: 'حساب فوري دقيق',
      apps: 'تقديرات تقريبية',
      random: 'بالإحساس',
    },
    {
      feature: 'بديل فوري بالدمبل لو الجهاز مشغول',
      ours: 'الكوتش الذكي يرد في اللحظة',
      apps: 'جداول ثابتة على ورق',
      random: 'تمرين بديل غير مدروس',
    },
    {
      feature: 'زيادة دورية محسوبة في الأوزان',
      ours: 'محرك زيادة تدريجية',
      apps: 'تسجيل يدوي بس',
      random: 'ثبات في المستوى',
    },
    {
      feature: 'مؤقت راحة صوتي واهتزاز بين المجموعات',
      ours: 'نغمات واهتزاز',
      apps: 'مؤقت صامت',
      random: 'وقت ضايع على الموبايل',
    },
  ];

  const faqs = [
    {
      q: 'هل أبيكس فيت بديل للكوتش البشري بتاعي في الجيم؟',
      a: 'إطلاقاً، أبيكس فيت اتعمل عمداً ليكون مساعد ذكي للكوتش والمتدرب مع بعض. الكوتش البشري هو صاحب العين الخبيرة في تصحيح التكنيك وتوفير الأمان والدعم النفسي. مهمتنا هنا إننا نعفي الكوتش والمتدرب من إجهاد الحسابات: السعرات والماكروز بدقة، واقتراح بدائل التمارين وقت انشغال الأجهزة، وتتبع زيادة الأوزان بالأرقام، وبوابة خاصة للكوتش يتابع منها لاعبيه ويعدل خططهم بضغطة.',
    },
    {
      q: 'إزاي كوتشي في الجيم يقدر يتابعني من خلال المنصة؟',
      a: 'المنصة فيها بوابة للمدربين. الكوتش بيسجل حسابه ويولّد كود دعوة خاص بيه، وبمجرد ما تربط حسابك بكوده، يقدر يفتح لوحة تحكم حية يشوف فيها أوزانك والتمارين اللي سجلتها وماكروز أكلك، ويعدل لك السعرات والماكروز مباشرة من شاشته.',
    },
    {
      q: 'هل البرامج مخصصة للبنات والشباب ولا كلها زي بعض؟',
      a: 'مخصصة بالكامل. النظام عند التسجيل بيحدد جنس المتدرب ووزنه وطوله وهدفه الدقيق (تضخيم، تنشيف، فتنس، أو بناء قوام رياضي). برامج المتدربات بتركز على تمارين تشكيل القوام والتغذية المتوازنة مع واجهة وكوتش مؤنث، وبرامج الشباب بتركز على زيادة الأحمال وبناء الكتل العضلية المتناسقة.',
    },
    {
      q: 'لو رحت الجيم ولقيت الجهاز المكتوب في الخطة مشغول أعمل إيه؟',
      a: 'دي واحدة من أقوى ميزات المنصة. تفتح الشات مع الكوتش وتقوله: الجهاز الفلاني مشغول، إيه أحسن بديل بالدمبل؟ وهيرد عليك في اللحظة ببديل قريب في الحركة، بنفس عدد المجموعات والعدات، عشان تكمل تمرينك من غير ما تضيع وقت.',
    },
    {
      q: 'هل لازم أدفع عشان أستخدم المنصة ولا في باقة مجانية؟',
      a: 'تقدر تبدأ تدريبك مجاناً فوراً. الباقة المجانية بتوفر لك جدول تمرين كامل، وحاسبة التغذية والماكروز، ومؤقت الراحة الصوتي، وتصدير الخطة كملف، مع خمس استشارات يومية تتجدد كل 24 ساعة. وتقدر ترقّي لباقة المحترفين أو باقة الكوتش في أي وقت.',
    },
  ];

  const navLinks = [
    { href: '#coach-partner', label: 'الفكرة' },
    { href: '#features', label: 'الميزات' },
    { href: '#splits', label: 'أنظمة التمرين' },
    { href: '#exercises', label: 'التمارين' },
    { href: '#pricing', label: 'الباقات' },
    { href: '#faq', label: 'الأسئلة' },
  ];

  return (
    <div
      dir="rtl"
      className="min-h-screen bg-white"
      style={{ color: INK, fontFamily: 'var(--font-tajawal), system-ui, sans-serif' }}
    >
      {/* Navbar */}
      <nav className="sticky top-0 z-50 bg-white/95 backdrop-blur border-b" style={{ borderColor: LINE }}>
        <div className="max-w-6xl mx-auto px-4 sm:px-6 h-[72px] flex items-center justify-between gap-4">
          <Link href="/" aria-label="أبيكس فيت">
            <ApexLogo size="md" showText={true} />
          </Link>

          <div className="hidden lg:flex items-center gap-7 text-[13px] font-bold" style={{ color: MUTED }}>
            {navLinks.map((l) => (
              <a key={l.href} href={l.href} className="hover:opacity-70 transition-opacity">
                {l.label}
              </a>
            ))}
          </div>

          <div className="hidden md:flex items-center gap-3">
            <Link
              href="/auth"
              className="px-4 py-2.5 rounded-xl text-[12.5px] font-bold border transition-colors hover:bg-[#F4F4F5]"
              style={{ borderColor: LINE, color: INK }}
            >
              تسجيل الدخول
            </Link>
            <Link
              href="/auth?mode=signup"
              className="px-5 py-2.5 rounded-xl text-[12.5px] font-black text-white transition-opacity hover:opacity-90"
              style={{ backgroundColor: PRIMARY }}
            >
              ابدأ مجاناً
            </Link>
          </div>

          <div className="lg:hidden flex items-center gap-2">
            <Link
              href="/auth?mode=signup"
              className="px-3.5 py-2 rounded-lg text-[12px] font-black text-white"
              style={{ backgroundColor: PRIMARY }}
            >
              ابدأ مجاناً
            </Link>
            <button
              type="button"
              onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
              className="w-9 h-9 rounded-lg border flex items-center justify-center"
              style={{ borderColor: LINE, color: MUTED }}
              aria-label="القائمة"
            >
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" className="w-5 h-5">
                {mobileMenuOpen ? (
                  <path d="M6 6l12 12M18 6L6 18" strokeLinecap="round" />
                ) : (
                  <path d="M4 7h16M4 12h16M4 17h16" strokeLinecap="round" />
                )}
              </svg>
            </button>
          </div>
        </div>

        {mobileMenuOpen && (
          <div className="lg:hidden border-t bg-white px-4 py-4 space-y-1" style={{ borderColor: LINE }}>
            {navLinks.map((l) => (
              <a
                key={l.href}
                href={l.href}
                onClick={() => setMobileMenuOpen(false)}
                className="block py-2.5 text-[13px] font-bold"
                style={{ color: INK }}
              >
                {l.label}
              </a>
            ))}
            <div className="pt-3 border-t" style={{ borderColor: LINE }}>
              <Link href="/auth" className="block text-center py-2.5 rounded-xl text-[12.5px] font-bold border" style={{ borderColor: LINE, color: INK }}>
                تسجيل الدخول
              </Link>
            </div>
          </div>
        )}
      </nav>

      {/* Hero */}
      <header className="max-w-6xl mx-auto px-4 sm:px-6 pt-12 pb-16 sm:pt-20 sm:pb-24">
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-10 lg:gap-14 items-center">
          <div className="space-y-6">
            <span
              className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full text-[11.5px] font-bold"
              style={{ backgroundColor: '#FFF0E9', color: PRIMARY }}
            >
              <span className="w-1.5 h-1.5 rounded-full" style={{ backgroundColor: PRIMARY }} />
              منصة تدريب وتغذية لكمال الأجسام والفتنس
            </span>

            <h1 className="text-[34px] sm:text-[52px] font-black leading-[1.25] tracking-tight">
              وحش في الجيم،
              <br />
              دقيق في علم التدريب.
            </h1>

            <p className="text-[14.5px] sm:text-base leading-relaxed" style={{ color: MUTED }}>
              منصتك الرياضية المتكاملة لحساب السعرات والماكروز بدقة الغرام، وتفصيل جداول التدريب بزيادة تدريجية في الأحمال، ومتابعة خطوة بخطوة مع كوتشك.
            </p>

            <div
              className="rounded-2xl border p-4 flex items-start gap-3"
              style={{ borderColor: LINE, backgroundColor: '#F4F4F5' }}
            >
              <span className="shrink-0 mt-0.5" style={{ color: PRIMARY }}>
                <Icon name="shield" className="w-5 h-5" />
              </span>
              <p className="text-[12.5px] sm:text-[13px] font-bold leading-relaxed" style={{ color: INK }}>
                مساعد ذكي لك ولكوتشك البشري، ومش بديل عنه إطلاقاً. إحنا بنشيل عنه صداع الحسابات عشان يركز على توجيهك وتحفيزك.
              </p>
            </div>

            <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-3 pt-1">
              <Link
                href="/auth?mode=signup"
                className="inline-flex items-center justify-center gap-2 px-7 py-3.5 rounded-xl text-[14px] font-black text-white transition-opacity hover:opacity-90"
                style={{ backgroundColor: PRIMARY }}
              >
                ابدأ فورمة أحلامك مجاناً
                <Icon name="arrow" className="w-4 h-4" />
              </Link>
              <a
                href="#coach-partner"
                className="inline-flex items-center justify-center px-5 py-3.5 rounded-xl text-[13px] font-bold border transition-colors hover:bg-[#F4F4F5]"
                style={{ borderColor: LINE, color: INK }}
              >
                إزاي يساعد الكوتش؟
              </a>
            </div>
          </div>

          <div className="relative rounded-3xl overflow-hidden border" style={{ borderColor: LINE }}>
            <Image
              src="/images/landing_hero_bodybuilder.jpg"
              alt="لاعب كمال أجسام أثناء التمرين"
              width={900}
              height={1000}
              priority
              sizes="(max-width: 1024px) 100vw, 50vw"
              className="object-cover w-full h-[320px] sm:h-[440px] lg:h-[520px]"
            />
          </div>
        </div>
      </header>

      {/* Coach partner */}
      <section id="coach-partner" className="scroll-mt-20 py-16 sm:py-24" style={{ backgroundColor: '#F4F4F5' }}>
        <div className="max-w-6xl mx-auto px-4 sm:px-6">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-10 lg:gap-14 items-center">
            <div className="relative rounded-3xl overflow-hidden border bg-white" style={{ borderColor: LINE }}>
              <Image
                src="/images/coach_athlete_collaboration.jpg"
                alt="مدرب بيشرح لمتدرب في الجيم"
                width={800}
                height={600}
                sizes="(max-width: 1024px) 100vw, 50vw"
                className="object-cover w-full h-[260px] sm:h-[360px]"
              />
            </div>

            <div className="space-y-5">
              <span className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full text-[11.5px] font-bold bg-white" style={{ color: PRIMARY }}>
                <Icon name="coach" className="w-4 h-4" />
                فلسفة المنصة
              </span>

              <h2 className="text-[26px] sm:text-[38px] font-black leading-tight">
                ليه الذكاء الاصطناعي عمره ما هيكون بديل للكوتش البشري؟
              </h2>

              <p className="text-[13.5px] sm:text-[15px] leading-relaxed" style={{ color: MUTED }}>
                في عالم الجيم والحديد، مفيش خوارزمية في الدنيا تعوّض عين الكوتش وهو واقف جنبك على البنش، يعدل زاوية كوعك، أو يزقّك في آخر عدتين. اللي بيكبر العضلة فعلاً هو خبرته، وإحنا بنحميه من الحسابات عشان يفضل مركز فيها.
              </p>

              <div className="space-y-3">
                {[
                  {
                    icon: 'chart' as IconName,
                    title: 'بنشيل عن الكوتش إجهاد الأرقام',
                    body: 'الكوتش مش آلة حاسبة. المنصة بتحسب سعراتك بالجرام وتقترح أوزانك الجاية، عشان الكوتش يوفّر طاقته للمتابعة والتوجيه.',
                  },
                  {
                    icon: 'coach' as IconName,
                    title: 'بوابة للمدربين',
                    body: 'أي مدرب يولّد كود دعوة خاص بيه، يربط لاعبيه في شاشة واحدة، ويعدل ماكروز وجداول التمارين لكل متدرب في ثواني.',
                  },
                  {
                    icon: 'chat' as IconName,
                    title: 'مساعد طوارئ للمتدرب جوه الجيم',
                    body: 'الكوتش مش فاضي 24 ساعة، والمنصة بترد عليك في اللحظة ببدائل آمنة معتمدة رياضياً لو لقيت جهاز مشغول.',
                  },
                ].map((p) => (
                  <div key={p.title} className="rounded-2xl bg-white border p-4 flex items-start gap-3" style={{ borderColor: LINE }}>
                    <span className="shrink-0 mt-0.5" style={{ color: PRIMARY }}>
                      <Icon name={p.icon} className="w-5 h-5" />
                    </span>
                    <div>
                      <h3 className="text-[13.5px] font-black">{p.title}</h3>
                      <p className="text-[12px] mt-1 leading-relaxed" style={{ color: MUTED }}>
                        {p.body}
                      </p>
                    </div>
                  </div>
                ))}
              </div>

              <Link
                href="/auth"
                className="inline-flex items-center gap-2 px-5 py-3 rounded-xl text-[12.5px] font-black border transition-colors hover:bg-white"
                style={{ borderColor: PRIMARY, color: PRIMARY }}
              >
                دخول الكباتن والمدربين
                <Icon name="arrow" className="w-4 h-4" />
              </Link>
            </div>
          </div>
        </div>
      </section>

      {/* Features */}
      <section id="features" className="scroll-mt-20 py-16 sm:py-24">
        <div className="max-w-6xl mx-auto px-4 sm:px-6">
          <div className="max-w-2xl space-y-3 mb-10 sm:mb-14">
            <span className="text-[11.5px] font-black" style={{ color: PRIMARY }}>
              اللي بتعمله المنصة
            </span>
            <h2 className="text-[26px] sm:text-[38px] font-black leading-tight">كل اللي تحتاجه للوصول لأحسن مستوى ليك</h2>
            <p className="text-[13px] sm:text-[14.5px] leading-relaxed" style={{ color: MUTED }}>
              أدوات مبنية على أساسيات التدريب والتغذية، مش وعود تسويقية.
            </p>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {features.map((f) => (
              <div key={f.title} className="rounded-2xl border p-5 transition-colors hover:border-[#F0531B]/40" style={{ borderColor: LINE }}>
                <span
                  className="w-10 h-10 rounded-xl flex items-center justify-center mb-4"
                  style={{ backgroundColor: '#FFF0E9', color: PRIMARY }}
                >
                  <Icon name={f.icon} className="w-5 h-5" />
                </span>
                <h3 className="text-[14px] font-black mb-1.5">{f.title}</h3>
                <p className="text-[12.5px] leading-relaxed" style={{ color: MUTED }}>
                  {f.body}
                </p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Splits */}
      <section id="splits" className="scroll-mt-20 py-16 sm:py-24" style={{ backgroundColor: '#F4F4F5' }}>
        <div className="max-w-5xl mx-auto px-4 sm:px-6">
          <div className="max-w-2xl space-y-3 mb-8">
            <span className="text-[11.5px] font-black" style={{ color: PRIMARY }}>
              أنظمة التدريب
            </span>
            <h2 className="text-[26px] sm:text-[38px] font-black leading-tight">اختار النظام اللي يناسب وقتك ومستواك</h2>
            <p className="text-[13px] sm:text-[14.5px] leading-relaxed" style={{ color: MUTED }}>
              تقدر تغيّر نظامك في أي وقت، والجداول والأيام بتتحدث معاك.
            </p>
          </div>

          <div className="flex flex-wrap gap-2 mb-5">
            {(['ppl', 'upper_lower', 'arnold', 'full_body'] as const).map((key) => {
              const active = activeSplitTab === key;
              return (
                <button
                  key={key}
                  type="button"
                  onClick={() => setActiveSplitTab(key)}
                  className="px-4 py-2.5 rounded-xl text-[12.5px] font-black border transition-colors"
                  style={
                    active
                      ? { backgroundColor: PRIMARY, borderColor: PRIMARY, color: '#FFFFFF' }
                      : { backgroundColor: '#FFFFFF', borderColor: LINE, color: MUTED }
                  }
                >
                  {splitsData[key].short}
                </button>
              );
            })}
          </div>

          <div className="rounded-3xl border bg-white p-5 sm:p-7" style={{ borderColor: LINE }}>
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-5 border-b" style={{ borderColor: LINE }}>
              <div>
                <span className="text-[11px] font-black" style={{ color: PRIMARY }}>
                  {splitsData[activeSplitTab].badge}
                </span>
                <h3 className="text-[19px] sm:text-[22px] font-black mt-1">{splitsData[activeSplitTab].title}</h3>
                <p className="text-[12.5px] mt-1 leading-relaxed" style={{ color: MUTED }}>
                  {splitsData[activeSplitTab].subtitle}
                </p>
              </div>
              <Link
                href="/auth?mode=signup"
                className="shrink-0 text-center px-4 py-2.5 rounded-xl text-[12px] font-black border transition-colors hover:bg-[#FFF0E9]"
                style={{ borderColor: PRIMARY, color: PRIMARY }}
              >
                اختار الجدول ده
              </Link>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-5">
              {splitsData[activeSplitTab].days.map((day, idx) => (
                <div key={idx} className="rounded-2xl border p-4 flex items-start gap-3" style={{ borderColor: LINE }}>
                  <span
                    className="shrink-0 w-6 h-6 rounded-full flex items-center justify-center text-[11px] font-black"
                    style={{ backgroundColor: '#FFF0E9', color: PRIMARY }}
                  >
                    {idx + 1}
                  </span>
                  <div>
                    <h4 className="text-[13px] font-black">{day.name}</h4>
                    <p className="text-[12px] mt-1 leading-relaxed" style={{ color: MUTED }}>
                      {day.focus}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* Exercises */}
      <section id="exercises" className="scroll-mt-20 py-16 sm:py-24">
        <div className="max-w-6xl mx-auto px-4 sm:px-6">
          <div className="max-w-2xl space-y-3 mb-10">
            <span className="text-[11.5px] font-black" style={{ color: PRIMARY }}>
              التمارين
            </span>
            <h2 className="text-[26px] sm:text-[38px] font-black leading-tight">تمارين أساسية بشرح واضح</h2>
            <p className="text-[13px] sm:text-[14.5px] leading-relaxed" style={{ color: MUTED }}>
              كل تمرين في المنصة معاه صورة توضيحية للتكنيك، والعضلات المستهدفة، والأوزان المقترحة.
            </p>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {exerciseShowcase.map((ex) => (
              <div key={ex.name} className="rounded-2xl border overflow-hidden bg-white" style={{ borderColor: LINE }}>
                <div className="relative h-44 w-full">
                  <Image
                    src={ex.image}
                    alt={ex.name}
                    fill
                    sizes="(max-width: 768px) 100vw, 33vw"
                    className="object-cover"
                  />
                  <span className="absolute top-3 right-3 px-2.5 py-1 rounded-full text-[10px] font-black bg-white/95" style={{ color: PRIMARY }}>
                    {ex.badge}
                  </span>
                </div>
                <div className="p-4 space-y-2">
                  <h3 className="text-[14px] font-black">{ex.name}</h3>
                  <p className="text-[12px] leading-relaxed" style={{ color: MUTED }}>
                    <span className="font-bold" style={{ color: INK }}>
                      العضلات المستهدفة:{' '}
                    </span>
                    {ex.target}
                  </p>
                  <div className="pt-2 border-t flex items-center justify-between gap-2" style={{ borderColor: LINE }}>
                    <span className="text-[11.5px]" style={{ color: MUTED }}>
                      البروتوكول المقترح
                    </span>
                    <span className="text-[11.5px] font-black" style={{ color: PRIMARY }}>
                      {ex.sets}
                    </span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Comparison */}
      <section className="py-16 sm:py-24" style={{ backgroundColor: '#F4F4F5' }}>
        <div className="max-w-5xl mx-auto px-4 sm:px-6">
          <div className="max-w-2xl space-y-3 mb-8">
            <h2 className="text-[26px] sm:text-[38px] font-black leading-tight">إيه الفرق بين المنصة والتدريب العشوائي؟</h2>
            <p className="text-[13px] sm:text-[14.5px] leading-relaxed" style={{ color: MUTED }}>
              مقارنة بين ثلاث طرق للتدريب، والفرق في كل واحدة.
            </p>
          </div>

          {/* Mobile: one card per row */}
          <div className="sm:hidden space-y-2.5">
            {comparisonRows.map((row) => (
              <div key={row.feature} className="rounded-2xl border bg-white p-4" style={{ borderColor: LINE }}>
                <h3 className="text-[13px] font-black mb-2.5">{row.feature}</h3>
                <div className="space-y-1.5">
                  <div className="flex items-start gap-2 text-[12.5px]">
                    <span className="shrink-0 mt-0.5" style={{ color: PRIMARY }}>
                      <Icon name="check" className="w-4 h-4" />
                    </span>
                    <span>
                      <span className="font-black" style={{ color: PRIMARY }}>
                        أبيكس فيت + الكوتش:{' '}
                      </span>
                      <span className="font-bold">{row.ours}</span>
                    </span>
                  </div>
                  <div className="flex items-start gap-2 text-[12px]" style={{ color: MUTED }}>
                    <span className="shrink-0 mt-0.5">
                      <Icon name="minus" className="w-4 h-4" />
                    </span>
                    <span>
                      <span className="font-bold">تطبيقات جاهزة: </span>
                      {row.apps}
                    </span>
                  </div>
                  <div className="flex items-start gap-2 text-[12px]" style={{ color: MUTED }}>
                    <span className="shrink-0 mt-0.5">
                      <Icon name="minus" className="w-4 h-4" />
                    </span>
                    <span>
                      <span className="font-bold">تدريب عشوائي: </span>
                      {row.random}
                    </span>
                  </div>
                </div>
              </div>
            ))}
          </div>

          <div className="hidden sm:block overflow-x-auto rounded-2xl border bg-white" style={{ borderColor: LINE }}>
            <table className="w-full text-right text-[12.5px]">
              <thead>
                <tr className="border-b" style={{ borderColor: LINE }}>
                  <th className="p-4 font-bold" style={{ color: MUTED }}>
                    الميزة
                  </th>
                  <th className="p-4 font-black text-center" style={{ color: PRIMARY }}>
                    أبيكس فيت + الكوتش
                  </th>
                  <th className="p-4 font-bold text-center" style={{ color: MUTED }}>
                    تطبيقات جاهزة
                  </th>
                  <th className="p-4 font-bold text-center" style={{ color: MUTED }}>
                    تدريب عشوائي
                  </th>
                </tr>
              </thead>
              <tbody>
                {comparisonRows.map((row, i) => (
                  <tr key={row.feature} className={i < comparisonRows.length - 1 ? 'border-b' : ''} style={{ borderColor: LINE }}>
                    <td className="p-4 font-bold">{row.feature}</td>
                    <td className="p-4 text-center">
                      <span className="inline-flex items-center gap-1.5 font-black" style={{ color: PRIMARY }}>
                        <Icon name="check" className="w-4 h-4" />
                        {row.ours}
                      </span>
                    </td>
                    <td className="p-4 text-center" style={{ color: MUTED }}>
                      <span className="inline-flex items-center gap-1.5">
                        <Icon name="minus" className="w-4 h-4" />
                        {row.apps}
                      </span>
                    </td>
                    <td className="p-4 text-center" style={{ color: MUTED }}>
                      <span className="inline-flex items-center gap-1.5">
                        <Icon name="minus" className="w-4 h-4" />
                        {row.random}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </section>

      {/* Pricing */}
      <section id="pricing" className="scroll-mt-20 py-16 sm:py-24">
        <div className="max-w-6xl mx-auto px-4 sm:px-6">
          <div className="max-w-2xl space-y-3 mb-10">
            <span className="text-[11.5px] font-black" style={{ color: PRIMARY }}>
              الباقات
            </span>
            <h2 className="text-[26px] sm:text-[38px] font-black leading-tight">اختار الباقة اللي تبدأ بيها</h2>
            <p className="text-[13px] sm:text-[14.5px] leading-relaxed" style={{ color: MUTED }}>
              تبدأ مجاناً، أو تنضم للمحترفين أو باقة الكوتش مع مدرب معتمد.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {/* Free */}
            <div className="rounded-2xl border p-5 flex flex-col justify-between gap-6" style={{ borderColor: LINE }}>
              <div className="space-y-3">
                <span className="inline-block px-2.5 py-1 rounded-full text-[11px] font-bold" style={{ backgroundColor: '#F4F4F5', color: MUTED }}>
                  الباقة المجانية
                </span>
                <div className="flex items-end gap-1.5">
                  <span className="text-[34px] font-black leading-none">0</span>
                  <span className="text-[12px] font-bold pb-1" style={{ color: MUTED }}>
                    جنيه، مجاناً للأبد
                  </span>
                </div>
                <p className="text-[12px] leading-relaxed" style={{ color: MUTED }}>
                  لكل واحد عايز يبدأ تدريب منظم ويحسب سعراته من غير تكلفة.
                </p>
                <ul className="space-y-2 pt-3 border-t text-[12.5px]" style={{ borderColor: LINE }}>
                  {['جدول تدريب متكامل للهدف', 'حساب السعرات والماكروز بالجرام', '5 استشارات يومية تتجدد كل 24 ساعة', 'مؤقت الراحة الصوتي وتصدير الخطة'].map((item) => (
                    <li key={item} className="flex items-start gap-2">
                      <span className="shrink-0 mt-0.5" style={{ color: PRIMARY }}>
                        <Icon name="check" className="w-4 h-4" />
                      </span>
                      <span>{item}</span>
                    </li>
                  ))}
                </ul>
              </div>
              <Link
                href="/auth?mode=signup"
                className="block text-center py-3 rounded-xl text-[12.5px] font-black border transition-colors hover:bg-[#F4F4F5]"
                style={{ borderColor: LINE, color: INK }}
              >
                ابدأ مجاناً
              </Link>
            </div>

            {/* Pro */}
            <div className="rounded-2xl border-2 p-5 flex flex-col justify-between gap-6 relative" style={{ borderColor: PRIMARY }}>
              <span
                className="absolute -top-3 right-5 px-3 py-1 rounded-full text-[10.5px] font-black text-white"
                style={{ backgroundColor: PRIMARY }}
              >
                الأكثر طلباً
              </span>
              <div className="space-y-3">
                <span className="inline-block px-2.5 py-1 rounded-full text-[11px] font-bold" style={{ backgroundColor: '#FFF0E9', color: PRIMARY }}>
                  باقة المحترفين
                </span>
                <div className="flex items-end gap-1.5">
                  <span className="text-[34px] font-black leading-none">199</span>
                  <span className="text-[12px] font-bold pb-1" style={{ color: MUTED }}>
                    جنيه في الشهر
                  </span>
                </div>
                <p className="text-[12px] leading-relaxed" style={{ color: MUTED }}>
                  للاعب الجاد اللي عايز كوتش ذكي بلا حدود وبدائل لحظية.
                </p>
                <ul className="space-y-2 pt-3 border-t text-[12.5px]" style={{ borderColor: LINE }}>
                  {['شات بلا كوتة اليوم', 'تحليل أوزانك واقتراح الزيادة الجاية', 'بدائل فورية للأجهزة والأكل بالجرام', 'أولوية في الردود'].map((item) => (
                    <li key={item} className="flex items-start gap-2">
                      <span className="shrink-0 mt-0.5" style={{ color: PRIMARY }}>
                        <Icon name="check" className="w-4 h-4" />
                      </span>
                      <span>{item}</span>
                    </li>
                  ))}
                </ul>
              </div>
              <Link
                href="/auth?mode=signup"
                className="block text-center py-3 rounded-xl text-[12.5px] font-black text-white transition-opacity hover:opacity-90"
                style={{ backgroundColor: PRIMARY }}
              >
                اشترك في باقة المحترفين
              </Link>
            </div>

            {/* VIP */}
            <div className="rounded-2xl border p-5 flex flex-col justify-between gap-6" style={{ borderColor: LINE }}>
              <div className="space-y-3">
                <span className="inline-block px-2.5 py-1 rounded-full text-[11px] font-bold" style={{ backgroundColor: '#F4F4F5', color: MUTED }}>
                  كوتش بشري + ذكاء اصطناعي
                </span>
                <div className="flex items-end gap-1.5">
                  <span className="text-[34px] font-black leading-none">499</span>
                  <span className="text-[12px] font-bold pb-1" style={{ color: MUTED }}>
                    جنيه في الشهر
                  </span>
                </div>
                <p className="text-[12px] leading-relaxed" style={{ color: MUTED }}>
                  التجربة الكاملة: مدرب معتمد يتابعك من المنصة، وكوتش ذكي بلا حدود.
                </p>
                <ul className="space-y-2 pt-3 border-t text-[12.5px]" style={{ borderColor: LINE }}>
                  {['ربط مباشر بمدرب معتمد من بوابة المدربين', 'مراجعة أسبوعية للصور والوزن', 'كوتشك بيعدل سعراتك وتمارينك', 'كوتش ذكي بلا حدود في أي وقت'].map((item) => (
                    <li key={item} className="flex items-start gap-2">
                      <span className="shrink-0 mt-0.5" style={{ color: PRIMARY }}>
                        <Icon name="check" className="w-4 h-4" />
                      </span>
                      <span>{item}</span>
                    </li>
                  ))}
                </ul>
              </div>
              <Link
                href="/auth?mode=signup"
                className="block text-center py-3 rounded-xl text-[12.5px] font-black border transition-colors hover:bg-[#F4F4F5]"
                style={{ borderColor: LINE, color: INK }}
              >
                انضم لباقة الكوتش
              </Link>
            </div>
          </div>
        </div>
      </section>

      {/* FAQ */}
      <section id="faq" className="scroll-mt-20 py-16 sm:py-24" style={{ backgroundColor: '#F4F4F5' }}>
        <div className="max-w-3xl mx-auto px-4 sm:px-6">
          <div className="space-y-3 mb-8">
            <span className="text-[11.5px] font-black" style={{ color: PRIMARY }}>
              إجابات واضحة
            </span>
            <h2 className="text-[26px] sm:text-[38px] font-black leading-tight">الأسئلة الشائعة</h2>
          </div>

          <div className="space-y-2.5">
            {faqs.map((faq, idx) => {
              const open = expandedFaq === idx;
              return (
                <div key={faq.q} className="rounded-2xl border bg-white overflow-hidden" style={{ borderColor: LINE }}>
                  <button
                    type="button"
                    onClick={() => setExpandedFaq(open ? null : idx)}
                    className="w-full p-4 text-right flex items-center justify-between gap-3"
                    aria-expanded={open}
                  >
                    <span className="text-[13.5px] font-black">{faq.q}</span>
                    <span className="shrink-0" style={{ color: open ? PRIMARY : MUTED }}>
                      <Icon name={open ? 'minus' : 'plus'} className="w-4 h-4" />
                    </span>
                  </button>
                  {open && (
                    <div className="px-4 pb-4 text-[12.5px] leading-relaxed border-t pt-3" style={{ color: MUTED, borderColor: LINE }}>
                      {faq.a}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* Final CTA */}
      <section className="py-16 sm:py-24">
        <div className="max-w-4xl mx-auto px-4 sm:px-6">
          <div className="rounded-3xl px-6 py-12 sm:px-12 sm:py-16 text-center space-y-5" style={{ backgroundColor: '#FFF0E9' }}>
            <h2 className="text-[26px] sm:text-[38px] font-black leading-tight">جاهز تكسر أرقامك وتبني فورمة تفتخر بيها؟</h2>
            <p className="max-w-xl mx-auto text-[13px] sm:text-[14.5px] leading-relaxed" style={{ color: MUTED }}>
              ابدأ مجاناً النهاردة: جدول تمرين كامل، حساب دقيق لماكروزك، ومؤقت راحة في جيبك.
            </p>
            <div className="flex flex-col sm:flex-row items-stretch sm:items-center justify-center gap-3 pt-2">
              <Link
                href="/auth?mode=signup"
                className="inline-flex items-center justify-center gap-2 px-8 py-3.5 rounded-xl text-[14px] font-black text-white transition-opacity hover:opacity-90"
                style={{ backgroundColor: PRIMARY }}
              >
                انضم الآن مجاناً
                <Icon name="arrow" className="w-4 h-4" />
              </Link>
              <Link
                href="/auth"
                className="inline-flex items-center justify-center px-6 py-3.5 rounded-xl text-[13px] font-bold border bg-white transition-colors hover:bg-[#F4F4F5]"
                style={{ borderColor: LINE, color: INK }}
              >
                تسجيل الدخول
              </Link>
            </div>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="py-10 border-t" style={{ borderColor: LINE }}>
        <div className="max-w-6xl mx-auto px-4 sm:px-6 flex flex-col md:flex-row items-center justify-between gap-6">
          <ApexLogo size="sm" showText={true} />

          <div className="flex flex-wrap items-center justify-center gap-5 text-[12px] font-bold" style={{ color: MUTED }}>
            {navLinks.map((l) => (
              <a key={l.href} href={l.href} className="hover:opacity-70 transition-opacity">
                {l.label}
              </a>
            ))}
            <Link href="/auth" className="hover:opacity-70 transition-opacity">
              تسجيل الدخول
            </Link>
          </div>

          <div className="text-[11.5px] text-center md:text-left" style={{ color: MUTED }}>
            © {new Date().getFullYear()} أبيكس فيت. كل الحقوق محفوظة.
          </div>
        </div>
      </footer>
    </div>
  );
}
