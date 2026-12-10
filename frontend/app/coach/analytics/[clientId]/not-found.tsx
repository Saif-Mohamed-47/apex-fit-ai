import Link from 'next/link';
import '@/app/dashboard/dashboard.css';
import ApexMark from '@/components/ApexMark';

export default function ClientNotFound() {
  return (
    <div className="apx" dir="rtl" lang="ar">
      <div className="mx-auto w-full max-w-[520px] px-[18px] lg:max-w-[760px]">
        <div className="flex items-center justify-between gap-3 py-5">
          <Link href="/coach/analytics" className="apx-link" style={{ textDecoration: 'none' }}>
            رجوع للتحليلات
          </Link>
          <div className="apx-brand" style={{ padding: 0 }}>
            <ApexMark size={22} />
            أبيكس فيت
          </div>
        </div>

        <h1 className="apx-h1">المتدرب مش موجود</h1>
        <p className="apx-sub">
          مفيش متدرب بالرقم ده في قائمتك. يا إما اتمسح، يا إما اللينك قديم.
        </p>

        <div className="apx-card mt-5">
          <p className="apx-sub">شوف قائمة متدربينك من التحليلات واختار واحد منها.</p>
          <Link
            href="/coach/analytics"
            className="mt-3 block rounded-xl bg-[#F0531B] py-3 text-center text-[13px] font-bold text-white"
          >
            التحليلات
          </Link>
        </div>
      </div>
    </div>
  );
}
