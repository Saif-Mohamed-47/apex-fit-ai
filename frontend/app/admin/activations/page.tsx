'use client';

import { useCallback, useEffect, useState } from 'react';
import Link from 'next/link';
import { toast } from 'react-hot-toast';
import '@/app/dashboard/dashboard.css';
import { errorMessage } from '@/lib/errors';

interface ActivationRequest {
  id: number;
  plan_months: number;
  amount_egp: number;
  method: string;
  reference: string;
  proof_url?: string | null;
  status: string;
  created_at?: string | null;
  coach_email?: string | null;
  coach_name?: string | null;
}

const methodAr = (id: string) =>
  id === 'instapay' ? 'InstaPay' : id === 'vodafone_cash' ? 'فودافون كاش' : id;

const whenAr = (iso?: string | null) => {
  if (!iso) return '';
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return '';
  return new Intl.DateTimeFormat('ar-EG-u-nu-latn', {
    day: 'numeric',
    month: 'long',
    hour: '2-digit',
    minute: '2-digit',
  }).format(date);
};

export default function AdminActivationsPage() {
  const [rows, setRows] = useState<ActivationRequest[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<number | null>(null);
  const [rejectingId, setRejectingId] = useState<number | null>(null);
  const [reason, setReason] = useState('');

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch('/api/admin/activations');
      if (res.status === 403) {
        setError('الصفحة دي للمشرفين بس.');
        setRows([]);
        return;
      }
      if (!res.ok) throw new Error('مش قادر أجيب الطلبات دلوقتي.');
      setRows(await res.json());
    } catch (err) {
      setError(errorMessage(err, 'مش قادر أجيب الطلبات دلوقتي.'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    queueMicrotask(() => {
      load();
    });
  }, [load]);

  const approve = async (id: number) => {
    setBusyId(id);
    try {
      const res = await fetch(`/api/admin/activations/${id}/approve`, { method: 'POST' });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.detail || data.error || 'مش قادر أوافق على الطلب.');
      toast.success('الرخصة اتفعّلت');
      setRows((prev) => prev.filter((row) => row.id !== id));
    } catch (err) {
      toast.error(errorMessage(err, 'مش قادر أوافق على الطلب.'));
    } finally {
      setBusyId(null);
    }
  };

  const reject = async (id: number) => {
    if (reason.trim().length < 3) {
      toast.error('اكتب سبب الرفض، المدرب هيشوفه.');
      return;
    }
    setBusyId(id);
    try {
      const res = await fetch(`/api/admin/activations/${id}/reject`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ reason }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.detail || data.error || 'مش قادر أرفض الطلب.');
      toast.success('الطلب اترفض والسبب اتبعت للمدرب');
      setRows((prev) => prev.filter((row) => row.id !== id));
      setRejectingId(null);
      setReason('');
    } catch (err) {
      toast.error(errorMessage(err, 'مش قادر أرفض الطلب.'));
    } finally {
      setBusyId(null);
    }
  };

  return (
    <div className="apx" dir="rtl" lang="ar" style={{ paddingTop: 20 }}>
      <div className="max-w-4xl mx-auto space-y-6 relative z-10">
        <header className="rounded-3xl border border-[#E9E9EB] bg-white p-5 sm:p-6 flex items-center justify-between gap-3">
          <div>
            <h1 className="text-lg sm:text-2xl font-black text-[#131316]">طلبات تفعيل المدربين</h1>
            <p className="text-[#6B6B74] text-[11.5px] sm:text-[12.5px] mt-1 leading-relaxed">
              كل طلب هنا تحويل يدوي المدرب قال إنه عمله. الموافقة بتفعّل رخصته وتفتح له إصدار الأكواد.
            </p>
          </div>
          <Link href="/coach/dashboard" className="shrink-0 text-[11.5px] font-bold text-[#6B6B74] hover:text-[#131316]">
            رجوع
          </Link>
        </header>

        {error ? (
          <div className="rounded-2xl border border-[#F0531B]/20 bg-[#FFF0E9] px-4 py-3 text-[12px] font-bold text-[#131316]">
            {error}
          </div>
        ) : loading ? (
          <div className="py-16 text-center text-[#6B6B74] text-[12.5px]">بنحمّل الطلبات...</div>
        ) : rows.length === 0 ? (
          <div className="rounded-3xl border border-[#E9E9EB] bg-white p-10 text-center space-y-2">
            <p className="text-lg font-black text-[#131316]">مفيش طلبات مستنية</p>
            <p className="text-[12px] text-[#6B6B74]">أي طلب جديد هيظهر هنا على طول.</p>
          </div>
        ) : (
          <ul className="space-y-3">
            {rows.map((row) => (
              <li key={row.id} className="rounded-2xl border border-[#E9E9EB] bg-white p-4 sm:p-5 space-y-3">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div className="min-w-0">
                    <p className="text-[13.5px] font-black text-[#131316] truncate">
                      {row.coach_name || row.coach_email || `مدرب #${row.id}`}
                    </p>
                    <p className="text-[11px] text-[#6B6B74] truncate">{row.coach_email}</p>
                  </div>
                  <p className="font-mono text-[13px] font-black text-[#F0531B] shrink-0">{row.amount_egp} ج.م</p>
                </div>

                <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-[11px]">
                  <div>
                    <p className="text-[#6B6B74]">الطريقة</p>
                    <p className="font-bold text-[#131316]">{methodAr(row.method)}</p>
                  </div>
                  <div>
                    <p className="text-[#6B6B74]">رقم العملية</p>
                    <p className="font-mono font-bold text-[#131316] select-all">{row.reference}</p>
                  </div>
                  <div>
                    <p className="text-[#6B6B74]">المدة</p>
                    <p className="font-bold text-[#131316]">{row.plan_months} شهر</p>
                  </div>
                  <div>
                    <p className="text-[#6B6B74]">اتقدم</p>
                    <p className="font-bold text-[#131316]">{whenAr(row.created_at)}</p>
                  </div>
                </div>

                {row.proof_url ? (
                  <a href={row.proof_url} target="_blank" rel="noopener noreferrer" className="inline-block text-[11.5px] font-bold text-[#F0531B] hover:underline" dir="ltr">
                    {row.proof_url}
                  </a>
                ) : null}

                {rejectingId === row.id ? (
                  <div className="space-y-2">
                    <textarea
                      value={reason}
                      onChange={(e) => setReason(e.target.value)}
                      rows={2}
                      placeholder="سبب الرفض — المدرب هيشوفه"
                      className="w-full rounded-xl border border-[#E9E9EB] bg-[#F4F4F5] px-3 py-2 text-[12px] text-[#131316] outline-none focus:ring-2 focus:ring-[#F0531B]/25"
                    />
                    <div className="flex gap-2">
                      <button
                        type="button"
                        onClick={() => reject(row.id)}
                        disabled={busyId === row.id}
                        className="px-4 py-2 rounded-xl bg-[#F0531B] text-white font-bold text-[11.5px] disabled:opacity-60"
                      >
                        {busyId === row.id ? '...' : 'تأكيد الرفض'}
                      </button>
                      <button
                        type="button"
                        onClick={() => {
                          setRejectingId(null);
                          setReason('');
                        }}
                        className="px-4 py-2 rounded-xl bg-[#F4F4F5] text-[#131316] font-bold text-[11.5px]"
                      >
                        إلغاء
                      </button>
                    </div>
                  </div>
                ) : (
                  <div className="flex gap-2">
                    <button
                      type="button"
                      onClick={() => approve(row.id)}
                      disabled={busyId === row.id}
                      className="px-4 py-2 rounded-xl bg-[#F0531B] hover:bg-[#d94815] text-white font-bold text-[11.5px] disabled:opacity-60"
                    >
                      {busyId === row.id ? '...' : 'وافق وفعّل الرخصة'}
                    </button>
                    <button
                      type="button"
                      onClick={() => {
                        setRejectingId(row.id);
                        setReason('');
                      }}
                      className="px-4 py-2 rounded-xl bg-[#F4F4F5] text-[#131316] font-bold text-[11.5px]"
                    >
                      ارفض
                    </button>
                  </div>
                )}
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}
