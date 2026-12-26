'use client';

import { useCallback, useEffect, useState } from 'react';
import Link from 'next/link';
import { toast } from 'react-hot-toast';
import LogoutButton from '@/components/LogoutButton';
import '@/app/dashboard/dashboard.css';
import { errorMessage } from '@/lib/errors';

interface Overview {
  active_coaches: number;
  inactive_coaches: number;
  trainees: number;
  pending_requests: number;
  approved_total_egp: number;
  trainee_cap: number;
  month_revenue_egp: number;
  month_revenue_count: number;
  month: string;
  expiring_licenses: {
    coach_id: number;
    coach_email: string;
    coach_name?: string | null;
    expires_at: string;
    days_left: number;
  }[];
  coach_capacity: {
    coach_id: number;
    coach_email: string;
    coach_name?: string | null;
    is_coach_active: boolean;
    trainees: number;
    cap: number;
    left: number;
    over_cap: boolean;
  }[];
}

interface ActivationRow {
  id: number;
  plan_months: number;
  amount_egp: number;
  method: string;
  reference: string;
  proof_url?: string | null;
  status: string;
  created_at?: string | null;
  reviewed_at?: string | null;
  rejection_reason?: string | null;
  coach_email?: string | null;
  coach_name?: string | null;
  reviewed_by_email?: string | null;
}

interface PaymentRow {
  id: number;
  plan_id: string;
  plan_label: string;
  amount_egp: number;
  months: number;
  status: string;
  // A row is either a trainee's plan or a coach's license; the queue shows
  // both, and the label is what tells the owner which one they are approving.
  kind?: 'coach_license' | 'trainee_plan';
  user_role?: string | null;
  coach_license_active?: boolean | null;
  coach_license_expires_at?: string | null;
  note?: string | null;
  has_proof: boolean;
  created_at?: string | null;
  reviewed_at?: string | null;
  rejection_reason?: string | null;
  expires_at?: string | null;
  user_email?: string | null;
  user_name?: string | null;
  user_tier?: string | null;
  user_plan_expires_at?: string | null;
  reviewed_by_email?: string | null;
}

interface UserRow {
  id: number;
  email: string;
  name?: string | null;
  role: string;
  is_coach_active: boolean;
  is_suspended: boolean;
  is_admin: boolean;
  subscription_tier?: string;
  plan_expires_at?: string | null;
  coach_email?: string | null;
  created_at?: string | null;
  last_seen_at?: string | null;
}

interface InviteRow {
  id: number;
  code: string;
  status: string;
  coach_email?: string | null;
  created_at?: string | null;
  used_by_email?: string | null;
  used_at?: string | null;
}

interface LicenseCodeRow {
  id: number;
  code: string;
  status: string;
  plan_months: number;
  note?: string | null;
  created_at?: string | null;
  used_at?: string | null;
  used_by_email?: string | null;
}

interface SettingRow {
  label: string;
  value: string;
  is_number: boolean;
  source: string;
}

type Tab = 'overview' | 'requests' | 'payments' | 'users' | 'codes' | 'settings';

const TABS: { id: Tab; label: string }[] = [
  { id: 'overview', label: 'نظرة عامة' },
  { id: 'requests', label: 'طلبات الرخصة' },
  { id: 'payments', label: 'المدفوعات' },
  { id: 'users', label: 'المستخدمون' },
  { id: 'codes', label: 'الأكواد' },
  { id: 'settings', label: 'الإعدادات' },
];

const methodAr = (id: string) =>
  id === 'instapay' ? 'InstaPay' : id === 'vodafone_cash' ? 'فودافون كاش' : id;

const statusAr = (status: string) =>
  status === 'pending' ? 'مستني' : status === 'approved' ? 'اتوافق' : status === 'rejected' ? 'اترفض' : status;

const whenAr = (iso?: string | null) => {
  if (!iso) return '—';
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return '—';
  return new Intl.DateTimeFormat('ar-EG-u-nu-latn', {
    day: 'numeric',
    month: 'long',
    hour: '2-digit',
    minute: '2-digit',
  }).format(date);
};

