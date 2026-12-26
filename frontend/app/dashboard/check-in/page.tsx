'use client';

import { useState, useEffect } from 'react';
import { toast } from 'react-hot-toast';
import Link from 'next/link';
import '@/app/dashboard/dashboard.css';
import { arabicDate } from '@/lib/ar';
import type { CheckInRecord } from '@/lib/types';
import ApexMark from '@/components/ApexMark';

// The backend answers a rejected check-in with `detail`, either as a sentence
// (business rule) or as a validation list. Show the sentence as-is.
function readableError(data: unknown): string | null {
  if (!data || typeof data !== 'object') return null;
  const detail = (data as { detail?: unknown }).detail;
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail)) {
    const parts = detail
      .map((item) => (item && typeof item === 'object' ? (item as { msg?: string }).msg : null))
      .filter((msg): msg is string => Boolean(msg));
    if (parts.length) return parts.join(' · ');
  }
  return null;
}

export default function CheckInPage() {
  const [weightKg, setWeightKg] = useState<number | ''>('');
  const [sleepHours, setSleepHours] = useState<number | ''>(7.5);
  const [energyRating, setEnergyRating] = useState<number>(4);
  const [sorenessRating, setSorenessRating] = useState<number>(2);
  const [notes, setNotes] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [history, setHistory] = useState<CheckInRecord[]>([]);
  // What the scale said last time, so the empty field shows his own weight
  // instead of a stranger's number.
  const [knownWeight, setKnownWeight] = useState<number | null>(null);

  const fetchCheckInHistory = async () => {
    try {
      const res = await fetch('/api/check-ins');
      if (res.ok) {
        const data = await res.json();
        setHistory(data);
      }
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    // Deferred: the fetch flips a loading flag straight away, and doing that
    // inside the effect body renders the screen twice on mount.
    queueMicrotask(() => {
      fetchCheckInHistory();
      fetch('/api/me')
        .then((res) => (res.ok ? res.json() : null))
        .then((me) => {
          const weight = Number(me?.weight_kg);
          if (Number.isFinite(weight) && weight > 0) setKnownWeight(weight);
        })
        .catch(() => {
          // No weight to prefill is not an error: the field is still required.
        });
    });
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (weightKg === '') {
      toast.error('اكتب وزنك الحالي الأول.');
      return;
    }

    setSubmitting(true);
    setSubmitError(null);
    try {
      const res = await fetch('/api/check-ins', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          weight_kg: Number(weightKg),
          sleep_hours: sleepHours !== '' ? Number(sleepHours) : null,
          energy_rating: energyRating,
          soreness_rating: sorenessRating,
          client_notes: notes,
        }),
      });

      if (res.ok) {
        toast.success('تم إرسال التقرير الأسبوعي.');
        setWeightKg('');
        setNotes('');
        fetchCheckInHistory();
      } else {
        const data = await res.json().catch(() => null);
        setSubmitError(readableError(data) || 'مش قادرين نستقبل التقرير دلوقتي. جرّب تاني.');
      }
    } catch {
      setSubmitError('في مشكلة في الاتصال. جرّب تاني.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="apx" dir="rtl" lang="ar">
      <div className="apx-wrap apx-wrap-checkin">
        <div className="apx-row" style={{ padding: '20px 0 6px' }}>
          <Link href="/dashboard" className="apx-link" style={{ textDecoration: 'none' }}>
            رجوع للوحة
          </Link>
          <div className="apx-brand" style={{ padding: 0 }}>
            <ApexMark size={22} />
            أبيكس فيت
          </div>
        </div>

        <h1 className="apx-h1">تقرير الأسبوع</h1>
        <p className="apx-sub">وزن، نوم، وطاقة. الأرقام دي بتحدّث خطتك وتوصل للكوتش.</p>

        <div className="apx-checkin-cols">
        <form onSubmit={handleSubmit} style={{ marginTop: 0 }}>
          <div className="apx-card" style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
            <div className="apx-grid2">
              <div>
                <label className="apx-label">الوزن الحالي (كجم)</label>
                <input
                  type="number"
                  step="0.1"
                  placeholder={knownWeight !== null ? String(knownWeight) : 'وزنك بالكجم'}
                  required
                  value={weightKg}
                  onChange={(e) => setWeightKg(e.target.value === '' ? '' : parseFloat(e.target.value))}
                  className="apx-input"
                />
              </div>
              <div>
                <label className="apx-label">متوسط النوم (ساعة)</label>
                <input
                  type="number"
                  step="0.5"
                  placeholder="7.5"
                  value={sleepHours}
                  onChange={(e) => setSleepHours(e.target.value === '' ? '' : parseFloat(e.target.value))}
                  className="apx-input"
                />
              </div>
            </div>

            <div>
              <label className="apx-label">الطاقة (<span dir="ltr">1-5</span>)</label>
              <div className="apx-scale">
                {[1, 2, 3, 4, 5].map((val) => (
                  <button type="button" key={val} data-on={energyRating === val ? '1' : '0'} onClick={() => setEnergyRating(val)}>
                    {val}
                  </button>
                ))}
              </div>
            </div>

            <div>
              <label className="apx-label">شد العضلات (<span dir="ltr">1-5</span>)</label>
              <div className="apx-scale">
                {[1, 2, 3, 4, 5].map((val) => (
                  <button type="button" key={val} data-on={sorenessRating === val ? '1' : '0'} onClick={() => setSorenessRating(val)}>
                    {val}
                  </button>
                ))}
              </div>
            </div>

            <div>
              <label className="apx-label">ملاحظات للكوتش</label>
              <textarea
                rows={3}
                placeholder="إحساسك إيه الأسبوع ده؟"
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                className="apx-input"
                style={{ resize: 'vertical', lineHeight: 1.7 }}
              />
            </div>

            {submitError && (
              <p
                role="alert"
                style={{
                  background: '#FFF0E9',
                  border: '1px solid rgba(240,83,27,0.25)',
                  color: '#131316',
                  borderRadius: 12,
                  padding: '10px 12px',
                  fontSize: 12.5,
                  lineHeight: 1.7,
                }}
              >
                {submitError}
              </p>
            )}

            <button type="submit" disabled={submitting} className="apx-btn">
              {submitting ? 'بنبعت...' : 'احفظ التقرير'}
            </button>
          </div>
        </form>

        <div className="apx-checkin-side">
        <div className="dash-section-title" style={{ margin: '0 2px 12px' }}>
          تقاريرك السابقة
        </div>

        {history.length === 0 ? (
          <div className="apx-card">
            <p className="apx-sub">لسه مفيش تقارير. أول تقرير بيبدأ من هنا.</p>
          </div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
            {history.map((chk: CheckInRecord) => (
              <div key={chk.id} className="apx-card">
                <div className="apx-row">
                  <b style={{ fontSize: 15 }}>
                    {chk.weight_kg} كجم · نوم {chk.sleep_hours || '-'} ساعة
                  </b>
                  <span className="apx-muted" style={{ fontSize: 12 }}>
                    {arabicDate(new Date(chk.logged_at))}
                  </span>
                </div>
                <p className="apx-sub" style={{ marginTop: 6 }}>
                  {chk.client_notes || 'مفيش ملاحظات'}
                </p>
              </div>
            ))}
          </div>
        )}
        </div>
        </div>
      </div>
    </div>
  );
}