export default function AdminPage() {
  const [tab, setTab] = useState<Tab>('overview');
  const [loading, setLoading] = useState(true);
  const [denied, setDenied] = useState(false);

  const [overview, setOverview] = useState<Overview | null>(null);
  const [requests, setRequests] = useState<ActivationRow[]>([]);
  const [payments, setPayments] = useState<PaymentRow[]>([]);
  const [payFilter, setPayFilter] = useState('pending');
  const [rejectPayId, setRejectPayId] = useState<number | null>(null);
  const [payReason, setPayReason] = useState('');
  const [users, setUsers] = useState<UserRow[]>([]);
  const [invites, setInvites] = useState<InviteRow[]>([]);
  const [licenseCodes, setLicenseCodes] = useState<LicenseCodeRow[]>([]);
  const [mintCount, setMintCount] = useState('1');
  const [mintMonths, setMintMonths] = useState('1');
  const [settings, setSettings] = useState<Record<string, SettingRow>>({});
  const [draft, setDraft] = useState<Record<string, string>>({});
  const [search, setSearch] = useState('');
  const [busy, setBusy] = useState<string | null>(null);
  const [reason, setReason] = useState('');
  const [rejectingId, setRejectingId] = useState<number | null>(null);
  const [licenseFor, setLicenseFor] = useState<number | null>(null);
  const [cancelFor, setCancelFor] = useState<UserRow | null>(null);
  const [cancelReason, setCancelReason] = useState('');
  const [licenseAction, setLicenseAction] = useState<'activate' | 'extend' | 'cancel'>('activate');
  const [licenseMonths, setLicenseMonths] = useState('1');
  const [messageFor, setMessageFor] = useState<number | null>(null);
  const [messageBody, setMessageBody] = useState('');

  const get = useCallback(async (path: string) => {
    const res = await fetch(path);
    if (res.status === 403) {
      setDenied(true);
      throw new Error('الصفحة دي للمشرفين بس.');
    }
    if (!res.ok) throw new Error('مش قادر أجيب البيانات دلوقتي.');
    return res.json();
  }, []);

  const loadTab = useCallback(
    async (which: Tab, term = '') => {
      setLoading(true);
      try {
        if (which === 'overview') setOverview(await get('/api/admin/overview'));
        if (which === 'requests') setRequests(await get('/api/admin/activations?status=all'));
        if (which === 'payments') setPayments(await get(`/api/admin/plan-payments?status=${payFilter}`));
        if (which === 'users') setUsers(await get(`/api/admin/users?search=${encodeURIComponent(term)}`));
        if (which === 'codes') {
          const [inviteRows, licenseRows] = await Promise.all([
            get('/api/admin/invites'),
            get('/api/admin/license-codes'),
          ]);
          setInvites(inviteRows);
          setLicenseCodes(licenseRows);
        }
        if (which === 'settings') {
          const sheet = await get('/api/admin/settings');
          setSettings(sheet);
          setDraft(Object.fromEntries(Object.entries(sheet).map(([key, row]) => [key, (row as SettingRow).value])));
        }
      } catch (err) {
        if (!(err instanceof Error && err.message.includes('للمشرفين'))) {
          toast.error(errorMessage(err, 'مش قادر أجيب البيانات دلوقتي.'));
        }
      } finally {
        setLoading(false);
      }
    },
    [get]
  );

  useEffect(() => {
    queueMicrotask(() => {
      loadTab('overview');
    });
  }, [loadTab]);

  const switchTab = (next: Tab) => {
    setTab(next);
    setReason('');
    setRejectingId(null);
    setLicenseFor(null);
    setMessageFor(null);
    setRejectPayId(null);
    setPayReason('');
    queueMicrotask(() => loadTab(next, search));
  };

  const approve = async (id: number) => {
    setBusy(`approve-${id}`);
    try {
      const res = await fetch(`/api/admin/activations/${id}/approve`, { method: 'POST' });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.detail || data.error || 'مش قادر أوافق.');
      toast.success('الرخصة اتفعّلت');
      await loadTab('requests');
    } catch (err) {
      toast.error(errorMessage(err, 'مش قادر أوافق.'));
    } finally {
      setBusy(null);
    }
  };

  const reject = async (id: number) => {
    if (reason.trim().length < 3) {
      toast.error('اكتب سبب الرفض، المدرب هيشوفه.');
      return;
    }
    setBusy(`reject-${id}`);
    try {
      const res = await fetch(`/api/admin/activations/${id}/reject`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ reason }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.detail || data.error || 'مش قادر أرفض.');
      toast.success('الطلب اترفض');
      setRejectingId(null);
      setReason('');
      await loadTab('requests');
    } catch (err) {
      toast.error(errorMessage(err, 'مش قادر أرفض.'));
    } finally {
      setBusy(null);
    }
  };

  const approvePayment = async (id: number) => {
    setBusy(`pay-approve-${id}`);
    try {
      const res = await fetch(`/api/admin/plan-payments/${id}/approve`, { method: 'POST' });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.detail?.message || data.detail || data.error || 'مش قادر أوافق.');
      toast.success(data?.kind === 'coach_license' ? 'الرخصة اتفعّلت' : 'الباقة اتفعّلت');
      await loadTab('payments');
    } catch (err) {
      toast.error(errorMessage(err, 'مش قادر أوافق.'));
    } finally {
      setBusy(null);
    }
  };

  const rejectPayment = async (id: number) => {
    if (payReason.trim().length < 3) {
      toast.error('اكتب سبب الرفض، المستخدم هيشوفه.');
      return;
    }
    setBusy(`pay-reject-${id}`);
    try {
      const res = await fetch(`/api/admin/plan-payments/${id}/reject`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ reason: payReason.trim() }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.detail?.message || data.detail || data.error || 'مش قادر أرفض.');
      toast.success('الطلب اترفض');
      setRejectPayId(null);
      setPayReason('');
      await loadTab('payments');
    } catch (err) {
      toast.error(errorMessage(err, 'مش قادر أرفض.'));
    } finally {
      setBusy(null);
    }
  };

  const switchPayFilter = (next: string) => {
    setPayFilter(next);
    setLoading(true);
    fetch(`/api/admin/plan-payments?status=${next}`)
      .then((res) => (res.ok ? res.json() : []))
      .then((rows) => setPayments(rows))
      .catch(() => toast.error('مش قادر أجيب طلبات الدفع.'))
      .finally(() => setLoading(false));
  };

  // The reason is asked for in the page, not in a browser prompt: a native
  // prompt cannot be styled, cannot show what the action will do, and on a
  // phone it is a foreign dialog on top of the admin screen.
  const cancelSubscription = (row: UserRow) => {
    setCancelFor(row);
    setCancelReason('إلغاء من صفحة الإدارة');
  };

  const confirmCancel = async () => {
    const row = cancelFor;
    if (!row) return;
    const reason = cancelReason.trim() || 'إلغاء من صفحة الإدارة';
    setBusy(`cancel-${row.id}`);
    try {
      const res = await fetch(`/api/admin/plan-payments/users/${row.id}/cancel`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ reason }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.detail?.message || data.detail || data.error || 'مش قادر ألغي الاشتراك.');
      toast.success('الاشتراك اتلغى والحساب رجع مجاني');
      setCancelFor(null);
      await loadTab('users', search);
    } catch (err) {
      toast.error(errorMessage(err, 'مش قادر ألغي الاشتراك.'));
    } finally {
      setBusy(null);
    }
  };

  const toggleUser = async (row: UserRow) => {
    setBusy(`user-${row.id}`);
    try {
      const res = await fetch(`/api/admin/users/${row.id}/state`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ suspended: !row.is_suspended }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.detail || data.error || 'مش قادر أغيّر حالة الحساب.');
      toast.success(row.is_suspended ? 'الحساب رجع شغال' : 'الحساب اتوقف');
      await loadTab('users', search);
    } catch (err) {
      toast.error(errorMessage(err, 'مش قادر أغيّر حالة الحساب.'));
    } finally {
      setBusy(null);
    }
  };

  // A coach account is granted here, not chosen at signup: the role carries an
  // unlimited AI quota and the coach dashboard, so an admin makes the call.
  const setCoachRole = async (userId: number, enabled: boolean) => {
    const reason = window.prompt(
      enabled ? 'سبب تحويل الحساب لكوتش؟ (هيتسجل في السجل)' : 'سبب شيل صفة الكوتش؟ (هيتسجل في السجل)',
      ''
    );
    if (!reason || reason.trim().length < 3) return;
    setBusy(`coach-role-${userId}`);
    try {
      const res = await fetch(`/api/admin/users/${userId}/coach-role`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ enabled, reason: reason.trim() }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.detail || data.error || 'مش قادر أغيّر نوع الحساب.');
      toast.success(enabled ? 'الحساب بقى كوتش — فعّل الرخصة من الزرار اللي جمبه' : 'الحساب رجع متدرب');
      await loadTab('users', search);
    } catch (err) {
      toast.error(errorMessage(err, 'مش قادر أغيّر نوع الحساب.'));
    } finally {
      setBusy(null);
    }
  };

  const changeLicense = async (coachId: number) => {
    if (reason.trim().length < 3) {
      toast.error('اكتب سبب التغيير، هيتسجل في السجل.');
      return;
    }
    setBusy(`license-${coachId}`);
    try {
      const res = await fetch(`/api/admin/coaches/${coachId}/license`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          action: licenseAction,
          months: licenseAction === 'cancel' ? null : Number(licenseMonths) || 1,
          reason,
        }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.detail || data.error || 'مش قادر أغيّر الرخصة.');
      toast.success(licenseAction === 'cancel' ? 'الرخصة اتوقفت' : 'الرخصة اتظبطت');
      setLicenseFor(null);
      setReason('');
      await loadTab('users', search);
    } catch (err) {
      toast.error(errorMessage(err, 'مش قادر أغيّر الرخصة.'));
    } finally {
      setBusy(null);
    }
  };

  const sendMessage = async (coachId: number) => {
    if (messageBody.trim().length < 2) {
      toast.error('اكتب الرسالة الأول.');
      return;
    }
    setBusy(`message-${coachId}`);
    try {
      const res = await fetch(`/api/admin/coaches/${coachId}/message`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ body: messageBody }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.detail || data.error || 'مش قادر أبعت الرسالة.');
      toast.success('الرسالة وصلت جرس المدرب');
      setMessageFor(null);
      setMessageBody('');
    } catch (err) {
      toast.error(errorMessage(err, 'مش قادر أبعت الرسالة.'));
    } finally {
      setBusy(null);
    }
  };

  const mintLicenseCodes = async () => {
    setBusy('license-codes');
    try {
      const res = await fetch('/api/admin/license-codes', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          count: Number(mintCount) || 1,
          plan_months: Number(mintMonths) || 1,
        }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.detail || data.error || 'مش قادر أصدر أكواد.');
      setLicenseCodes((prev) => [...(data.minted || []), ...prev]);
      toast.success(`اتعمل ${(data.minted || []).length} كود رخصة.`);
    } catch (err) {
      toast.error(errorMessage(err, 'مش قادر أصدر أكواد دلوقتي.'));
    } finally {
      setBusy(null);
    }
  };

  const saveSettings = async () => {
    setBusy('settings');
    try {
      const res = await fetch('/api/admin/settings', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ values: draft }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.detail || data.error || 'مش قادر أحفظ الإعدادات.');
      setSettings(data);
      toast.success('الإعدادات اتحفظت');
    } catch (err) {
      toast.error(errorMessage(err, 'مش قادر أحفظ الإعدادات.'));
    } finally {
      setBusy(null);
    }
  };

  if (denied) {
    return (
      <div className="apx" dir="rtl" lang="ar" style={{ paddingTop: 20 }}>
        <div className="max-w-xl mx-auto rounded-3xl border border-[#E9E9EB] bg-white p-8 text-center space-y-3">
          <p className="text-lg font-black text-[#131316]">الصفحة دي للمشرفين بس</p>
          <p className="text-[12px] text-[#6B6B74]">حسابك مش عليه صلاحية الإدارة.</p>
          <Link href="/dashboard" className="inline-block px-4 py-2 rounded-xl bg-[#F0531B] text-white font-bold text-[12px]">
            رجوع للوحة
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="apx" dir="rtl" lang="ar" style={{ paddingTop: 20 }}>
      <div className="max-w-5xl mx-auto space-y-6 relative z-10">
        <header className="rounded-3xl border border-[#E9E9EB] bg-white p-5 sm:p-6 flex flex-col sm:flex-row sm:items-center gap-3 sm:justify-between">
          <div>
            <h1 className="text-lg sm:text-2xl font-black text-[#131316]">إدارة أبيكس فيت</h1>
            <p className="text-[#6B6B74] text-[11.5px] sm:text-[12.5px] mt-1 leading-relaxed">
              أرقام المشروع، طلبات التفعيل، الحسابات، الأكواد، والأسعار — من مكان واحد.
            </p>
          </div>
          <div className="flex items-center gap-2">
            <Link
              href="/dashboard"
              className="px-3 py-2 rounded-xl border border-[#E9E9EB] bg-white text-[#131316] font-bold text-[11.5px]"
            >
              لوحة المتدرب
            </Link>
            <a
              href="/api/admin/users/csv"
              className="px-3 py-2 rounded-xl border border-[#E9E9EB] bg-white text-[#131316] font-bold text-[11.5px]"
            >
              تصدير CSV
            </a>
            <LogoutButton />
          </div>
        </header>

        <div className="flex gap-1.5 text-[12.5px] font-bold bg-white p-1.5 rounded-2xl border border-[#E9E9EB] overflow-x-auto whitespace-nowrap">
          {TABS.map((item) => (
            <button
              key={item.id}
              onClick={() => switchTab(item.id)}
              className={`shrink-0 py-2 px-3.5 rounded-xl transition-colors ${
                tab === item.id
                  ? 'bg-[#FFF0E9] text-[#F0531B]'
                  : 'text-[#6B6B74] hover:text-[#131316] hover:bg-[#F4F4F5]'
              }`}
            >
              {item.label}
            </button>
          ))}
        </div>

        {loading ? (
          <div className="py-16 text-center text-[#6B6B74] text-[12.5px]">بنحمّل...</div>
        ) : (
          <>
            {tab === 'overview' && overview && (
              <section className="space-y-4">
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                  {[
                    { label: 'مدربين مفعّلين', value: overview.active_coaches },
                    { label: 'مدربين لسه', value: overview.inactive_coaches },
                    { label: 'متدربين', value: overview.trainees },
                    { label: 'طلبات معلقة', value: overview.pending_requests },
                  ].map((card) => (
                    <div key={card.label} className="rounded-2xl border border-[#E9E9EB] bg-white p-4">
                      <p className="text-[11px] text-[#6B6B74]">{card.label}</p>
                      <p className="text-2xl font-black text-[#131316] mt-1">{card.value}</p>
                    </div>
                  ))}
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <div className="rounded-2xl border border-[#E9E9EB] bg-white p-4">
                    <p className="text-[11px] text-[#6B6B74]">إيراد الشهر ({overview.month})</p>
                    <p className="text-2xl font-black text-[#F0531B] mt-1">{overview.month_revenue_egp} ج.م</p>
                    <p className="text-[11px] text-[#6B6B74] mt-1">{overview.month_revenue_count} طلب اتوافق عليه</p>
                  </div>
                  <div className="rounded-2xl border border-[#E9E9EB] bg-white p-4">
                    <p className="text-[11px] text-[#6B6B74]">إجمالي الموافق عليه من الأول</p>
                    <p className="text-2xl font-black text-[#131316] mt-1">{overview.approved_total_egp} ج.م</p>
                    <p className="text-[11px] text-[#6B6B74] mt-1">حد المتدربين لكل مدرب: {overview.trainee_cap}</p>
                  </div>
                </div>

                <div className="rounded-2xl border border-[#E9E9EB] bg-white p-4 space-y-2">
                  <p className="text-[12.5px] font-black text-[#131316]">رخص هتخلص خلال أسبوع</p>
                  {overview.expiring_licenses.length === 0 ? (
                    <p className="text-[11.5px] text-[#6B6B74]">مفيش رخصة قربت تخلص.</p>
                  ) : (
                    <ul className="space-y-1.5">
                      {overview.expiring_licenses.map((row) => (
                        <li key={row.coach_id} className="flex items-center justify-between gap-2 text-[11.5px]">
                          <span className="text-[#131316] font-bold truncate">{row.coach_name || row.coach_email}</span>
                          <span className="text-[#F0531B] font-bold shrink-0">باقي {row.days_left} يوم</span>
                        </li>
                      ))}
                    </ul>
                  )}
                </div>

                <div className="rounded-2xl border border-[#E9E9EB] bg-white p-4 space-y-2">
                  <p className="text-[12.5px] font-black text-[#131316]">سعة كل مدرب</p>
                  <ul className="space-y-2">
                    {overview.coach_capacity.map((row) => (
                      <li key={row.coach_id} className="flex flex-wrap items-center justify-between gap-2 text-[11.5px]">
                        <span className="text-[#131316] font-bold truncate">{row.coach_name || row.coach_email}</span>
                        <span className={`shrink-0 font-bold ${row.over_cap ? 'text-[#F0531B]' : 'text-[#6B6B74]'}`}>
                          {row.trainees} من {row.cap}
                          {row.over_cap ? ' · عدّى الحد' : ` · فاضل ${row.left}`}
                          {row.is_coach_active ? '' : ' · رخصة مش مفعّلة'}
                        </span>
                      </li>
                    ))}
                  </ul>
                </div>
              </section>
            )}

            {tab === 'requests' && (
              <section className="space-y-3">
                {requests.length === 0 ? (
                  <p className="text-[12px] text-[#6B6B74]">مفيش طلبات.</p>
                ) : (
                  requests.map((row) => (
                    <div key={row.id} className="rounded-2xl border border-[#E9E9EB] bg-white p-4 space-y-3">
                      <div className="flex flex-wrap items-start justify-between gap-2">
                        <div className="min-w-0">
                          <p className="text-[13px] font-black text-[#131316] truncate">{row.coach_name || row.coach_email}</p>
                          <p className="text-[11px] text-[#6B6B74] truncate">{row.coach_email}</p>
                        </div>
                        <span
                          className={`text-[10.5px] font-bold px-2 py-0.5 rounded-full shrink-0 ${
                            row.status === 'pending'
                              ? 'bg-[#FFF0E9] text-[#F0531B]'
                              : row.status === 'approved'
                                ? 'bg-[#F4F4F5] text-[#131316]'
                                : 'bg-[#F4F4F5] text-[#6B6B74]'
                          }`}
                        >
                          {statusAr(row.status)}
                        </span>
                      </div>

                      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-[11px]">
                        <div>
                          <p className="text-[#6B6B74]">المبلغ</p>
                          <p className="font-bold text-[#131316]">{row.amount_egp} ج.م</p>
                        </div>
                        <div>
                          <p className="text-[#6B6B74]">الطريقة</p>
                          <p className="font-bold text-[#131316]">{methodAr(row.method)}</p>
                        </div>
                        <div>
                          <p className="text-[#6B6B74]">رقم العملية</p>
                          <p className="font-mono font-bold text-[#131316] select-all">{row.reference}</p>
                        </div>
                        <div>
                          <p className="text-[#6B6B74]">اتقدم</p>
                          <p className="font-bold text-[#131316]">{whenAr(row.created_at)}</p>
                        </div>
                      </div>

                      {row.status !== 'pending' ? (
                        <p className="text-[11px] text-[#6B6B74]">
                          {row.reviewed_by_email ? `${row.reviewed_by_email} · ${whenAr(row.reviewed_at)}` : whenAr(row.reviewed_at)}
                          {row.rejection_reason ? ` · السبب: ${row.rejection_reason}` : ''}
                        </p>
                      ) : rejectingId === row.id ? (
                        <div className="space-y-2">
                          <textarea
                            value={reason}
                            onChange={(e) => setReason(e.target.value)}
                            rows={2}
                            placeholder="سبب الرفض — المدرب هيشوفه"
                            className="w-full rounded-xl border border-[#E9E9EB] bg-[#F4F4F5] px-3 py-2 text-[12px] text-[#131316] outline-none"
                          />
                          <div className="flex gap-2">
                            <button
                              type="button"
                              onClick={() => reject(row.id)}
                              disabled={busy === `reject-${row.id}`}
                              className="px-4 py-2 rounded-xl bg-[#F0531B] text-white font-bold text-[11.5px] disabled:opacity-60"
                            >
                              {busy === `reject-${row.id}` ? '...' : 'تأكيد الرفض'}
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
                            disabled={busy === `approve-${row.id}`}
                            className="px-4 py-2 rounded-xl bg-[#F0531B] hover:bg-[#d94815] text-white font-bold text-[11.5px] disabled:opacity-60"
                          >
                            {busy === `approve-${row.id}` ? '...' : 'وافق وفعّل الرخصة'}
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
                    </div>
                  ))
                )}
              </section>
            )}

            {tab === 'payments' && (
              <section className="space-y-3">
                <div className="flex gap-1.5 text-[11.5px] font-bold">
                  {[
                    { id: 'pending', label: 'مستنية المراجعة' },
                    { id: 'all', label: 'الكل' },
                  ].map((item) => (
                    <button
                      key={item.id}
                      type="button"
                      onClick={() => switchPayFilter(item.id)}
                      className={`px-3 py-1.5 rounded-xl border ${
                        payFilter === item.id
                          ? 'bg-[#FFF0E9] text-[#F0531B] border-[#F0531B]/25'
                          : 'bg-white text-[#6B6B74] border-[#E9E9EB]'
                      }`}
                    >
                      {item.label}
                    </button>
                  ))}
                </div>

                {payments.length === 0 ? (
                  <p className="text-[12px] text-[#6B6B74]">مفيش طلبات دفع.</p>
                ) : (
                  payments.map((row) => (
                    <div key={row.id} className="rounded-2xl border border-[#E9E9EB] bg-white p-4 space-y-3">
                      <div className="flex flex-wrap items-start justify-between gap-2">
                        <div className="min-w-0">
                          <div className="flex items-center gap-1.5 flex-wrap">
                            <p className="text-[13px] font-black text-[#131316] truncate">{row.user_name || row.user_email}</p>
                            {row.kind === 'coach_license' ? (
                              <span className="text-[10px] font-black px-2 py-0.5 rounded-full bg-[#EEF2FF] text-[#3730A3] shrink-0">
                                رخصة كوتش
                              </span>
                            ) : null}
                          </div>
                          <p className="text-[11px] text-[#6B6B74] truncate">{row.user_email}</p>
                          {row.kind === 'coach_license' ? (
                            <p className="text-[10.5px] text-[#6B6B74] mt-0.5">
                              {row.coach_license_active
                                ? `الرخصة شغالة دلوقتي${row.coach_license_expires_at ? ` لحد ${row.coach_license_expires_at}` : ''}`
                                : 'الرخصة مش مفعّلة دلوقتي'}
                            </p>
                          ) : null}
                        </div>
                        <span
                          className={`text-[10.5px] font-bold px-2 py-0.5 rounded-full shrink-0 ${
                            row.status === 'pending'
                              ? 'bg-[#FFF0E9] text-[#F0531B]'
                              : row.status === 'approved'
                                ? 'bg-[#E9F7EE] text-[#1B7F45]'
                                : 'bg-[#F4F4F5] text-[#6B6B74]'
                          }`}
                        >
                          {statusAr(row.status)}
                        </span>
                      </div>

                      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-[11px]">
                        <div>
                          <p className="text-[#6B6B74]">الباقة</p>
                          <p className="font-bold text-[#131316]">{row.plan_label}</p>
                        </div>
                        <div>
                          <p className="text-[#6B6B74]">المبلغ</p>
                          <p className="font-bold text-[#131316]">{row.amount_egp} ج.م</p>
                        </div>
                        <div>
                          <p className="text-[#6B6B74]">الطريقة</p>
                          <p className="font-bold text-[#131316]">إنستاباي</p>
                        </div>
                        <div>
                          <p className="text-[#6B6B74]">اتقدم</p>
                          <p className="font-bold text-[#131316]">{whenAr(row.created_at)}</p>
                        </div>
                      </div>

                      {row.note ? <p className="text-[11px] text-[#6B6B74]">ملاحظة المستخدم: {row.note}</p> : null}

                      {row.has_proof ? (
                        <a href={`/api/payments/plan-requests/${row.id}/proof`} target="_blank" rel="noreferrer">
                          {/* eslint-disable-next-line @next/next/no-img-element */}
                          <img
                            src={`/api/payments/plan-requests/${row.id}/proof`}
                            alt="إثبات التحويل"
                            className="max-h-64 rounded-xl border border-[#E9E9EB]"
                          />
                        </a>
                      ) : (
                        <p className="text-[11px] text-[#F0531B]">مفيش صورة مع الطلب.</p>
                      )}

                      {row.status !== 'pending' ? (
                        <p className="text-[11px] text-[#6B6B74]">
                          {row.reviewed_by_email ? `${row.reviewed_by_email} · ${whenAr(row.reviewed_at)}` : whenAr(row.reviewed_at)}
                          {row.rejection_reason ? ` · السبب: ${row.rejection_reason}` : ''}
                          {row.status === 'approved' && row.expires_at
                            ? ` · ${row.kind === 'coach_license' ? 'الرخصة لحد' : 'مفعّل لحد'} ${row.expires_at}`
                            : ''}
                        </p>
                      ) : rejectPayId === row.id ? (
                        <div className="space-y-2">
                          <textarea
                            value={payReason}
                            onChange={(e) => setPayReason(e.target.value)}
                            rows={2}
                            placeholder="سبب الرفض — هيظهر لصاحب الطلب"
                            className="w-full rounded-xl border border-[#E9E9EB] bg-[#F4F4F5] px-3 py-2 text-[12px] text-[#131316] outline-none"
                          />
                          <div className="flex gap-2">
                            <button
                              type="button"
                              onClick={() => rejectPayment(row.id)}
                              disabled={busy === `pay-reject-${row.id}`}
                              className="px-4 py-2 rounded-xl bg-[#F0531B] text-white font-bold text-[11.5px] disabled:opacity-60"
                            >
                              {busy === `pay-reject-${row.id}` ? '...' : 'تأكيد الرفض'}
                            </button>
                            <button
                              type="button"
                              onClick={() => {
                                setRejectPayId(null);
                                setPayReason('');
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
                            onClick={() => approvePayment(row.id)}
                            disabled={busy === `pay-approve-${row.id}`}
                            className="px-4 py-2 rounded-xl bg-[#F0531B] hover:bg-[#d94815] text-white font-bold text-[11.5px] disabled:opacity-60"
                          >
                            {busy === `pay-approve-${row.id}`
                              ? '...'
                              : row.kind === 'coach_license'
                                ? 'وافق وفعّل الرخصة'
                                : 'وافق وفعّل الباقة'}
                          </button>
                          <button
                            type="button"
                            onClick={() => {
                              setRejectPayId(row.id);
                              setPayReason('');
                            }}
                            className="px-4 py-2 rounded-xl bg-[#F4F4F5] text-[#131316] font-bold text-[11.5px]"
                          >
                            ارفض
                          </button>
                        </div>
                      )}
                    </div>
                  ))
                )}
              </section>
            )}

            {tab === 'users' && (
              <section className="space-y-3">
                <div className="flex gap-2">
                  <input
                    value={search}
                    onChange={(e) => setSearch(e.target.value)}
                    placeholder="ابحث بالإيميل أو الاسم"
                    className="w-full h-11 bg-white border border-[#E9E9EB] text-[#131316] rounded-xl px-4 text-[12.5px] outline-none"
                  />
                  <button
                    type="button"
                    onClick={() => loadTab('users', search)}
                    className="shrink-0 h-11 px-4 rounded-xl bg-[#F0531B] text-white font-bold text-[12px]"
                  >
                    بحث
                  </button>
                </div>

                {users.map((row) => (
                  <div key={row.id} className="rounded-2xl border border-[#E9E9EB] bg-white p-4 space-y-3">
                    <div className="flex flex-wrap items-start justify-between gap-2">
                      <div className="min-w-0">
                        <p className="text-[13px] font-black text-[#131316] truncate">{row.name || row.email}</p>
                        <p className="text-[11px] text-[#6B6B74] truncate" dir="ltr">{row.email}</p>
                      </div>
                      <div className="flex flex-wrap gap-1.5 shrink-0">
                        <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-[#F4F4F5] text-[#131316]">
                          {row.role === 'coach' ? 'مدرب' : 'متدرب'}
                        </span>
                        {row.is_admin ? (
                          <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-[#FFF0E9] text-[#F0531B]">مشرف</span>
                        ) : null}
                        {row.role === 'coach' ? (
                          <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${row.is_coach_active ? 'bg-[#FFF0E9] text-[#F0531B]' : 'bg-[#F4F4F5] text-[#6B6B74]'}`}>
                            {row.is_coach_active ? 'رخصة مفعّلة' : 'رخصة مش مفعّلة'}
                          </span>
                        ) : null}
                        {row.is_suspended ? (
                          <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-[#131316] text-white">موقوف</span>
                        ) : null}
                      </div>
                    </div>

                    <div className="grid grid-cols-2 sm:grid-cols-3 gap-2 text-[11px]">
                      <div>
                        <p className="text-[#6B6B74]">متدرب مع</p>
                        <p className="font-bold text-[#131316] truncate">{row.coach_email || '—'}</p>
                      </div>
                      <div>
                        <p className="text-[#6B6B74]">آخر دخول</p>
                        <p className="font-bold text-[#131316]">{whenAr(row.last_seen_at)}</p>
                      </div>
                      <div>
                        <p className="text-[#6B6B74]">تاريخ التسجيل</p>
                        <p className="font-bold text-[#131316]">{whenAr(row.created_at)}</p>
                      </div>
                    </div>

                    {licenseFor === row.id ? (
                      <div className="space-y-2 rounded-xl border border-[#E9E9EB] p-3">
                        <div className="flex gap-2">
                          {(['activate', 'extend', 'cancel'] as const).map((action) => (
                            <button
                              key={action}
                              type="button"
                              onClick={() => setLicenseAction(action)}
                              className={`px-3 py-1.5 rounded-lg text-[11px] font-bold border ${
                                licenseAction === action
                                  ? 'bg-[#FFF0E9] border-[#F0531B]/40 text-[#F0531B]'
                                  : 'bg-white border-[#E9E9EB] text-[#6B6B74]'
                              }`}
                            >
                              {action === 'activate' ? 'تفعيل' : action === 'extend' ? 'تمديد' : 'إلغاء'}
                            </button>
                          ))}
                        </div>
                        {licenseAction !== 'cancel' ? (
                          <input
                            type="number"
                            min={1}
                            value={licenseMonths}
                            onChange={(e) => setLicenseMonths(e.target.value)}
                            placeholder="عدد الشهور"
                            className="w-full h-10 rounded-xl border border-[#E9E9EB] bg-white px-3 text-[12px] outline-none"
                          />
                        ) : null}
                        <textarea
                          value={reason}
                          onChange={(e) => setReason(e.target.value)}
                          rows={2}
                          placeholder="سبب التغيير (إلزامي، بيتسجل)"
                          className="w-full rounded-xl border border-[#E9E9EB] bg-[#F4F4F5] px-3 py-2 text-[12px] outline-none"
                        />
                        <div className="flex gap-2">
                          <button
                            type="button"
                            onClick={() => changeLicense(row.id)}
                            disabled={busy === `license-${row.id}`}
                            className="px-4 py-2 rounded-xl bg-[#F0531B] text-white font-bold text-[11.5px] disabled:opacity-60"
                          >
                            {busy === `license-${row.id}` ? '...' : 'نفّذ'}
                          </button>
                          <button
                            type="button"
                            onClick={() => {
                              setLicenseFor(null);
                              setReason('');
                            }}
                            className="px-4 py-2 rounded-xl bg-[#F4F4F5] text-[#131316] font-bold text-[11.5px]"
                          >
                            إلغاء
                          </button>
                        </div>
                      </div>
                    ) : messageFor === row.id ? (
                      <div className="space-y-2 rounded-xl border border-[#E9E9EB] p-3">
                        <textarea
                          value={messageBody}
                          onChange={(e) => setMessageBody(e.target.value)}
                          rows={2}
                          placeholder="رسالة تظهر في جرس الحساب"
                          className="w-full rounded-xl border border-[#E9E9EB] bg-[#F4F4F5] px-3 py-2 text-[12px] outline-none"
                        />
                        <div className="flex gap-2">
                          <button
                            type="button"
                            onClick={() => sendMessage(row.id)}
                            disabled={busy === `message-${row.id}`}
                            className="px-4 py-2 rounded-xl bg-[#F0531B] text-white font-bold text-[11.5px] disabled:opacity-60"
                          >
                            {busy === `message-${row.id}` ? '...' : 'ابعت'}
                          </button>
                          <button
                            type="button"
                            onClick={() => {
                              setMessageFor(null);
                              setMessageBody('');
                            }}
                            className="px-4 py-2 rounded-xl bg-[#F4F4F5] text-[#131316] font-bold text-[11.5px]"
                          >
                            إلغاء
                          </button>
                        </div>
                      </div>
                    ) : (
                      <div className="flex flex-wrap gap-2">
                        <button
                          type="button"
                          onClick={() => toggleUser(row)}
                          disabled={busy === `user-${row.id}`}
                          className="px-3 py-1.5 rounded-lg bg-[#F4F4F5] text-[#131316] font-bold text-[11px] disabled:opacity-60"
                        >
                          {row.is_suspended ? 'شغّل الحساب' : 'وقف الحساب'}
                        </button>
                        {(row.subscription_tier || 'free') !== 'free' || row.plan_expires_at ? (
                          <button
                            type="button"
                            onClick={() => cancelSubscription(row)}
                            disabled={busy === `cancel-${row.id}`}
                            className="px-3 py-1.5 rounded-lg bg-[#FFF0E9] text-[#F0531B] font-bold text-[11px] disabled:opacity-60"
                          >
                            {busy === `cancel-${row.id}` ? '...' : 'إلغاء الاشتراك'}
                          </button>
                        ) : null}
                        {row.role !== 'coach' && !row.is_admin ? (
                          <button
                            type="button"
                            onClick={() => setCoachRole(row.id, true)}
                            disabled={busy === `coach-role-${row.id}`}
                            className="px-3 py-1.5 rounded-lg bg-[#F4F4F5] text-[#131316] font-bold text-[11px] disabled:opacity-60"
                          >
                            {busy === `coach-role-${row.id}` ? '...' : 'خليه كوتش'}
                          </button>
                        ) : null}
                        {row.role === 'coach' ? (
                          <button
                            type="button"
                            onClick={() => setCoachRole(row.id, false)}
                            disabled={busy === `coach-role-${row.id}`}
                            className="px-3 py-1.5 rounded-lg bg-[#F4F4F5] text-[#6B6B74] font-bold text-[11px] disabled:opacity-60"
                          >
                            شيل صفة الكوتش
                          </button>
                        ) : null}
                        {row.role === 'coach' ? (
                          <button
                            type="button"
                            onClick={() => {
                              setLicenseFor(row.id);
                              setLicenseAction('activate');
                              setReason('');
                            }}
                            className="px-3 py-1.5 rounded-lg bg-[#FFF0E9] text-[#F0531B] font-bold text-[11px]"
                          >
                            تعديل الرخصة
                          </button>
                        ) : null}
                        <button
                          type="button"
                          onClick={() => {
                            setMessageFor(row.id);
                            setMessageBody('');
                          }}
                          className="px-3 py-1.5 rounded-lg bg-[#F4F4F5] text-[#131316] font-bold text-[11px]"
                        >
                          رسالة
                        </button>
                      </div>
                    )}
                  </div>
                ))}
              </section>
            )}

            {tab === 'codes' && (
              <section className="space-y-4">
                <div className="rounded-2xl border border-[#F0531B]/30 bg-white p-4 space-y-3">
                  <div>
                    <h2 className="text-[13px] font-black text-[#131316]">أكواد رخصة الكوتش</h2>
                    <p className="text-[10.5px] text-[#6B6B74] mt-1 leading-relaxed">
                      كل كود بيفعّل حساب كوتش واحد، مرة واحدة. ابعت الكود للكوتش وهو يكتبه في شاشة الرخصة في لوحته.
                    </p>
                  </div>
                  <div className="flex flex-wrap items-end gap-2">
                    <div className="w-20">
                      <label className="text-[10px] font-bold text-[#6B6B74]">عدد الأكواد</label>
                      <input
                        value={mintCount}
                        onChange={(e) => setMintCount(e.target.value)}
                        inputMode="numeric"
                        className="w-full h-10 rounded-xl border border-[#E9E9EB] px-2 text-[12px] font-bold text-[#131316] outline-none focus:ring-2 focus:ring-[#F0531B]/25"
                      />
                    </div>
                    <div className="w-24">
                      <label className="text-[10px] font-bold text-[#6B6B74]">مدة الرخصة (شهور)</label>
                      <input
                        value={mintMonths}
                        onChange={(e) => setMintMonths(e.target.value)}
                        inputMode="numeric"
                        className="w-full h-10 rounded-xl border border-[#E9E9EB] px-2 text-[12px] font-bold text-[#131316] outline-none focus:ring-2 focus:ring-[#F0531B]/25"
                      />
                    </div>
                    <button
                      type="button"
                      onClick={mintLicenseCodes}
                      disabled={busy === 'license-codes'}
                      className="h-10 px-4 rounded-xl bg-[#F0531B] hover:bg-[#d94815] disabled:opacity-60 text-white font-black text-[12px]"
                    >
                      {busy === 'license-codes' ? 'بنصدر...' : 'اصدر أكواد'}
                    </button>
                  </div>
                  {licenseCodes.length === 0 ? (
                    <p className="text-[11px] text-[#6B6B74]">مفيش أكواد رخصة لسه.</p>
                  ) : (
                    <div className="space-y-2">
                      {licenseCodes.map((row) => (
                        <div key={row.id} className="rounded-xl border border-[#E9E9EB] bg-[#F4F4F5] px-3 py-2 space-y-1">
                          <div className="flex items-center justify-between gap-2">
                            <span className="font-mono text-[12px] font-black text-[#131316] tracking-wider select-all">{row.code}</span>
                            <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${
                              row.status === 'used' ? 'bg-[#FFF0E9] text-[#F0531B]' : 'bg-white text-[#6B6B74]'
                            }`}>
                              {row.status === 'used' ? `اتستخدم${row.used_by_email ? ` · ${row.used_by_email}` : ''}` : 'متاح'}
                            </span>
                          </div>
                          <p className="text-[10px] text-[#6B6B74]">
                            {row.plan_months} شهر · اتعمل {whenAr(row.created_at)}
                          </p>
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                <h2 className="text-[13px] font-black text-[#131316] px-1">أكواد دعوة المتدربين</h2>
                {invites.length === 0 ? (
                  <p className="text-[12px] text-[#6B6B74]">مفيش أكواد لسه.</p>
                ) : (
                  invites.map((row) => (
                    <div key={row.id} className="rounded-xl border border-[#E9E9EB] bg-white px-3 py-2.5 space-y-1">
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-mono text-[12px] font-black text-[#131316] tracking-wider select-all">{row.code}</span>
                        <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-[#F4F4F5] text-[#6B6B74]">
                          {row.status === 'used' ? 'اتستخدم' : row.status === 'revoked' ? 'ملغي' : 'متاح'}
                        </span>
                      </div>
                      <p className="text-[10.5px] text-[#6B6B74] truncate">
                        {row.coach_email || '—'}
                        {row.used_by_email ? ` · استخدمه ${row.used_by_email} · ${whenAr(row.used_at)}` : ` · اتعمل ${whenAr(row.created_at)}`}
                      </p>
                    </div>
                  ))
                )}
              </section>
            )}

            {tab === 'settings' && (
              <section className="space-y-3">
                <div className="rounded-2xl border border-[#E9E9EB] bg-white p-4 space-y-3">
                  {Object.entries(settings).map(([key, row]) => (
                    <div key={key} className="space-y-1">
                      <div className="flex items-center justify-between gap-2">
                        <label className="text-[11.5px] font-bold text-[#131316]">{row.label}</label>
                        <span className="text-[10px] text-[#6B6B74]">
                          {row.source === 'admin' ? 'من الإعدادات' : 'من البيئة'}
                        </span>
                      </div>
                      <input
                        value={draft[key] ?? ''}
                        onChange={(e) => setDraft((prev) => ({ ...prev, [key]: e.target.value }))}
                        inputMode={row.is_number ? 'numeric' : 'text'}
                        className="w-full h-11 rounded-xl border border-[#E9E9EB] bg-white px-3 text-[12.5px] text-[#131316] outline-none focus:ring-2 focus:ring-[#F0531B]/25"
                      />
                    </div>
                  ))}
                  <button
                    type="button"
                    onClick={saveSettings}
                    disabled={busy === 'settings'}
                    className="w-full py-3 rounded-xl bg-[#F0531B] hover:bg-[#d94815] text-white font-black text-[12.5px] disabled:opacity-60"
                  >
                    {busy === 'settings' ? 'بنحفظ...' : 'حفظ الإعدادات'}
                  </button>
                  <p className="text-[10.5px] text-[#6B6B74] leading-relaxed">
                    اللي بيتحفظ هنا بياخد الأولوية على المتغيرات في البيئة. سيب رقم الدفع فاضي عشان شاشة التفعيل تقول «الدفع مش متاح دلوقتي».
                  </p>
                </div>
              </section>
            )}
          </>
        )}
      </div>

      {cancelFor && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#131316]/45 p-4" role="dialog" aria-modal="true">
          <div className="w-full max-w-md rounded-2xl bg-white p-5 space-y-4 text-right" dir="rtl">
            <div>
              <h2 className="text-[14px] font-black text-[#131316]">إلغاء اشتراك {cancelFor.name || cancelFor.email}؟</h2>
              <p className="text-[11px] text-[#6B6B74] mt-1 leading-relaxed">
                الحساب هيرجع للباقة المجانية فورًا، والاشتراك بيتقفل. الطلبات القديمة بتفضل في السجل، والعملية دي بتتسجل باسمك.
              </p>
            </div>
            <div>
              <label className="text-[10.5px] font-bold text-[#6B6B74]">سبب الإلغاء (اختياري)</label>
              <textarea
                value={cancelReason}
                onChange={(e) => setCancelReason(e.target.value)}
                rows={2}
                className="w-full mt-1 rounded-xl border border-[#E9E9EB] bg-[#F4F4F5] px-3 py-2 text-[12px] text-[#131316] outline-none"
              />
            </div>
            <div className="flex gap-2">
              <button
                type="button"
                onClick={confirmCancel}
                disabled={busy === `cancel-${cancelFor.id}`}
                className="flex-1 py-2.5 rounded-xl bg-[#F0531B] text-white font-black text-[12px] disabled:opacity-60"
              >
                {busy === `cancel-${cancelFor.id}` ? '...' : 'أيوه، الغي الاشتراك'}
              </button>
              <button
                type="button"
                onClick={() => setCancelFor(null)}
                disabled={busy === `cancel-${cancelFor.id}`}
                className="px-4 py-2.5 rounded-xl bg-[#F4F4F5] text-[#131316] font-bold text-[12px] disabled:opacity-60"
              >
                رجوع
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
