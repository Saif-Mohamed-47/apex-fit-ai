'use client';

import { useState, useEffect, useRef } from 'react';
import Link from 'next/link';
import Image from 'next/image';
import { toast } from 'react-hot-toast';
import LogoutButton from '@/components/LogoutButton';
import ApexLogo from '@/components/ApexLogo';
import '@/app/dashboard/dashboard.css';
import { errorMessage } from '@/lib/errors';
import { exerciseAr, firstName, shortDateAr } from '@/lib/ar';
import type { CheckInRecord, WorkoutLogEntry } from '@/lib/types';

interface ClientSummary {
  id: number;
  email: string;
  full_name?: string | null;
  phone_number?: string | null;
  goal: string;
  weight_kg: number;
  last_log_date: string | null;
  has_custom_macros: boolean;
  gender?: string;
  joined_date?: string;
  subscription_tier?: string;
  subscription_expires_at?: string;
  duration_days?: number;
  last_weight_kg?: number | null;
  last_weight_on?: string | null;
  last_activity_on?: string | null;
}

interface ClientDetail {
  client: {
    id: number;
    email: string;
    full_name?: string | null;
    phone_number?: string | null;
    gender?: string;
    age: number;
    weight_kg: number;
    height_cm: number;
    goal: string;
    activity_level: string;
    training_experience_months: number;
    days_per_week: number;
    injuries?: string | null;
    available_equipment?: string | null;
    preferred_days?: string | null;
    preferred_times?: string | null;
    avatar_url?: string | null;
    custom_macros: {
      calories: number;
      protein_g: number;
      carbs_g: number;
      fat_g: number;
    } | null;
  };
  recent_workouts: WorkoutLogEntry[];
  recent_checkins: CheckInRecord[];
  coach_note?: {
    plan: string | null;
    note: string | null;
    updated_at: string | null;
  } | null;
  adherence?: {
    window_days: number;
    trained_days: number;
    planned_sessions: number;
    ratio: number | null;
  };
  workouts_14d?: Array<{
    date: string;
    exercise_name: string;
    sets: number;
    best_weight_kg: number | null;
    reps: number;
  }>;
  meal_days?: Array<{
    date: string;
    meals: number;
    calories: number;
    protein_g: number;
    names: string[];
  }>;
  weight_series?: Array<{ date: string; weight_kg: number }>;
}

interface BillingMethod {
  id: string;
  label: string;
  number: string;
}

interface BillingRequest {
  id: number;
  plan_months: number;
  amount_egp: number;
  method: string;
  reference: string;
  status: string;
  created_at?: string | null;
  reviewed_at?: string | null;
  rejection_reason?: string | null;
}

interface BillingScreen {
  available: boolean;
  message: string | null;
  amount_egp: number;
  plan_months: number;
  launch: boolean;
  launch_note: string | null;
  launch_slots_left: number;
  launch_lock_months: number | null;
  regular_price_egp: number;
  annual_price_egp: number;
  methods: BillingMethod[];
  steps: string[];
  requests: BillingRequest[];
  pending: BillingRequest | null;
  is_active: boolean;
  expires_at: string | null;
}

interface InviteRow {
  id: number;
  code: string;
  status: string; // unused / used / revoked
  created_at?: string | null;
  used_at?: string | null;
  used_by_email?: string | null;
}

const shortDate = (iso: string) => {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return '';
  return new Intl.DateTimeFormat('ar-EG-u-nu-latn', { day: 'numeric', month: 'long' }).format(d);
};

const goalAr = (goal?: string) => {
  const map: Record<string, string> = {
    gain_muscle: 'تضخيم',
    lose_fat: 'تنشيف',
    maintain: 'ثبات',
    fitness: 'لياقة',
    recomp: 'إعادة تشكيل',
  };
  return map[goal || ''] || 'غير محدد';
};

const AVATAR_PRESETS = [
  { id: 'preset_1', title: 'كابتن كمال أجسام', src: '/images/landing_hero_bodybuilder.jpg', gender: 'male' },
  { id: 'preset_2', title: 'كابتن لياقة وتدريب بدني', src: '/images/coach_portrait.jpg', gender: 'male' },
  { id: 'preset_3', title: 'كابتن قوة بدنية وتمرين أثقال', src: '/images/trainee_workout.jpg', gender: 'male' },
  { id: 'preset_4', title: 'كابتن ماستر تدريب وأداء', src: '/images/coach_athlete_collaboration.jpg', gender: 'both' },
  { id: 'preset_5', title: 'كابتن مدربة لياقة ورشاقة', src: '/images/female_coach_portrait.jpg', gender: 'female' },
  { id: 'preset_6', title: 'كابتن تدريب وظيفي وتنسيق قوام', src: '/images/female_trainee_workout.jpg', gender: 'female' },
];

function clock(iso: string): string {
  if (!iso) return '';
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return '';
  return new Intl.DateTimeFormat('ar-EG-u-nu-latn', { hour: '2-digit', minute: '2-digit' }).format(date);
}

export default function CoachDashboardPage() {
  const [activeTab, setActiveTab] = useState<'clients' | 'profile' | 'license'>('clients');
  const [clients, setClients] = useState<ClientSummary[]>([]);
  // A roster that failed to load leaves the screen empty and unexplained; this
  // keeps the failure visible and puts sign-out next to it.
  const [rosterError, setRosterError] = useState(false);
  // One code per trainee: the coach's own codes, newest first.
  const [invites, setInvites] = useState<InviteRow[]>([]);
  const [invitesLoading, setInvitesLoading] = useState(false);
  const [newInvite, setNewInvite] = useState<InviteRow | null>(null);
  const [mintingInvite, setMintingInvite] = useState(false);
  const [revokingId, setRevokingId] = useState<number | null>(null);
  // What the bell counts. A trainee joining lands here as unread.
  const [unreadCount, setUnreadCount] = useState(0);
  const [isCoachActive, setIsCoachActive] = useState<boolean>(false);
  const [coachGender, setCoachGender] = useState<'male' | 'female'>('male');
  const [coachBio, setCoachBio] = useState<string>('');
  const [coachAvatarUrl, setCoachAvatarUrl] = useState<string>('');
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');

  // Avatar Selection & Upload Modal
  const [avatarModal, setAvatarModal] = useState(false);
  const [selectedAvatarPreview, setSelectedAvatarPreview] = useState<string>('');
  const [savingAvatar, setSavingAvatar] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  // Add Client Form Modal
  const [addClientModal, setAddClientModal] = useState(false);
  const [sendPlanClient, setSendPlanClient] = useState<ClientSummary | null>(null);
  const [sendPlanNote, setSendPlanNote] = useState('');
  const [sendingPlan, setSendingPlan] = useState(false);
  const [sentPlan, setSentPlan] = useState<{ message: string; sent_at: string } | null>(null);
  const [sendPlanError, setSendPlanError] = useState<string | null>(null);

  // The license screen: price, where to transfer, and the request in flight.
  const [billing, setBilling] = useState<BillingScreen | null>(null);
  // Whether the license screen has answered. Until it has, "not active" is an
  // assumption, not a fact, and showing it made an active coach read a locked
  // license for the first second of every visit.
  const [licenseLoaded, setLicenseLoaded] = useState(false);
  const [payMethod, setPayMethod] = useState<string>('');
  const [payReference, setPayReference] = useState('');
  const [payProof, setPayProof] = useState('');
  const [submittingPayment, setSubmittingPayment] = useState(false);
  // The license code the owner hands the coach: one code, spent once.
  const [licenseCode, setLicenseCode] = useState('');
  const [redeemingLicense, setRedeemingLicense] = useState(false);

  // Saving Bio State
  const [savingBio, setSavingBio] = useState(false);

  // Client Details Modal
  const [selectedClient, setSelectedClient] = useState<ClientDetail | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);
  // The coach's own plan and notes for the open trainee, kept out of check-ins.
  const [coachPlan, setCoachPlan] = useState('');
  const [coachNoteText, setCoachNoteText] = useState('');
  const [savingCoachNote, setSavingCoachNote] = useState(false);

  // Custom Macro Form Modal
  const [editMacroModal, setEditMacroModal] = useState<ClientSummary | null>(null);
  const [customCalories, setCustomCalories] = useState<number>(2200);
  const [customProtein, setCustomProtein] = useState<number>(180);
  const [customCarbs, setCustomCarbs] = useState<number>(220);
  const [customFat, setCustomFat] = useState<number>(60);
  const [submittingMacros, setSubmittingMacros] = useState(false);

  const handleImageFileUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    if (!file.type.startsWith('image/')) {
      toast.error('يرجى اختيار ملف صورة صالح (JPG, PNG, WebP).');
      return;
    }

    if (file.size > 15 * 1024 * 1024) {
      toast.error('حجم الصورة كبير جداً، يرجى اختيار صورة أصغر من 15 ميجابايت.');
      return;
    }

    const reader = new FileReader();
    reader.onload = (event) => {
      const result = event.target?.result as string;
      const img = new window.Image();
      img.onload = () => {
        const canvas = document.createElement('canvas');
        const MAX_SIZE = 800;
        let width = img.width;
        let height = img.height;
        if (width > height) {
          if (width > MAX_SIZE) {
            height = Math.round((height * MAX_SIZE) / width);
            width = MAX_SIZE;
          }
        } else {
          if (height > MAX_SIZE) {
            width = Math.round((width * MAX_SIZE) / height);
            height = MAX_SIZE;
          }
        }
        canvas.width = width;
        canvas.height = height;
        const ctx = canvas.getContext('2d');
        ctx?.drawImage(img, 0, 0, width, height);
        const compressedDataUrl = canvas.toDataURL('image/jpeg', 0.88);
        setSelectedAvatarPreview(compressedDataUrl);
        toast.success('تم تحميل الصورة، اضغط حفظ لتطبيقها');
      };
      img.src = result;
    };
    reader.readAsDataURL(file);
  };

  const handleSaveAvatar = async (urlToSave: string) => {
    if (!urlToSave) return;
    setSavingAvatar(true);
    try {
      const res = await fetch('/api/coach/profile', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ avatar_url: urlToSave }),
      });
      if (res.ok) {
        setCoachAvatarUrl(urlToSave);
        toast.success('تم حفظ صورتك الشخصية');
        setAvatarModal(false);
      } else {
        toast.error('فشل حفظ الصورة الشخصية');
      }
    } catch {
      toast.error('خطأ في الاتصال بالسيرفر');
    } finally {
      setSavingAvatar(false);
    }
  };

  const fetchCoachData = async () => {
    setLoading(true);
    setRosterError(false);
    try {
      // The four reads are independent, so they go together. Run one after the
      // other, a slow endpoint held up the whole screen and the coach read that
      // as "stuck".
      const [meRes, bellRes, licenseRes, clientsRes] = await Promise.all([
        fetch('/api/me').catch(() => null),
        fetch('/api/notifications').catch(() => null),
        fetch('/api/coach/activate', { method: 'POST' }).catch(() => null),
        fetch('/api/coach/clients').catch(() => null),
      ]);

      if (meRes && (meRes.status === 401 || meRes.status === 403)) {
        // The session is gone. Sign-in is the only useful screen, and it
        // carries its own way back in.
        window.location.assign('/api/auth/expired');
        return;
      }
      if (meRes && meRes.ok) {
        const meData = await meRes.json().catch(() => ({}));
        setCoachGender(meData.gender === 'female' ? 'female' : 'male');
        setIsCoachActive(!!meData.is_coach_active);
        setCoachBio(meData.coach_bio || '');
        setCoachAvatarUrl(meData.coach_avatar_url || '');
      }

      if (bellRes && bellRes.ok) {
        const data = await bellRes.json().catch(() => ({}));
        setUnreadCount(Number(data.unread_count) || 0);
      }

      if (licenseRes && licenseRes.ok) {
        const screen: BillingScreen = await licenseRes.json();
        setBilling(screen);
        setIsCoachActive(!!screen.is_active);
        if (screen.methods.length > 0) {
          setPayMethod((current) => current || screen.methods[0].id);
        }
      }
      // Either way the answer is in: a failed read must not leave the header
      // stuck on a spinner, and must not claim the license is off.
      setLicenseLoaded(true);

      if (!clientsRes) {
        setRosterError(true);
      } else if (clientsRes.status === 403) {
        // Signed in, but not a coach: send them to their own dashboard instead
        // of clearing a session that is perfectly valid.
        window.location.assign('/dashboard');
        return;
      } else if (clientsRes.status === 401) {
        window.location.assign('/api/auth/expired');
        return;
      } else if (clientsRes.ok) {
        setClients(await clientsRes.json());
      } else {
        setRosterError(true);
        toast.error('فشل تحميل قائمة المتدربين');
      }
    } catch (err) {
      toast.error('خطأ في الاتصال بسيرفر الكوتش');
    } finally {
      setLoading(false);
    }
  };

  const redeemLicense = async () => {
    const code = licenseCode.trim().toUpperCase();
    if (!code) return;
    setRedeemingLicense(true);
    try {
      const res = await fetch('/api/coach/license', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ code }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        throw new Error(data.detail || data.error || 'الكود مش مقبول.');
      }
      setIsCoachActive(true);
      setLicenseCode('');
      toast.success(data.message || 'رخصتك اتفعّلت.');
      // The license unlocks the invite codes, so the screen re-reads both.
      queueMicrotask(() => {
        fetchCoachData();
        loadInvites();
      });
    } catch (err) {
      toast.error(errorMessage(err, 'مش قادر أفعّل الرخصة دلوقتي. جرّب تاني.'));
    } finally {
      setRedeemingLicense(false);
    }
  };

  useEffect(() => {
    // Deferred: the fetch flips a loading flag straight away, and doing that
    // inside the effect body renders the screen twice on mount.
    queueMicrotask(() => {
      fetchCoachData();
    });
  }, []);

  // Deep link into a tab (?tab=profile|license) so a coach can be sent straight there.
  useEffect(() => {
    const tab = new URLSearchParams(window.location.search).get('tab');
    if (tab === 'profile' || tab === 'license' || tab === 'clients') {
      // Deferred like the fetch above: setting state inside the effect body
      // renders the screen twice on mount.
      queueMicrotask(() => setActiveTab(tab));
    }
  }, []);

  const copyText = async (text: string, done: string) => {
    try {
      await navigator.clipboard.writeText(text);
      toast.success(done);
    } catch {
      toast.error('مش قادر أنسخ، اكتبه بإيدك.');
    }
  };

  const loadInvites = async () => {
    setInvitesLoading(true);
    try {
      const res = await fetch('/api/coach/invites');
      if (res.ok) {
        setInvites(await res.json());
      }
    } catch {
      toast.error('مش قادر أجيب أكواد الدعوة دلوقتي.');
    } finally {
      setInvitesLoading(false);
    }
  };

  const openInviteModal = () => {
    setAddClientModal(true);
    queueMicrotask(() => loadInvites());
  };

  const mintInvite = async () => {
    setMintingInvite(true);
    try {
      const res = await fetch('/api/coach/invites', { method: 'POST' });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        throw new Error(data.detail || data.error || 'مش قادر أصدر كود دلوقتي.');
      }
      setNewInvite(data);
      setInvites((prev) => [data, ...prev]);
    } catch (err) {
      toast.error(errorMessage(err, 'مش قادر أصدر كود دلوقتي.'));
    } finally {
      setMintingInvite(false);
    }
  };

  const revokeInvite = async (id: number) => {
    setRevokingId(id);
    try {
      const res = await fetch(`/api/coach/invites/${id}/revoke`, { method: 'POST' });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        throw new Error(data.detail || data.error || 'مش قادر ألغي الكود.');
      }
      setInvites((prev) =>
        prev.map((row) => (row.id === id ? { ...row, status: data.status || 'revoked' } : row))
      );
      setNewInvite((prev) => (prev && prev.id === id ? null : prev));
      toast.success('الكود اتلغى ومش هيربط حد.');
    } catch (err) {
      toast.error(errorMessage(err, 'مش قادر ألغي الكود.'));
    } finally {
      setRevokingId(null);
    }
  };

  const inviteMessage = (code: string) =>
    `أهلاً! كود الدعوة بتاعك في أبيكس فيت: ${code}. اكتبه في خانة «كود دعوة الكابتن» وأنت بتعمل الحساب، وهتلاقيني مدربك على طول.`;

  const methodLabel = (id: string) =>
    id === 'instapay' ? 'InstaPay' : id === 'vodafone_cash' ? 'فودافون كاش' : id;

  const inviteStatusAr = (status: string) =>
    status === 'used' ? 'اتستخدم' : status === 'revoked' ? 'ملغي' : 'متاح';

  const submitPayment = async () => {
    setSubmittingPayment(true);
    try {
      const res = await fetch('/api/coach/payment-requests', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          method: payMethod,
          reference: payReference,
          proof_url: payProof.trim() || null,
        }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        throw new Error(data.detail || data.error || 'مش قادر أبعت الطلب دلوقتي.');
      }
      setPayReference('');
      setPayProof('');
      toast.success('وصلنا طلبك، هنراجعه ونفعّل الرخصة.');
      const licenseRes = await fetch('/api/coach/activate', { method: 'POST' });
      if (licenseRes.ok) setBilling(await licenseRes.json());
    } catch (err) {
      toast.error(errorMessage(err, 'مش قادر أبعت الطلب دلوقتي.'));
    } finally {
      setSubmittingPayment(false);
    }
  };

  const handleSaveBio = async () => {
    setSavingBio(true);
    try {
      const res = await fetch('/api/coach/profile', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          bio: coachBio,
          avatar_url: coachAvatarUrl,
        }),
      });

      if (res.ok) {
        toast.success('تم حفظ النبذة والملف الشخصي');
      } else {
        toast.error('فشل حفظ التعديلات');
      }
    } catch {
      toast.error('خطأ في الاتصال بالسيرفر');
    } finally {
      setSavingBio(false);
    }
  };

  const handleRemoveClient = async (client: ClientSummary) => {
    const confirmRemove = window.confirm(`هل أنت متأكد من إلغاء اشتراك وطرد المتدرب ${client.email} من قائمتك؟`);
    if (!confirmRemove) return;

    try {
      const res = await fetch(`/api/coach/clients/${client.id}`, {
        method: 'DELETE',
      });

      if (res.ok) {
        toast.success(`تم إزالة المتدرب ${client.email} من قائمتك.`);
        setClients(prev => prev.filter(c => c.id !== client.id));
      } else {
        toast.error('فشل إزالة المتدرب');
      }
    } catch {
      toast.error('خطأ في الاتصال بالسيرفر');
    }
  };

  const openSendPlan = (clientSummary: ClientSummary) => {
    setSendPlanClient(clientSummary);
    setSendPlanNote('');
    setSentPlan(null);
    setSendPlanError(null);
  };

  const sendPlan = async () => {
    if (!sendPlanClient) return;
    setSendingPlan(true);
    setSendPlanError(null);
    try {
      const res = await fetch('/api/coach/send-plan', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ client_id: sendPlanClient.id, note: sendPlanNote }),
      });
      const body = await res.json().catch(() => ({}));
      if (!res.ok) {
        setSendPlanError(body?.detail || 'مش قادرين نبعت الخطة. جرّب تاني.');
        return;
      }
      setSentPlan({ message: body?.message || '', sent_at: body?.sent_at || '' });
    } catch {
      setSendPlanError('مش قادرين نبعت الخطة. جرّب تاني.');
    } finally {
      setSendingPlan(false);
    }
  };

  const handleOpenClientDetails = async (clientSummary: ClientSummary) => {
    setDetailLoading(true);
    try {
      const res = await fetch(`/api/coach/clients/${clientSummary.id}`);
      if (res.ok) {
        const data = await res.json();
        setSelectedClient(data);
        setCoachPlan(data.coach_note?.plan || '');
        setCoachNoteText(data.coach_note?.note || '');
      } else {
        toast.error('فشل تحميل تفاصيل المتدرب');
      }
    } catch {
      toast.error('خطأ في الاتصال بالسيرفر');
    } finally {
      setDetailLoading(false);
    }
  };

  const handleSaveCoachNote = async () => {
    if (!selectedClient) return;
    setSavingCoachNote(true);
    try {
      const res = await fetch(`/api/coach/clients/${selectedClient.client.id}/note`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ plan: coachPlan, note: coachNoteText }),
      });
      if (!res.ok) {
        const body = await res.json().catch(() => ({}));
        toast.error(body?.detail || 'مش قادرين نحفظ الملاحظات. جرّب تاني.');
        return;
      }
      toast.success('تم حفظ ملاحظات المتدرب.');
    } catch {
      toast.error('خطأ في الاتصال بالسيرفر');
    } finally {
      setSavingCoachNote(false);
    }
  };

  const handleOpenMacroEditor = (clientSummary: ClientSummary) => {
    setEditMacroModal(clientSummary);
    setCustomCalories(2200);
    setCustomProtein(180);
    setCustomCarbs(220);
    setCustomFat(60);
  };

  const handleSaveMacroOverride = async () => {
    if (!editMacroModal) return;
    setSubmittingMacros(true);
    try {
      const res = await fetch(`/api/coach/clients/${editMacroModal.id}/override-macros`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          custom_calories: customCalories,
          custom_protein_g: customProtein,
          custom_carbs_g: customCarbs,
          custom_fat_g: customFat,
        }),
      });

      if (res.ok) {
        toast.success(`تم تعيين خطة الماكروز المخصصة للمتدرب ${editMacroModal.email}`);
        setEditMacroModal(null);
        fetchCoachData();
      } else {
        toast.error('فشل حفظ الماكروز');
      }
    } catch {
      toast.error('خطأ في حفظ الماكروز');
    } finally {
      setSubmittingMacros(false);
    }
  };

  const handleResetMacroOverride = async (clientId: number) => {
    try {
      const res = await fetch(`/api/coach/clients/${clientId}/override-macros`, {
        method: 'DELETE',
      });
      if (res.ok) {
        toast.success('تمت استعادة حسابات الذكاء الاصطناعي التلقائية');
        setEditMacroModal(null);
        fetchCoachData();
      } else {
        toast.error('فشل إعادة ضبط الماكروز');
      }
    } catch {
      toast.error('خطأ في إعادة الضبط');
    }
  };

  // Remaining days calculator helper
  const getRemainingDays = (expiryStr?: string) => {
    if (!expiryStr) return 30;
    const expiry = new Date(expiryStr);
    const now = new Date();
    const diffTime = expiry.getTime() - now.getTime();
    return Math.ceil(diffTime / (1000 * 60 * 60 * 24));
  };

  const filteredClients = clients.filter(c => 
    c.email.toLowerCase().includes(search.toLowerCase()) || 
    c.goal.toLowerCase().includes(search.toLowerCase())
  );

  const isFemaleCoach = coachGender === 'female';
  const defaultAvatar = isFemaleCoach ? '/images/female_coach_portrait.jpg' : '/images/coach_portrait.jpg';
  const currentAvatar = coachAvatarUrl || defaultAvatar;

  return (
    <div className="apx" dir="rtl" lang="ar" style={{ paddingTop: 20 }}>
      <div className="max-w-7xl mx-auto space-y-8 relative z-10">
        
        {/* Coach header: identity, invite code, sign out */}
        <header className="rounded-3xl border border-[#E9E9EB] bg-white p-5 sm:p-6 flex flex-col sm:flex-row sm:items-center gap-4 sm:gap-6">
          <div className="flex items-start gap-4 min-w-0 flex-1">
            <button
              type="button"
              onClick={() => {
                setSelectedAvatarPreview(currentAvatar);
                setAvatarModal(true);
              }}
              title="تغيير الصورة الشخصية"
              className="relative w-14 h-14 sm:w-16 sm:h-16 rounded-2xl overflow-hidden border border-[#E9E9EB] shrink-0 group"
            >
              <Image src={currentAvatar} alt="صورة المدرب" fill priority className="object-cover" />
              <span className="absolute inset-0 bg-[#131316]/55 opacity-0 group-hover:opacity-100 transition-opacity flex items-center justify-center text-white">
                <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><path d="M4 8.5A2.5 2.5 0 0 1 6.5 6h1L9 4h6l1.5 2h1A2.5 2.5 0 0 1 20 8.5v8A2.5 2.5 0 0 1 17.5 19h-11A2.5 2.5 0 0 1 4 16.5z"/><circle cx="12" cy="12.5" r="3.2"/></svg>
              </span>
            </button>

            <div className="min-w-0 flex-1">
              <div className="flex items-center gap-1.5">
                <ApexLogo size="sm" showText={false} />
                <span className="text-[#6B6B74] font-bold text-[11px]">أبيكس فيت برو</span>
              </div>
              <h1 className="text-lg sm:text-2xl font-black text-[#131316] mt-1 leading-snug">
                {isFemaleCoach ? 'لوحة تحكم الكابتن المدربة والبطلات' : 'لوحة تحكم الكابتن المدرب والأبطال'}
              </h1>
              <p className="text-[#6B6B74] text-[11.5px] sm:text-[12.5px] mt-1 leading-relaxed">
                {isFemaleCoach
                  ? 'متابعة متدرباتك، أوزانهن وتمارينهن، وتعيين الماكروز.'
                  : 'متابعة متدربينك، أوزانهم وتمارينهم، وتعيين الماكروز.'}
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2 sm:shrink-0">
            {!licenseLoaded ? null : isCoachActive ? (
              <Link
                href="/dashboard/notifications"
                className="dash-bell"
                aria-label="الإشعارات"
                title="الإشعارات"
              >
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                  <path d="M18 8a6 6 0 1 0-12 0c0 6-2 7-2 7h16s-2-1-2-7" />
                  <path d="M13.7 20a2 2 0 0 1-3.4 0" />
                </svg>
                {unreadCount > 0 && <b>{unreadCount}</b>}
              </Link>
            ) : (
              <div className="flex flex-wrap items-center gap-3 rounded-xl bg-[#FFF0E9] border border-[#F0531B]/20 px-3 py-2">
                <div>
                  <p className="text-[11.5px] font-bold text-[#131316]">رخصة الكود مش مفعّلة</p>
                  <p className="text-[10px] text-[#6B6B74] mt-0.5">فعّل الرخصة عشان يبقى عندك كود تدعو بيه المتدربين</p>
                </div>
                <button
                  onClick={() => setActiveTab('license')}
                  className="px-3 py-1.5 bg-[#F0531B] hover:bg-[#d94815] text-white font-bold rounded-lg text-[11px] transition-colors"
                >
                  تفعيل الرخصة
                </button>
              </div>
            )}
            <LogoutButton />
          </div>
        </header>

        {rosterError && (
          <div className="rounded-2xl border border-[#F0531B]/20 bg-[#FFF0E9] px-4 py-3 flex flex-wrap items-center gap-3">
            <p className="text-[12px] font-bold text-[#131316] flex-1 min-w-0">
              مش قادرين نحمّل قائمة المتدربين دلوقتي. بياناتك زي ما هي.
            </p>
            <button
              onClick={fetchCoachData}
              className="px-3 py-1.5 bg-white border border-[#E9E9EB] text-[#131316] font-bold rounded-lg text-[11px]"
            >
              جرّب تاني
            </button>
            <LogoutButton />
          </div>
        )}

        {/* Tabs */}
        <div className="flex gap-1.5 text-[12.5px] font-bold bg-white p-1.5 rounded-2xl border border-[#E9E9EB] overflow-x-auto whitespace-nowrap">
          {([
            { id: 'clients', label: `المتدربون (${clients.length})` },
            { id: 'profile', label: 'ملفي الشخصي' },
            { id: 'license', label: 'الرخصة والاشتراك' },
          ] as const).map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`shrink-0 py-2 px-3.5 rounded-xl transition-colors ${
                activeTab === tab.id
                  ? 'bg-[#FFF0E9] text-[#F0531B]'
                  : 'text-[#6B6B74] hover:text-[#131316] hover:bg-[#F4F4F5]'
              }`}
            >
              {tab.label}
              {tab.id === 'clients' && unreadCount > 0 && (
                <span className="ms-1.5 inline-flex items-center justify-center min-w-[17px] h-[17px] px-1 rounded-full bg-[#F0531B] text-white text-[10px] font-black align-middle">
                  {unreadCount}
                </span>
              )}
            </button>
          ))}
        </div>

        {/* TAB 1: CLIENTS ROSTER & SUBSCRIPTIONS */}
        {activeTab === 'clients' && (
          <section className="space-y-6">
            {/* Search + add */}
            <div className="flex items-center gap-2 mx-2.5 sm:mx-0">
              <input
                type="text"
                placeholder="ابحث بالإيميل أو الهدف"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="w-full max-w-[380px] h-11 bg-white border border-[#E9E9EB] text-[#131316] rounded-xl px-4 text-[12.5px] placeholder:text-[#6B6B74] focus:ring-2 focus:ring-[#F0531B]/25 outline-none transition-all"
              />
              <button
                type="button"
                onClick={openInviteModal}
                className="shrink-0 h-11 px-4 rounded-xl font-bold text-[12px] text-white bg-[#F0531B] hover:bg-[#d94815] transition-colors whitespace-nowrap"
              >
                <span className="hidden sm:inline">إضافة متدرب</span>
                <span className="sm:hidden">إضافة</span>
              </button>
              <Link
                href="/coach/analytics"
                className="shrink-0 h-11 px-4 inline-flex items-center rounded-xl bg-[#F4F4F5] text-[#131316] text-[12px] font-bold hover:bg-[#E9E9EB] transition-colors whitespace-nowrap"
              >
                التحليلات
              </Link>
            </div>

            {loading ? (
              <div className="py-20 text-center text-[#6B6B74]">
                <div className="w-10 h-10 border-4 border-[#F0531B]/30 border-t-transparent rounded-full animate-spin mx-auto mb-4"></div>
                بنحمّل قايمة المتدربين...
              </div>
            ) : filteredClients.length === 0 ? (
              <div className="bg-[#F4F4F5] backdrop-blur-2xl border border-[#E9E9EB] rounded-3xl p-12 text-center text-[#6B6B74] space-y-4 shadow-2xl">
                <p className="text-2xl font-black text-[#131316]">مفيش متدربين مرتبطين بيك لسه</p>
                <p className="text-xs sm:text-sm max-w-md mx-auto text-[#6B6B74] leading-relaxed">
                  اصدر كود لمتدرب واحد من زر <strong className="text-[#131316]">إضافة متدرب</strong>: هتلاقي كود ورسالة جاهزة تبعتها له. المتدرب يكتبه وقت إنشاء الحساب أو من صفحته بعد كده، وأول ما يكتبه هيتضاف هنا على طول.
                </p>
                <button
                  onClick={openInviteModal}
                  className="px-5 py-2.5 bg-[#FFF0E9] hover:bg-[#FFF0E9] text-[#131316] font-bold text-xs rounded-xl  mt-2 inline-flex items-center gap-1.5"
                >
                  <span>إضافة أول متدرب</span>
                </button>
              </div>
            ) : (
              <div className={`grid grid-cols-1 gap-6 ${filteredClients.length > 1 ? 'md:grid-cols-2' : 'mx-auto w-full max-w-2xl'}`}>
                {filteredClients.map((client) => {
                  const remainingDays = getRemainingDays(client.subscription_expires_at);
                  const isExpired = remainingDays <= 0;

                  return (
                    <div 
                      key={client.id}
                      className={`backdrop-blur-2xl border rounded-3xl p-6 space-y-4 transition-all duration-300 hover:-translate-y-1.5  relative overflow-hidden group ${
                        client.gender === 'female' 
                          ? 'bg-white hover:border-[#F0531B]/30 hover:' 
                          : 'bg-white hover:border-[#F0531B]/30 hover:'
                      } ${isExpired ? 'border-[#F0531B]/30' : 'border-[#E9E9EB]'}`}
                    >
                      {/* Trainee Card Header: Top Bar with Avatar, Name, Badges & Expel Button */}
                      <div className="flex items-start justify-between gap-3 pb-3 border-b border-[#E9E9EB]">
                        <div className="flex items-center gap-3 min-w-0 flex-1">
                          <div className={`w-14 h-14 rounded-2xl overflow-hidden relative border-2 shrink-0 ${
                            client.gender === 'female' 
                              ? 'border-[#F0531B]/30' 
                              : 'border-[#F0531B]/30'
                          }`}>
                            <Image 
                              src={client.gender === 'female' ? '/images/female_trainee_workout.jpg' : '/images/trainee_workout.jpg'} 
                              alt="Trainee Avatar" 
                              fill 
                              className="object-cover"
                            />
                          </div>

                          <div className="min-w-0 flex-1">
                            <p className="font-black text-[#131316] text-base sm:text-lg truncate">
                              {client.full_name && client.full_name.trim() !== '' ? client.full_name : client.email.split('@')[0]}
                            </p>
                            <div className="flex items-center gap-1.5 mt-1">
                              <span className={`px-2 py-0.5 rounded-md text-[10px] font-black ${
                                client.gender === 'female'
                                  ? 'bg-[#FFF0E9] text-[#F0531B] border border-[#F0531B]/30'
                                  : 'bg-[#FFF0E9] text-[#F0531B] border border-[#F0531B]/30'
                              }`}>
                                {client.gender === 'female' ? 'بطلة' : 'بطل'}
                              </span>
                              <span className="text-[10px] text-[#6B6B74] bg-[#F4F4F5] px-2 py-0.5 rounded border border-[#E9E9EB] font-semibold">
                                {client.goal === 'lose_fat' ? 'تنشيف' : client.goal === 'gain_muscle' ? 'تضخيم' : 'لياقة وثبات'}
                              </span>
                            </div>
                          </div>
                        </div>
                      </div>

import { useState, useEffect, useRef } from 'react';
import Link from 'next/link';
import Image from 'next/image';
import { toast } from 'react-hot-toast';
import LogoutButton from '@/components/LogoutButton';
import ApexLogo from '@/components/ApexLogo';
import '@/app/dashboard/dashboard.css';
import { errorMessage } from '@/lib/errors';
import { exerciseAr, firstName, shortDateAr } from '@/lib/ar';
import type { CheckInRecord, WorkoutLogEntry } from '@/lib/types';

interface ClientSummary {
  id: number;
  email: string;
  full_name?: string | null;
  phone_number?: string | null;
  goal: string;
  weight_kg: number;
  last_log_date: string | null;
  has_custom_macros: boolean;
  gender?: string;
  joined_date?: string;
  subscription_tier?: string;
  subscription_expires_at?: string;
  duration_days?: number;
  last_weight_kg?: number | null;
  last_weight_on?: string | null;
  last_activity_on?: string | null;
}

interface ClientDetail {
  client: {
    id: number;
    email: string;
    full_name?: string | null;
    phone_number?: string | null;
    gender?: string;
    age: number;
    weight_kg: number;
    height_cm: number;
    goal: string;
    activity_level: string;
    training_experience_months: number;
    days_per_week: number;
    injuries?: string | null;
    available_equipment?: string | null;
    preferred_days?: string | null;
    preferred_times?: string | null;
    avatar_url?: string | null;
    custom_macros: {
      calories: number;
      protein_g: number;
      carbs_g: number;
      fat_g: number;
    } | null;
  };
  recent_workouts: WorkoutLogEntry[];
  recent_checkins: CheckInRecord[];
  coach_note?: {
    plan: string | null;
    note: string | null;
    updated_at: string | null;
  } | null;
  adherence?: {
    window_days: number;
    trained_days: number;
    planned_sessions: number;
    ratio: number | null;
  };
  workouts_14d?: Array<{
    date: string;
    exercise_name: string;
    sets: number;
    best_weight_kg: number | null;
    reps: number;
  }>;
  meal_days?: Array<{
    date: string;
    meals: number;
    calories: number;
    protein_g: number;
    names: string[];
  }>;
  weight_series?: Array<{ date: string; weight_kg: number }>;
}

interface BillingMethod {
  id: string;
  label: string;
  number: string;
}

interface BillingRequest {
  id: number;
  plan_months: number;
  amount_egp: number;
  method: string;
  reference: string;
  status: string;
  created_at?: string | null;
  reviewed_at?: string | null;
  rejection_reason?: string | null;
}

interface BillingScreen {
  available: boolean;
  message: string | null;
  amount_egp: number;
  plan_months: number;
  launch: boolean;
  launch_note: string | null;
  launch_slots_left: number;
  launch_lock_months: number | null;
  regular_price_egp: number;
  annual_price_egp: number;
  methods: BillingMethod[];
  steps: string[];
  requests: BillingRequest[];
  pending: BillingRequest | null;
  is_active: boolean;
  expires_at: string | null;
}

interface InviteRow {
  id: number;
  code: string;
  status: string; // unused / used / revoked
  created_at?: string | null;
  used_at?: string | null;
  used_by_email?: string | null;
}

const shortDate = (iso: string) => {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return '';
  return new Intl.DateTimeFormat('ar-EG-u-nu-latn', { day: 'numeric', month: 'long' }).format(d);
};

const goalAr = (goal?: string) => {
  const map: Record<string, string> = {
    gain_muscle: 'تضخيم',
    lose_fat: 'تنشيف',
    maintain: 'ثبات',
    fitness: 'لياقة',
    recomp: 'إعادة تشكيل',
  };
  return map[goal || ''] || 'غير محدد';
};

const AVATAR_PRESETS = [
  { id: 'preset_1', title: 'كابتن كمال أجسام', src: '/images/landing_hero_bodybuilder.jpg', gender: 'male' },
  { id: 'preset_2', title: 'كابتن لياقة وتدريب بدني', src: '/images/coach_portrait.jpg', gender: 'male' },
  { id: 'preset_3', title: 'كابتن قوة بدنية وتمرين أثقال', src: '/images/trainee_workout.jpg', gender: 'male' },
  { id: 'preset_4', title: 'كابتن ماستر تدريب وأداء', src: '/images/coach_athlete_collaboration.jpg', gender: 'both' },
  { id: 'preset_5', title: 'كابتن مدربة لياقة ورشاقة', src: '/images/female_coach_portrait.jpg', gender: 'female' },
  { id: 'preset_6', title: 'كابتن تدريب وظيفي وتنسيق قوام', src: '/images/female_trainee_workout.jpg', gender: 'female' },
];

function clock(iso: string): string {
  if (!iso) return '';
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return '';
  return new Intl.DateTimeFormat('ar-EG-u-nu-latn', { hour: '2-digit', minute: '2-digit' }).format(date);
}

export default function CoachDashboardPage() {
  const [activeTab, setActiveTab] = useState<'clients' | 'profile' | 'license'>('clients');
  const [clients, setClients] = useState<ClientSummary[]>([]);
  // A roster that failed to load leaves the screen empty and unexplained; this
  // keeps the failure visible and puts sign-out next to it.
  const [rosterError, setRosterError] = useState(false);
  // One code per trainee: the coach's own codes, newest first.
  const [invites, setInvites] = useState<InviteRow[]>([]);
  const [invitesLoading, setInvitesLoading] = useState(false);
  const [newInvite, setNewInvite] = useState<InviteRow | null>(null);
  const [mintingInvite, setMintingInvite] = useState(false);
  const [revokingId, setRevokingId] = useState<number | null>(null);
  // What the bell counts. A trainee joining lands here as unread.
  const [unreadCount, setUnreadCount] = useState(0);
  const [isCoachActive, setIsCoachActive] = useState<boolean>(false);
  const [coachGender, setCoachGender] = useState<'male' | 'female'>('male');
  const [coachBio, setCoachBio] = useState<string>('');
  const [coachAvatarUrl, setCoachAvatarUrl] = useState<string>('');
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');

  // Avatar Selection & Upload Modal
  const [avatarModal, setAvatarModal] = useState(false);
  const [selectedAvatarPreview, setSelectedAvatarPreview] = useState<string>('');
  const [savingAvatar, setSavingAvatar] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  // Add Client Form Modal
  const [addClientModal, setAddClientModal] = useState(false);
  const [sendPlanClient, setSendPlanClient] = useState<ClientSummary | null>(null);
  const [sendPlanNote, setSendPlanNote] = useState('');
  const [sendingPlan, setSendingPlan] = useState(false);
  const [sentPlan, setSentPlan] = useState<{ message: string; sent_at: string } | null>(null);
  const [sendPlanError, setSendPlanError] = useState<string | null>(null);

  // The license screen: price, where to transfer, and the request in flight.
  const [billing, setBilling] = useState<BillingScreen | null>(null);
  // Whether the license screen has answered. Until it has, "not active" is an
  // assumption, not a fact, and showing it made an active coach read a locked
  // license for the first second of every visit.
  const [licenseLoaded, setLicenseLoaded] = useState(false);
  const [payMethod, setPayMethod] = useState<string>('');
  const [payReference, setPayReference] = useState('');
  const [payProof, setPayProof] = useState('');
  const [submittingPayment, setSubmittingPayment] = useState(false);
  // The license code the owner hands the coach: one code, spent once.
  const [licenseCode, setLicenseCode] = useState('');
  const [redeemingLicense, setRedeemingLicense] = useState(false);
  // Going back to a trainee account: a wrong signup, undone.
  const [steppingDown, setSteppingDown] = useState(false);

  // Saving Bio State
  const [savingBio, setSavingBio] = useState(false);

  // Client Details Modal
  const [selectedClient, setSelectedClient] = useState<ClientDetail | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);
  // The coach's own plan and notes for the open trainee, kept out of check-ins.
  const [coachPlan, setCoachPlan] = useState('');
  const [coachNoteText, setCoachNoteText] = useState('');
  const [savingCoachNote, setSavingCoachNote] = useState(false);

  // Custom Macro Form Modal
  const [editMacroModal, setEditMacroModal] = useState<ClientSummary | null>(null);
  const [customCalories, setCustomCalories] = useState<number>(2200);
  const [customProtein, setCustomProtein] = useState<number>(180);
  const [customCarbs, setCustomCarbs] = useState<number>(220);
  const [customFat, setCustomFat] = useState<number>(60);
  const [submittingMacros, setSubmittingMacros] = useState(false);

  const handleImageFileUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    if (!file.type.startsWith('image/')) {
      toast.error('يرجى اختيار ملف صورة صالح (JPG, PNG, WebP).');
      return;
    }

    if (file.size > 15 * 1024 * 1024) {
      toast.error('حجم الصورة كبير جداً، يرجى اختيار صورة أصغر من 15 ميجابايت.');
      return;
    }

    const reader = new FileReader();
    reader.onload = (event) => {
      const result = event.target?.result as string;
      const img = new window.Image();
      img.onload = () => {
        const canvas = document.createElement('canvas');
        const MAX_SIZE = 800;
        let width = img.width;
        let height = img.height;
        if (width > height) {
          if (width > MAX_SIZE) {
            height = Math.round((height * MAX_SIZE) / width);
            width = MAX_SIZE;
          }
        } else {
          if (height > MAX_SIZE) {
            width = Math.round((width * MAX_SIZE) / height);
            height = MAX_SIZE;
          }
        }
        canvas.width = width;
        canvas.height = height;
        const ctx = canvas.getContext('2d');
        ctx?.drawImage(img, 0, 0, width, height);
        const compressedDataUrl = canvas.toDataURL('image/jpeg', 0.88);
        setSelectedAvatarPreview(compressedDataUrl);
        toast.success('تم تحميل الصورة، اضغط حفظ لتطبيقها');
      };
      img.src = result;
    };
    reader.readAsDataURL(file);
  };

  const handleSaveAvatar = async (urlToSave: string) => {
    if (!urlToSave) return;
    setSavingAvatar(true);
    try {
      const res = await fetch('/api/coach/profile', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ avatar_url: urlToSave }),
      });
      if (res.ok) {
        setCoachAvatarUrl(urlToSave);
        toast.success('تم حفظ صورتك الشخصية');
        setAvatarModal(false);
      } else {
        toast.error('فشل حفظ الصورة الشخصية');
      }
    } catch {
      toast.error('خطأ في الاتصال بالسيرفر');
    } finally {
      setSavingAvatar(false);
    }
  };

  const fetchCoachData = async () => {
    setLoading(true);
    setRosterError(false);
    try {
      // The four reads are independent, so they go together. Run one after the
      // other, a slow endpoint held up the whole screen and the coach read that
      // as "stuck".
      const [meRes, bellRes, licenseRes, clientsRes] = await Promise.all([
        fetch('/api/me').catch(() => null),
        fetch('/api/notifications').catch(() => null),
        fetch('/api/coach/activate', { method: 'POST' }).catch(() => null),
        fetch('/api/coach/clients').catch(() => null),
      ]);

      if (meRes && (meRes.status === 401 || meRes.status === 403)) {
        // The session is gone. Sign-in is the only useful screen, and it
        // carries its own way back in.
        window.location.assign('/api/auth/expired');
        return;
      }
      if (meRes && meRes.ok) {
        const meData = await meRes.json().catch(() => ({}));
        setCoachGender(meData.gender === 'female' ? 'female' : 'male');
        setIsCoachActive(!!meData.is_coach_active);
        setCoachBio(meData.coach_bio || '');
        setCoachAvatarUrl(meData.coach_avatar_url || '');
      }

      if (bellRes && bellRes.ok) {
        const data = await bellRes.json().catch(() => ({}));
        setUnreadCount(Number(data.unread_count) || 0);
      }

      if (licenseRes && licenseRes.ok) {
        const screen: BillingScreen = await licenseRes.json();
        setBilling(screen);
        setIsCoachActive(!!screen.is_active);
        if (screen.methods.length > 0) {
          setPayMethod((current) => current || screen.methods[0].id);
        }
      }
      // Either way the answer is in: a failed read must not leave the header
      // stuck on a spinner, and must not claim the license is off.
      setLicenseLoaded(true);

      if (!clientsRes) {
        setRosterError(true);
      } else if (clientsRes.status === 403) {
        const refusal = await clientsRes.json().catch(() => ({} as { code?: string }));
        if (refusal?.code === 'license_required') {
          // A coach account without a license: the roster is shut, the session
          // and the account are fine, so this is not a sign-out.
          setIsCoachActive(false);
          setClients([]);
        } else {
          // Signed in, but not a coach: send them to their own dashboard instead
          // of clearing a session that is perfectly valid.
          window.location.assign('/dashboard');
          return;
        }
      } else if (clientsRes.status === 401) {
        window.location.assign('/api/auth/expired');
        return;
      } else if (clientsRes.ok) {
        setClients(await clientsRes.json());
      } else {
        setRosterError(true);
        toast.error('فشل تحميل قائمة المتدربين');
      }
    } catch (err) {
      toast.error('خطأ في الاتصال بسيرفر الكوتش');
    } finally {
      setLoading(false);
    }
  };

  const redeemLicense = async () => {
    const code = licenseCode.trim().toUpperCase();
    if (!code) return;
    setRedeemingLicense(true);
    try {
      const res = await fetch('/api/coach/license', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ code }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        throw new Error(data.detail || data.error || 'الكود مش مقبول.');
      }
      setIsCoachActive(true);
      setLicenseCode('');
      toast.success(data.message || 'رخصتك اتفعّلت.');
      // The license unlocks the invite codes, so the screen re-reads both.
      queueMicrotask(() => {
        fetchCoachData();
        loadInvites();
      });
    } catch (err) {
      toast.error(errorMessage(err, 'مش قادر أفعّل الرخصة دلوقتي. جرّب تاني.'));
    } finally {
      setRedeemingLicense(false);
    }
  };

  // A coach account that was a mistake at signup goes back to being a trainee.
  // The backend clears the coach fields and revokes what it left behind; this
  // only asks, once more if there is a roster to lose, and then leaves the
  // coach screens entirely.
  const stepDownToTrainee = async () => {
    const ask =
      clients.length > 0
        ? `الحساب هيتحوّل لمتدرب وهيفصل ${clients.length} متدرب عنك. تكمل؟`
        : 'هيتحوّل حسابك لحساب متدرب، وتقدر تدخل على تمرينك وأكلك على طول. تكمل؟';
    if (!window.confirm(ask)) return;

    setSteppingDown(true);
    try {
      const res = await fetch('/api/coach/step-down', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ confirm: clients.length > 0 }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        throw new Error(data.error || data.detail || 'مش قادرين نحوّل حسابك دلوقتي.');
      }
      toast.success(data.message || 'حسابك بقى حساب متدرب.');
      window.location.assign('/dashboard');
    } catch (err) {
      toast.error(errorMessage(err, 'مش قادرين نحوّل حسابك دلوقتي. جرّب تاني.'));
      setSteppingDown(false);
    }
  };

  useEffect(() => {
    // Deferred: the fetch flips a loading flag straight away, and doing that
    // inside the effect body renders the screen twice on mount.
    queueMicrotask(() => {
      fetchCoachData();
    });
  }, []);

  // A coach without a license has no roster tab; if that is where they were,
  // the license screen is the one that says what to do next.
  useEffect(() => {
    if (licenseLoaded && !isCoachActive && activeTab === 'clients') {
      queueMicrotask(() => setActiveTab('license'));
    }
  }, [licenseLoaded, isCoachActive, activeTab]);

  // Deep link into a tab (?tab=profile|license) so a coach can be sent straight there.
  useEffect(() => {
    const tab = new URLSearchParams(window.location.search).get('tab');
    if (tab === 'profile' || tab === 'license' || tab === 'clients') {
      // Deferred like the fetch above: setting state inside the effect body
      // renders the screen twice on mount.
      queueMicrotask(() => setActiveTab(tab));
    }
  }, []);

  const copyText = async (text: string, done: string) => {
    try {
      await navigator.clipboard.writeText(text);
      toast.success(done);
    } catch {
      toast.error('مش قادر أنسخ، اكتبه بإيدك.');
    }
  };

  const loadInvites = async () => {
    setInvitesLoading(true);
    try {
      const res = await fetch('/api/coach/invites');
      if (res.ok) {
        setInvites(await res.json());
      }
    } catch {
      toast.error('مش قادر أجيب أكواد الدعوة دلوقتي.');
    } finally {
      setInvitesLoading(false);
    }
  };

  const openInviteModal = () => {
    setAddClientModal(true);
    queueMicrotask(() => loadInvites());
  };

  const mintInvite = async () => {
    setMintingInvite(true);
    try {
      const res = await fetch('/api/coach/invites', { method: 'POST' });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        throw new Error(data.detail || data.error || 'مش قادر أصدر كود دلوقتي.');
      }
      setNewInvite(data);
      setInvites((prev) => [data, ...prev]);
    } catch (err) {
      toast.error(errorMessage(err, 'مش قادر أصدر كود دلوقتي.'));
    } finally {
      setMintingInvite(false);
    }
  };

  const revokeInvite = async (id: number) => {
    setRevokingId(id);
    try {
      const res = await fetch(`/api/coach/invites/${id}/revoke`, { method: 'POST' });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        throw new Error(data.detail || data.error || 'مش قادر ألغي الكود.');
      }
      setInvites((prev) =>
        prev.map((row) => (row.id === id ? { ...row, status: data.status || 'revoked' } : row))
      );
      setNewInvite((prev) => (prev && prev.id === id ? null : prev));
      toast.success('الكود اتلغى ومش هيربط حد.');
    } catch (err) {
      toast.error(errorMessage(err, 'مش قادر ألغي الكود.'));
    } finally {
      setRevokingId(null);
    }
  };

  const inviteMessage = (code: string) =>
    `أهلاً! كود الدعوة بتاعك في أبيكس فيت: ${code}. اكتبه في خانة «كود دعوة الكابتن» وأنت بتعمل الحساب، وهتلاقيني مدربك على طول.`;

  const methodLabel = (id: string) =>
    id === 'instapay' ? 'InstaPay' : id === 'vodafone_cash' ? 'فودافون كاش' : id;

  const inviteStatusAr = (status: string) =>
    status === 'used' ? 'اتستخدم' : status === 'revoked' ? 'ملغي' : 'متاح';

  const submitPayment = async () => {
    setSubmittingPayment(true);
    try {
      const res = await fetch('/api/coach/payment-requests', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          method: payMethod,
          reference: payReference,
          proof_url: payProof.trim() || null,
        }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        throw new Error(data.detail || data.error || 'مش قادر أبعت الطلب دلوقتي.');
      }
      setPayReference('');
      setPayProof('');
      toast.success('وصلنا طلبك، هنراجعه ونفعّل الرخصة.');
      const licenseRes = await fetch('/api/coach/activate', { method: 'POST' });
      if (licenseRes.ok) setBilling(await licenseRes.json());
    } catch (err) {
      toast.error(errorMessage(err, 'مش قادر أبعت الطلب دلوقتي.'));
    } finally {
      setSubmittingPayment(false);
    }
  };

  const handleSaveBio = async () => {
    setSavingBio(true);
    try {
      const res = await fetch('/api/coach/profile', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          bio: coachBio,
          avatar_url: coachAvatarUrl,
        }),
      });

      if (res.ok) {
        toast.success('تم حفظ النبذة والملف الشخصي');
      } else {
        toast.error('فشل حفظ التعديلات');
      }
    } catch {
      toast.error('خطأ في الاتصال بالسيرفر');
    } finally {
      setSavingBio(false);
    }
  };

  const handleRemoveClient = async (client: ClientSummary) => {
    const confirmRemove = window.confirm(`هل أنت متأكد من إلغاء اشتراك وطرد المتدرب ${client.email} من قائمتك؟`);
    if (!confirmRemove) return;

    try {
      const res = await fetch(`/api/coach/clients/${client.id}`, {
        method: 'DELETE',
      });

      if (res.ok) {
        toast.success(`تم إزالة المتدرب ${client.email} من قائمتك.`);
        setClients(prev => prev.filter(c => c.id !== client.id));
      } else {
        toast.error('فشل إزالة المتدرب');
      }
    } catch {
      toast.error('خطأ في الاتصال بالسيرفر');
    }
  };

  const openSendPlan = (clientSummary: ClientSummary) => {
    setSendPlanClient(clientSummary);
    setSendPlanNote('');
    setSentPlan(null);
    setSendPlanError(null);
  };

  const sendPlan = async () => {
    if (!sendPlanClient) return;
    setSendingPlan(true);
    setSendPlanError(null);
    try {
      const res = await fetch('/api/coach/send-plan', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ client_id: sendPlanClient.id, note: sendPlanNote }),
      });
      const body = await res.json().catch(() => ({}));
      if (!res.ok) {
        setSendPlanError(body?.detail || 'مش قادرين نبعت الخطة. جرّب تاني.');
        return;
      }
      setSentPlan({ message: body?.message || '', sent_at: body?.sent_at || '' });
    } catch {
      setSendPlanError('مش قادرين نبعت الخطة. جرّب تاني.');
    } finally {
      setSendingPlan(false);
    }
  };

  const handleOpenClientDetails = async (clientSummary: ClientSummary) => {
    setDetailLoading(true);
    try {
      const res = await fetch(`/api/coach/clients/${clientSummary.id}`);
      if (res.ok) {
        const data = await res.json();
        setSelectedClient(data);
        setCoachPlan(data.coach_note?.plan || '');
        setCoachNoteText(data.coach_note?.note || '');
      } else {
        toast.error('فشل تحميل تفاصيل المتدرب');
      }
    } catch {
      toast.error('خطأ في الاتصال بالسيرفر');
    } finally {
      setDetailLoading(false);
    }
  };

  const handleSaveCoachNote = async () => {
    if (!selectedClient) return;
    setSavingCoachNote(true);
    try {
      const res = await fetch(`/api/coach/clients/${selectedClient.client.id}/note`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ plan: coachPlan, note: coachNoteText }),
      });
      if (!res.ok) {
        const body = await res.json().catch(() => ({}));
        toast.error(body?.detail || 'مش قادرين نحفظ الملاحظات. جرّب تاني.');
        return;
      }
      toast.success('تم حفظ ملاحظات المتدرب.');
    } catch {
      toast.error('خطأ في الاتصال بالسيرفر');
    } finally {
      setSavingCoachNote(false);
    }
  };

  const handleOpenMacroEditor = (clientSummary: ClientSummary) => {
    setEditMacroModal(clientSummary);
    setCustomCalories(2200);
    setCustomProtein(180);
    setCustomCarbs(220);
    setCustomFat(60);
  };

  const handleSaveMacroOverride = async () => {
    if (!editMacroModal) return;
    setSubmittingMacros(true);
    try {
      const res = await fetch(`/api/coach/clients/${editMacroModal.id}/override-macros`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          custom_calories: customCalories,
          custom_protein_g: customProtein,
          custom_carbs_g: customCarbs,
          custom_fat_g: customFat,
        }),
      });

      if (res.ok) {
        toast.success(`تم تعيين خطة الماكروز المخصصة للمتدرب ${editMacroModal.email}`);
        setEditMacroModal(null);
        fetchCoachData();
      } else {
        toast.error('فشل حفظ الماكروز');
      }
    } catch {
      toast.error('خطأ في حفظ الماكروز');
    } finally {
      setSubmittingMacros(false);
    }
  };

  const handleResetMacroOverride = async (clientId: number) => {
    try {
      const res = await fetch(`/api/coach/clients/${clientId}/override-macros`, {
        method: 'DELETE',
      });
      if (res.ok) {
        toast.success('تمت استعادة حسابات الذكاء الاصطناعي التلقائية');
        setEditMacroModal(null);
        fetchCoachData();
      } else {
        toast.error('فشل إعادة ضبط الماكروز');
      }
    } catch {
      toast.error('خطأ في إعادة الضبط');
    }
  };

  // Remaining days calculator helper
  const getRemainingDays = (expiryStr?: string) => {
    if (!expiryStr) return 30;
    const expiry = new Date(expiryStr);
    const now = new Date();
    const diffTime = expiry.getTime() - now.getTime();
    return Math.ceil(diffTime / (1000 * 60 * 60 * 24));
  };

  const filteredClients = clients.filter(c => 
    c.email.toLowerCase().includes(search.toLowerCase()) || 
    c.goal.toLowerCase().includes(search.toLowerCase())
  );

  const isFemaleCoach = coachGender === 'female';
  const defaultAvatar = isFemaleCoach ? '/images/female_coach_portrait.jpg' : '/images/coach_portrait.jpg';
  const currentAvatar = coachAvatarUrl || defaultAvatar;

  return (
    <div className="apx" dir="rtl" lang="ar" style={{ paddingTop: 20 }}>
      <div className="max-w-7xl mx-auto space-y-8 relative z-10">
        
        {/* Coach header: identity, invite code, sign out */}
        <header className="rounded-3xl border border-[#E9E9EB] bg-white p-5 sm:p-6 flex flex-col sm:flex-row sm:items-center gap-4 sm:gap-6">
          <div className="flex items-start gap-4 min-w-0 flex-1">
            <button
              type="button"
              onClick={() => {
                setSelectedAvatarPreview(currentAvatar);
                setAvatarModal(true);
              }}
              title="تغيير الصورة الشخصية"
              className="relative w-14 h-14 sm:w-16 sm:h-16 rounded-2xl overflow-hidden border border-[#E9E9EB] shrink-0 group"
            >
              <Image src={currentAvatar} alt="صورة المدرب" fill priority className="object-cover" />
              <span className="absolute inset-0 bg-[#131316]/55 opacity-0 group-hover:opacity-100 transition-opacity flex items-center justify-center text-white">
                <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><path d="M4 8.5A2.5 2.5 0 0 1 6.5 6h1L9 4h6l1.5 2h1A2.5 2.5 0 0 1 20 8.5v8A2.5 2.5 0 0 1 17.5 19h-11A2.5 2.5 0 0 1 4 16.5z"/><circle cx="12" cy="12.5" r="3.2"/></svg>
              </span>
            </button>

            <div className="min-w-0 flex-1">
              <div className="flex items-center gap-1.5">
                <ApexLogo size="sm" showText={false} />
                <span className="text-[#6B6B74] font-bold text-[11px]">أبيكس فيت برو</span>
              </div>
              <h1 className="text-lg sm:text-2xl font-black text-[#131316] mt-1 leading-snug">
                {isFemaleCoach ? 'لوحة تحكم الكابتن المدربة والبطلات' : 'لوحة تحكم الكابتن المدرب والأبطال'}
              </h1>
              <p className="text-[#6B6B74] text-[11.5px] sm:text-[12.5px] mt-1 leading-relaxed">
                {isFemaleCoach
                  ? 'متابعة متدرباتك، أوزانهن وتمارينهن، وتعيين الماكروز.'
                  : 'متابعة متدربينك، أوزانهم وتمارينهم، وتعيين الماكروز.'}
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2 sm:shrink-0">
            {!licenseLoaded ? null : isCoachActive ? (
              <Link
                href="/dashboard/notifications"
                className="dash-bell"
                aria-label="الإشعارات"
                title="الإشعارات"
              >
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                  <path d="M18 8a6 6 0 1 0-12 0c0 6-2 7-2 7h16s-2-1-2-7" />
                  <path d="M13.7 20a2 2 0 0 1-3.4 0" />
                </svg>
                {unreadCount > 0 && <b>{unreadCount}</b>}
              </Link>
            ) : (
              <div className="flex flex-wrap items-center gap-3 rounded-xl bg-[#FFF0E9] border border-[#F0531B]/20 px-3 py-2">
                <div>
                  <p className="text-[11.5px] font-bold text-[#131316]">رخصة الكود مش مفعّلة</p>
                  <p className="text-[10px] text-[#6B6B74] mt-0.5">فعّل الرخصة عشان يبقى عندك كود تدعو بيه المتدربين</p>
                </div>
                <button
                  onClick={() => setActiveTab('license')}
                  className="px-3 py-1.5 bg-[#F0531B] hover:bg-[#d94815] text-white font-bold rounded-lg text-[11px] transition-colors"
                >
                  تفعيل الرخصة
                </button>
              </div>
            )}
            <LogoutButton />
          </div>
        </header>

        {rosterError && (
          <div className="rounded-2xl border border-[#F0531B]/20 bg-[#FFF0E9] px-4 py-3 flex flex-wrap items-center gap-3">
            <p className="text-[12px] font-bold text-[#131316] flex-1 min-w-0">
              مش قادرين نحمّل قائمة المتدربين دلوقتي. بياناتك زي ما هي.
            </p>
            <button
              onClick={fetchCoachData}
              className="px-3 py-1.5 bg-white border border-[#E9E9EB] text-[#131316] font-bold rounded-lg text-[11px]"
            >
              جرّب تاني
            </button>
            <LogoutButton />
          </div>
        )}

        {/* Tabs */}
        <div className="flex gap-1.5 text-[12.5px] font-bold bg-white p-1.5 rounded-2xl border border-[#E9E9EB] overflow-x-auto whitespace-nowrap">
          {([
            // Without a license there is no roster to show and nothing to
            // analyse, so those two doors are not drawn at all.
            ...(isCoachActive
              ? [{ id: 'clients' as const, label: `المتدربون (${clients.length})` }]
              : []),
            { id: 'profile' as const, label: 'ملفي الشخصي' },
            { id: 'license' as const, label: 'الرخصة والاشتراك' },
          ]).map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`shrink-0 py-2 px-3.5 rounded-xl transition-colors ${
                activeTab === tab.id
                  ? 'bg-[#FFF0E9] text-[#F0531B]'
                  : 'text-[#6B6B74] hover:text-[#131316] hover:bg-[#F4F4F5]'
              }`}
            >
              {tab.label}
              {tab.id === 'clients' && unreadCount > 0 && (
                <span className="ms-1.5 inline-flex items-center justify-center min-w-[17px] h-[17px] px-1 rounded-full bg-[#F0531B] text-white text-[10px] font-black align-middle">
                  {unreadCount}
                </span>
              )}
            </button>
          ))}
        </div>

        {/* TAB 1: CLIENTS ROSTER & SUBSCRIPTIONS */}
        {activeTab === 'clients' && (
          <section className="space-y-6">
            {/* Search + add */}
            <div className="flex items-center gap-2 mx-2.5 sm:mx-0">
              <input
                type="text"
                placeholder="ابحث بالإيميل أو الهدف"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="w-full max-w-[380px] h-11 bg-white border border-[#E9E9EB] text-[#131316] rounded-xl px-4 text-[12.5px] placeholder:text-[#6B6B74] focus:ring-2 focus:ring-[#F0531B]/25 outline-none transition-all"
              />
              {isCoachActive && (
                <button
                  type="button"
                  onClick={openInviteModal}
                  className="shrink-0 h-11 px-4 rounded-xl font-bold text-[12px] text-white bg-[#F0531B] hover:bg-[#d94815] transition-colors whitespace-nowrap"
                >
                  <span className="hidden sm:inline">إضافة متدرب</span>
                  <span className="sm:hidden">إضافة</span>
                </button>
              )}
              {isCoachActive && (
                <Link
                  href="/coach/analytics"
                  className="shrink-0 h-11 px-4 inline-flex items-center rounded-xl bg-[#F4F4F5] text-[#131316] text-[12px] font-bold hover:bg-[#E9E9EB] transition-colors whitespace-nowrap"
                >
                  التحليلات
                </Link>
              )}
            </div>

            {loading ? (
              <div className="py-20 text-center text-[#6B6B74]">
                <div className="w-10 h-10 border-4 border-[#F0531B]/30 border-t-transparent rounded-full animate-spin mx-auto mb-4"></div>
                بنحمّل قايمة المتدربين...
              </div>
            ) : filteredClients.length === 0 ? (
              <div className="bg-[#F4F4F5] backdrop-blur-2xl border border-[#E9E9EB] rounded-3xl p-12 text-center text-[#6B6B74] space-y-4 shadow-2xl">
                <p className="text-2xl font-black text-[#131316]">مفيش متدربين مرتبطين بيك لسه</p>
                <p className="text-xs sm:text-sm max-w-md mx-auto text-[#6B6B74] leading-relaxed">
                  اصدر كود لمتدرب واحد من زر <strong className="text-[#131316]">إضافة متدرب</strong>: هتلاقي كود ورسالة جاهزة تبعتها له. المتدرب يكتبه وقت إنشاء الحساب أو من صفحته بعد كده، وأول ما يكتبه هيتضاف هنا على طول.
                </p>
                <button
                  onClick={openInviteModal}
                  className="px-5 py-2.5 bg-[#FFF0E9] hover:bg-[#FFF0E9] text-[#131316] font-bold text-xs rounded-xl  mt-2 inline-flex items-center gap-1.5"
                >
                  <span>إضافة أول متدرب</span>
                </button>
              </div>
            ) : (
              <div className={`grid grid-cols-1 gap-6 ${filteredClients.length > 1 ? 'md:grid-cols-2' : 'mx-auto w-full max-w-2xl'}`}>
                {filteredClients.map((client) => {
                  const remainingDays = getRemainingDays(client.subscription_expires_at);
                  const isExpired = remainingDays <= 0;

                  return (
                    <div 
                      key={client.id}
                      className={`backdrop-blur-2xl border rounded-3xl p-6 space-y-4 transition-all duration-300 hover:-translate-y-1.5  relative overflow-hidden group ${
                        client.gender === 'female' 
                          ? 'bg-white hover:border-[#F0531B]/30 hover:' 
                          : 'bg-white hover:border-[#F0531B]/30 hover:'
                      } ${isExpired ? 'border-[#F0531B]/30' : 'border-[#E9E9EB]'}`}
                    >
                      {/* Trainee Card Header: Top Bar with Avatar, Name, Badges & Expel Button */}
                      <div className="flex items-start justify-between gap-3 pb-3 border-b border-[#E9E9EB]">
                        <div className="flex items-center gap-3 min-w-0 flex-1">
                          <div className={`w-14 h-14 rounded-2xl overflow-hidden relative border-2 shrink-0 ${
                            client.gender === 'female' 
                              ? 'border-[#F0531B]/30' 
                              : 'border-[#F0531B]/30'
                          }`}>
                            <Image 
                              src={client.gender === 'female' ? '/images/female_trainee_workout.jpg' : '/images/trainee_workout.jpg'} 
                              alt="Trainee Avatar" 
                              fill 
                              className="object-cover"
                            />
                          </div>

                          <div className="min-w-0 flex-1">
                            <p className="font-black text-[#131316] text-base sm:text-lg truncate">
                              {client.full_name && client.full_name.trim() !== '' ? client.full_name : client.email.split('@')[0]}
                            </p>
                            <div className="flex items-center gap-1.5 mt-1">
                              <span className={`px-2 py-0.5 rounded-md text-[10px] font-black ${
                                client.gender === 'female'
                                  ? 'bg-[#FFF0E9] text-[#F0531B] border border-[#F0531B]/30'
                                  : 'bg-[#FFF0E9] text-[#F0531B] border border-[#F0531B]/30'
                              }`}>
                                {client.gender === 'female' ? 'بطلة' : 'بطل'}
                              </span>
                              <span className="text-[10px] text-[#6B6B74] bg-[#F4F4F5] px-2 py-0.5 rounded border border-[#E9E9EB] font-semibold">
                                {client.goal === 'lose_fat' ? 'تنشيف' : client.goal === 'gain_muscle' ? 'تضخيم' : 'لياقة وثبات'}
                              </span>
                            </div>
                          </div>
                        </div>
                      </div>

                      <div className="space-y-1 text-[11.5px]">
                        <div className="flex items-center justify-between gap-2 text-[#6B6B74]">
                          <span className="shrink-0">البريد</span>
                          <span className="font-mono truncate" dir="ltr">{client.email}</span>
                        </div>
                        <div className="flex items-center justify-between gap-2 text-[#6B6B74]">
                          <span className="shrink-0">الهاتف</span>
                          <span className="flex items-center gap-2">
                            <span className="font-mono font-bold text-[#131316]" dir="ltr">{client.phone_number || 'بدون رقم'}</span>
                            {client.phone_number && (
                              <a
                                href={`https://wa.me/${client.phone_number.replace(/[^0-9]/g, '')}`}
                                target="_blank"
                                rel="noreferrer"
                                className="text-[#F0531B] font-bold underline"
                              >
                                واتساب
                              </a>
                            )}
                          </span>
                        </div>
                      </div>

                      <div className="grid grid-cols-2 gap-2">
                        <div className="rounded-xl bg-[#F4F4F5] px-3 py-2">
                          <p className="text-[10.5px] text-[#6B6B74]">آخر وزن مسجل</p>
                          <p className="font-extrabold text-[#131316] text-[13.5px] mt-0.5">
                            {client.last_weight_kg ? `${client.last_weight_kg} كجم` : `${client.weight_kg} كجم`}
                          </p>
                          <p className="text-[10px] text-[#6B6B74] mt-0.5">
                            {client.last_weight_on ? shortDateAr(client.last_weight_on) : 'من البروفايل'}
                          </p>
                        </div>
                        <div className="rounded-xl bg-[#F4F4F5] px-3 py-2">
                          <p className="text-[10.5px] text-[#6B6B74]">آخر تمرين</p>
                          <p className="font-extrabold text-[#131316] text-[13.5px] mt-0.5">{client.last_log_date ? shortDateAr(client.last_log_date) : 'مفيش'}</p>
                        </div>
                        <div className="rounded-xl bg-[#F4F4F5] px-3 py-2">
                          <p className="text-[10.5px] text-[#6B6B74]">آخر نشاط</p>
                          <p className="font-extrabold text-[#131316] text-[13.5px] mt-0.5">{client.last_activity_on ? shortDateAr(client.last_activity_on) : 'مفيش'}</p>
                        </div>
                        <div className="rounded-xl bg-[#F4F4F5] px-3 py-2">
                          <p className="text-[10.5px] text-[#6B6B74]">انضم في</p>
                          <p className="font-extrabold text-[#131316] text-[13.5px] mt-0.5">{client.joined_date ? shortDateAr(client.joined_date) : '—'}</p>
                        </div>
                      </div>

                      <div className="flex items-center justify-between gap-2 text-[11.5px]">
                        <span className="text-[#6B6B74]">الاشتراك</span>
                        <span className={`px-2 py-0.5 rounded-full text-[10.5px] font-extrabold ${
                          isExpired ? 'bg-[#F4F4F5] text-[#6B6B74]' : 'bg-[#FFF0E9] text-[#F0531B]'
                        }`}>
                          {isExpired ? 'انتهى' : `متبقي ${remainingDays} يوم`}
                        </span>
                      </div>

                      <div className="flex items-center gap-2 pt-1">
                        <button
                          onClick={() => handleOpenMacroEditor(client)}
                          className="flex-1 py-2.5 rounded-xl font-extrabold text-[12px] bg-[#F0531B] hover:bg-[#d94815] text-white transition-all"
                        >
                          {client.has_custom_macros ? 'تعديل الماكروز' : 'تعيين الماكروز'}
                        </button>
                        <button
                          onClick={() => handleOpenClientDetails(client)}
                          className="py-2.5 px-3.5 rounded-xl font-bold text-[12px] bg-[#F4F4F5] text-[#131316] transition-all"
                        >
                          التفاصيل
                        </button>
                      </div>

                      <button
                        type="button"
                        onClick={() => openSendPlan(client)}
                        className="w-full py-2.5 rounded-xl font-bold text-[12px] bg-[#F4F4F5] text-[#131316] hover:bg-[#E9E9EB] transition-colors"
                      >
                        ابعت الخطة
                      </button>

                      <button
                        type="button"
                        onClick={() => handleRemoveClient(client)}
                        className="w-full pt-1 text-[11px] font-bold text-[#6B6B74] hover:text-[#131316] transition-colors"
                      >
                        إزالة المتدرب من قائمتي
                      </button>

                    </div>
                  );
                })}
              </div>
            )}
          </section>
        )}

        {/* TAB 2: COACH PROFILE, BIO & RATING */}
        {activeTab === 'profile' && (
          <section className="max-w-4xl mx-auto space-y-8">
            <div className={`backdrop-blur-2xl border rounded-3xl p-6 sm:p-8 space-y-6  ${
              isFemaleCoach 
                ? 'bg-white border-[#F0531B]/30' 
                : 'bg-white border-[#F0531B]/30'
            }`}>
              
              <div className="flex flex-col sm:flex-row items-center gap-6 pb-6 border-b border-[#E9E9EB]">
                <div 
                  onClick={() => {
                    setSelectedAvatarPreview(currentAvatar);
                    setAvatarModal(true);
                  }}
                  className={`relative w-28 h-28 rounded-3xl overflow-hidden border-2 shrink-0 cursor-pointer group  ${
                    isFemaleCoach ? 'border-[#F0531B]/30 hover:border-[#F0531B]/30' : 'border-[#F0531B]/30 hover:border-[#F0531B]/30'
                  }`}
                  title="اضغط هنا لتغيير صورتك الشخصية"
                >
                  <Image src={currentAvatar} alt="" fill className="object-cover group-hover:scale-105 transition-transform duration-300" />
                  <div className="absolute inset-0 bg-[#131316]/60 opacity-0 group-hover:opacity-100 transition-opacity flex flex-col items-center justify-center gap-1 text-white">
                    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><path d="M4 8.5A2.5 2.5 0 0 1 6.5 6h1L9 4h6l1.5 2h1A2.5 2.5 0 0 1 20 8.5v8A2.5 2.5 0 0 1 17.5 19h-11A2.5 2.5 0 0 1 4 16.5z"/><circle cx="12" cy="12.5" r="3.2"/></svg>
                    <span className="text-[10px] font-black">تغيير الصورة</span>
                  </div>
                </div>

                <div className="space-y-2 text-center sm:text-right">
                  <h2 className="text-2xl font-black text-[#131316]">
                    {isFemaleCoach ? 'ملف الكابتن المدربة' : 'ملف الكابتن المدرب'}
                  </h2>
                  <p className="text-xs text-[#6B6B74]">
                    الملف ده بيظهر لمتدربينك، وبيقول لهم خبرتك الرياضية.
                  </p>
                </div>
              </div>

              {/* Photo & Avatar Controls */}
              <div className="space-y-3 bg-[#F4F4F5] p-5 rounded-2xl border border-[#E9E9EB]">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                  <div>
                    <label className="block text-xs font-black text-[#131316] uppercase tracking-wider">
                      الصورة الشخصية للمدرب
                    </label>
                    <p className="text-[11px] text-[#6B6B74] mt-0.5">
                      ارفع صورتك من جهازك، أو اختار أفتار رياضي جاهز بضغطة.
                    </p>
                  </div>
                  
                  <div className="flex items-center gap-2 flex-wrap">
                    <button
                      type="button"
                      onClick={() => {
                        setSelectedAvatarPreview(currentAvatar);
                        setAvatarModal(true);
                      }}
                      className="px-4 py-2.5 rounded-xl font-black text-xs text-[#131316] bg-white border border-[#E9E9EB] hover:bg-[#F4F4F5] transition-colors flex items-center gap-1.5"
                    >
                      <span>تغيير الصورة أو اختيار أفتار</span>
                    </button>

                    {coachAvatarUrl && (
                      <button
                        type="button"
                        onClick={() => handleSaveAvatar('')}
                        className="px-3 py-2.5 bg-[#F4F4F5] hover:bg-[#F4F4F5] text-xs rounded-xl text-[#6B6B74] font-bold transition-all"
                      >
                        رجّع الافتراضي
                      </button>
                    )}
                  </div>
                </div>
              </div>

              {/* Bio & Credentials Input */}
              <div className="space-y-3">
                <label className="block text-xs font-black text-[#6B6B74] uppercase tracking-wider">
                  عرّف نفسك واكتب شهاداتك الرياضية
                </label>
                <textarea
                  rows={4}
                  value={coachBio}
                  onChange={(e) => setCoachBio(e.target.value)}
                  placeholder="اكتب نبذة عنك، وشهاداتك الرياضية (زي ISSA أو ACE)، وسنين خبرتك في بطولات كمال الأجسام والفتنس، وفلسفتك في التدريب. الكلام ده بيظهر لكل لاعبينك..."
                  className="w-full bg-[#F4F4F5] border border-[#E9E9EB] text-[#131316] rounded-2xl p-4 text-xs sm:text-sm focus:ring-2 focus:ring-[#F0531B]/30 outline-none leading-relaxed"
                />
              </div>

              <div className="pt-2 flex justify-end">
                <button
                  type="button"
                  onClick={handleSaveBio}
                  disabled={savingBio}
                  className={`px-8 py-3 rounded-xl font-black text-xs text-white transition-all flex items-center gap-2 ${
                    isFemaleCoach
                      ? 'bg-[#F0531B] hover:bg-[#d94815] '
                      : 'bg-[#F0531B] hover:bg-[#d94815] '
                  }`}
                >
                  <span>{savingBio ? 'بنحفظ...' : 'حفظ النبذة والملف الشخصي'}</span>
                </button>
              </div>

            </div>
          </section>
        )}

        {/* TAB 3: LICENSE ACTIVATION & INVITE CODE */}
        {activeTab === 'license' && (
          <section className="max-w-3xl mx-auto space-y-6">
            {licenseLoaded && !isCoachActive && (
              <div className="rounded-3xl p-6 sm:p-8 border border-[#F0531B]/30 bg-white space-y-4">
                <div>
                  <h3 className="text-lg font-black text-[#131316]">عندك كود رخصة؟</h3>
                  <p className="text-[11.5px] text-[#6B6B74] mt-1 leading-relaxed">
                    اكتب الكود اللي وصلك من إدارة أبيكس فيت. كل كود بيشتغل مرة واحدة، وبيفتح لوحتك ككوتش على طول.
                  </p>
                </div>
                <div className="flex flex-col sm:flex-row gap-2">
                  <input
                    type="text"
                    value={licenseCode}
                    onChange={(e) => setLicenseCode(e.target.value.toUpperCase())}
                    placeholder="APEX-XXXX-XXXX"
                    dir="ltr"
                    className="flex-1 h-11 rounded-xl border border-[#E9E9EB] bg-white px-3 text-[13px] font-mono font-bold text-[#131316] outline-none focus:ring-2 focus:ring-[#F0531B]/25"
                  />
                  <button
                    type="button"
                    onClick={redeemLicense}
                    disabled={redeemingLicense || !licenseCode.trim()}
                    className="h-11 px-5 rounded-xl bg-[#F0531B] hover:bg-[#d94815] disabled:opacity-60 text-white font-black text-[12.5px] transition-colors"
                  >
                    {redeemingLicense ? 'بنفعّل...' : 'فعّل الرخصة'}
                  </button>
                </div>
                <p className="text-[10.5px] text-[#6B6B74]">سعر الرخصة لسه بيتحدد، وهيتكتب هنا أول ما يتقرر.</p>
              </div>
            )}

            <div className="rounded-3xl p-6 sm:p-8 border border-[#E9E9EB] bg-white space-y-6">
              <div className="flex items-center gap-4">
                <span className={`w-12 h-12 rounded-2xl flex items-center justify-center shrink-0 ${
                  isCoachActive ? 'bg-[#FFF0E9] text-[#F0531B]' : 'bg-[#F4F4F5] text-[#6B6B74]'
                }`}>
                  {isCoachActive ? (<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round"><path d="M12 3 4.5 6v5.5c0 4.4 3.1 8.3 7.5 9.5 4.4-1.2 7.5-5.1 7.5-9.5V6z"/><path d="m9 12 2.2 2.2L15.5 10"/></svg>) : (<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><rect x="4.5" y="10.5" width="15" height="10" rx="2.5"/><path d="M8 10.5V7.8a4 4 0 0 1 8 0v2.7"/></svg>)}
                </span>
                <div>
                  <h3 className="text-2xl font-black text-[#131316]">
                    {isCoachActive ? 'رخصة المدرب معتمدة ونشطة' : 'تفعيل رخصة إصدار كود المتدربين'}
                  </h3>
                  <p className="text-xs text-[#6B6B74] mt-1">
                    {isCoachActive 
                      ? 'رخصتك شغالة. كل كود بتصدره بيربط متدرب واحد بس، وتقدر تلغيه طول ما محدش استخدمه.' 
                      : 'الرخصة بتتفعل بعد تحويل ومراجعة. حسابك مش هيتغير من غير طلب منك.'}
                  </p>
                </div>
              </div>

              {isCoachActive ? (
                <div className="p-5 bg-[#F4F4F5] border border-[#E9E9EB] rounded-2xl space-y-4">
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                    <div>
                      <p className="text-xs text-[#6B6B74]">أكواد الدعوة</p>
                      <p className="text-2xl font-black text-[#F0531B] mt-1">
                        {invites.filter((row) => row.status === 'unused').length} كود متاح
                      </p>
                    </div>
                    <button
                      onClick={openInviteModal}
                      className="px-5 py-2.5 bg-[#F0531B] hover:bg-[#d94815] text-white font-bold rounded-xl text-xs transition-colors"
                    >
                      إضافة متدرب
                    </button>
                  </div>
                  <p className="text-[11px] text-[#6B6B74] border-t border-[#E9E9EB] pt-3 leading-relaxed">
                    كل كود لمتدرب واحد. المتدرب بيكتبه وهو بيعمل حسابه في خانة (كود دعوة الكابتن) أو من صفحته بعد كده، وأول ما يكتبه هيظهر في لوحتك على طول وتقدر تعدّل أكله وتمرينه.
                  </p>
                </div>
              ) : (
                <div className="space-y-5">
                  {billing ? (
                    <>
                      <div className="p-5 bg-[#F4F4F5] border border-[#F0531B]/30 rounded-2xl space-y-3">
                        <div className="flex justify-between items-center text-xs">
                          <span className="text-[#6B6B74]">رسوم رخصة المدرب المعتمد:</span>
                          <strong className="text-[#F0531B] text-lg font-black font-mono">{billing.amount_egp} ج.م / شهر</strong>
                        </div>
                        {billing.launch && billing.launch_note ? (
                          <p className="text-[11px] font-bold text-[#F0531B]">
                            {billing.launch_note} · باقي {billing.launch_slots_left} مكان
                          </p>
                        ) : null}
                        <p className="text-xs text-[#6B6B74] leading-relaxed">
                          الرخصة بتديك: أكواد دعوة لمتدربينك، ومتابعتهم من غير حد، وتعديل الماكروز بإيدك، ولوحة تحليلات للأوزان والفحوصات الأسبوعية.
                        </p>
                      </div>

                      {!billing.available ? (
                        <div className="rounded-2xl bg-[#FFF0E9] border border-[#F0531B]/20 px-4 py-3 space-y-1">
                          <p className="text-sm font-black text-[#131316]">التفعيل بيتم من إدارة أبيكس فيت</p>
                          <p className="text-[11.5px] text-[#6B6B74] leading-relaxed">
                            أرقام التحويل لسه مش متظبطة، فمفيش دفع أونلاين دلوقتي. ابعتلنا على الدعم وقولنا إنك عايز تفعّل رخصة المدرب، وهنظبطها معاك يدويًا — ومفيش أي مبلغ هيتخصم منك من غير موافقتك.
                          </p>
                        </div>
                      ) : billing.pending ? (
                        <div className="rounded-2xl bg-[#F4F4F5] border border-[#E9E9EB] p-4 space-y-1.5">
                          <p className="text-sm font-black text-[#131316]">طلبك تحت المراجعة</p>
                          <p className="text-[11.5px] text-[#6B6B74] leading-relaxed">
                            استلمنا طلب تفعيل بـ{billing.pending.amount_egp} ج.م ({methodLabel(billing.pending.method)}) — رقم العملية{' '}
                            <span className="font-mono">{billing.pending.reference}</span>. هنراجعه ونفعّل الرخصة، وهتلاقي إشعار في الجرس.
                          </p>
                        </div>
                      ) : (
                        <>
                          <div className="space-y-2">
                            <p className="text-[12px] font-black text-[#131316]">حوّل على:</p>
                            {billing.methods.map((method) => (
                              <div key={method.id} className="flex items-center justify-between gap-2 rounded-xl border border-[#E9E9EB] bg-white px-3 py-2.5">
                                <div>
                                  <p className="text-[10.5px] text-[#6B6B74]">{method.label}</p>
                                  <p className="font-mono text-[13px] font-black text-[#131316] select-all">{method.number}</p>
                                </div>
                                <button type="button" onClick={() => copyText(method.number, 'اتنسخ الرقم')} className="text-[11px] font-bold text-[#F0531B]">نسخ</button>
                              </div>
                            ))}
                          </div>

                          <ol className="space-y-1.5 text-[11.5px] text-[#6B6B74] leading-relaxed list-decimal ps-4">
                            {billing.steps.map((step) => (
                              <li key={step}>{step}</li>
                            ))}
                          </ol>

                          <div className="space-y-3 rounded-2xl border border-[#E9E9EB] p-4">
                            <div className="space-y-1.5">
                              <label className="text-[11.5px] font-bold text-[#131316] block">طريقة الدفع</label>
                              <div className="flex gap-2">
                                {billing.methods.map((method) => (
                                  <button
                                    key={method.id}
                                    type="button"
                                    onClick={() => setPayMethod(method.id)}
                                    className={`px-3 py-2 rounded-xl text-[11.5px] font-bold border transition-colors ${
                                      payMethod === method.id
                                        ? 'bg-[#FFF0E9] border-[#F0531B]/40 text-[#F0531B]'
                                        : 'bg-white border-[#E9E9EB] text-[#6B6B74]'
                                    }`}
                                  >
                                    {method.label}
                                  </button>
                                ))}
                              </div>
                            </div>
                            <div className="space-y-1.5">
                              <label className="text-[11.5px] font-bold text-[#131316] block">رقم العملية</label>
                              <input
                                value={payReference}
                                onChange={(e) => setPayReference(e.target.value)}
                                placeholder="مثال: 8842190"
                                className="w-full h-11 rounded-xl border border-[#E9E9EB] bg-white px-3 text-[12.5px] text-[#131316] outline-none focus:ring-2 focus:ring-[#F0531B]/25"
                              />
                            </div>
                            <div className="space-y-1.5">
                              <label className="text-[11.5px] font-bold text-[#131316] block">لينك صورة التحويل (اختياري)</label>
                              <input
                                value={payProof}
                                onChange={(e) => setPayProof(e.target.value)}
                                placeholder="https://..."
                                dir="ltr"
                                className="w-full h-11 rounded-xl border border-[#E9E9EB] bg-white px-3 text-[12.5px] text-[#131316] outline-none focus:ring-2 focus:ring-[#F0531B]/25"
                              />
                            </div>
                            <button
                              type="button"
                              onClick={submitPayment}
                              disabled={submittingPayment || payReference.trim().length < 4}
                              className="w-full py-3.5 rounded-xl bg-[#F0531B] hover:bg-[#d94815] text-white font-black text-[12.5px] disabled:opacity-60"
                            >
                              {submittingPayment ? 'بنبعت...' : 'ابعت الطلب للمراجعة'}
                            </button>
                          </div>
                        </>
                      )}

                      {billing.requests.filter((row) => row.status === 'rejected').slice(0, 1).map((row) => (
                        <div key={row.id} className="rounded-2xl bg-[#FFF0E9] border border-[#F0531B]/20 px-4 py-3 space-y-1">
                          <p className="text-[12px] font-black text-[#131316]">آخر طلب اترفض</p>
                          <p className="text-[11.5px] text-[#6B6B74] leading-relaxed">
                            {row.rejection_reason || 'من غير سبب مكتوب.'}
                          </p>
                        </div>
                      ))}
                    </>
                  ) : (
                    <p className="text-xs text-[#6B6B74]">بنحمّل بيانات الرخصة...</p>
                  )}
                </div>
              )}
            </div>

            {/* The way out of a wrong signup: back to a trainee account. */}
            <div className="rounded-3xl p-6 sm:p-8 border border-[#E9E9EB] bg-white space-y-3">
              <div>
                <h3 className="text-[14px] font-black text-[#131316]">حسابك مش حساب كوتش؟</h3>
                <p className="text-[11.5px] text-[#6B6B74] mt-1 leading-relaxed">
                  لو اخترت «كوتش» بالغلط وأنت عايز تتمرن وتتابع أكلك كمتدرب، حوّل الحساب من هنا.
                  البيانات اللي كتبتها بتفضل، وكل حاجة خاصة بالكوتش بتتشال.
                </p>
              </div>
              <button
                type="button"
                onClick={stepDownToTrainee}
                disabled={steppingDown}
                className="w-full sm:w-auto px-5 py-3 rounded-xl font-black text-[12.5px] bg-[#F4F4F5] text-[#131316] border border-[#E9E9EB] hover:bg-[#E9E9EB] disabled:opacity-60 transition-colors"
              >
                {steppingDown ? 'بنحوّل الحساب...' : 'أنا مش كوتش — رجّعني متدرب'}
              </button>
            </div>
          </section>
        )}

      </div>

      {/* Modal: how a trainee joins (invite code only) */}
      {sendPlanClient && (
        <div className="fixed inset-0 z-[100] flex items-center justify-center p-3 sm:p-6 bg-black/40 backdrop-blur-md">
          <div className="w-full max-w-md bg-white border border-[#E9E9EB] rounded-3xl p-5 space-y-4" dir="rtl">
            <div className="flex items-baseline justify-between gap-2">
              <b className="text-[16px] text-[#131316]">
                {sentPlan ? 'الخطة اتبعتت' : `ابعت الخطة لـ${firstName(sendPlanClient.full_name, sendPlanClient.email)}`}
              </b>
              <button
                type="button"
                onClick={() => setSendPlanClient(null)}
                className="text-[11.5px] font-bold text-[#6B6B74] hover:text-[#131316]"
              >
                إغلاق
              </button>
            </div>

            {sentPlan ? (
              <>
                <p className="rounded-2xl bg-[#F4F4F5] px-3.5 py-3 text-[12.5px] leading-[1.9] text-[#131316]">
                  {sentPlan.message}
                </p>
                <p className="text-[11.5px] text-[#6B6B74]">
                  وصلت في {clock(sentPlan.sent_at)}، وهتلاقيها في إشعارات المتدرب.
                </p>
                <button
                  type="button"
                  onClick={() => setSendPlanClient(null)}
                  className="w-full py-3 rounded-xl font-bold text-[13px] bg-[#F0531B] text-white hover:bg-[#d94815] transition-colors"
                >
                  تمام
                </button>
              </>
            ) : (
              <>
                <p className="text-[12.5px] leading-[1.8] text-[#6B6B74]">
                  هتبعتله تمرينه وأيام التمرين وهدفه اليومي من السعرات والبروتين. الكلام اللي هتكتبه هنا
                  بيتبعت قبله.
                </p>
                <textarea
                  rows={3}
                  value={sendPlanNote}
                  onChange={(e) => setSendPlanNote(e.target.value)}
                  placeholder="ملاحظة اختيارية للمتدرب"
                  className="w-full bg-[#F4F4F5] border border-transparent focus:border-[#F0531B] focus:bg-white text-[#131316] placeholder:text-[#6B6B74] rounded-xl p-3 text-[13px] outline-none text-right transition-colors"
                />
                {sendPlanError && (
                  <p
                    role="alert"
                    className="rounded-xl px-3 py-2.5 text-[12.5px] leading-[1.7] text-[#131316]"
                    style={{ background: '#FFF0E9', border: '1px solid rgba(240,83,27,0.25)' }}
                  >
                    {sendPlanError}
                  </p>
                )}
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={sendPlan}
                    disabled={sendingPlan}
                    className="flex-1 py-3 rounded-xl font-bold text-[13px] bg-[#F0531B] text-white hover:bg-[#d94815] disabled:opacity-60 transition-colors"
                  >
                    {sendingPlan ? 'بنبعت...' : 'ابعت الخطة'}
                  </button>
                  <button
                    type="button"
                    onClick={() => setSendPlanClient(null)}
                    className="px-4 py-3 rounded-xl font-bold text-[13px] bg-[#F4F4F5] text-[#131316] hover:bg-[#E9E9EB] transition-colors"
                  >
                    إلغاء
                  </button>
                </div>
              </>
            )}
          </div>
        </div>
      )}

      {addClientModal && (
        <div className="fixed inset-0 bg-black/45 backdrop-blur-md flex items-center justify-center p-4 z-50 animate-in fade-in">
          <div className="bg-white border border-[#E9E9EB] rounded-3xl max-w-lg w-full p-6 sm:p-8 space-y-5 shadow-2xl max-h-[90vh] overflow-y-auto">
            <div className="flex justify-between items-center pb-3 border-b border-[#E9E9EB]">
              <h3 className="text-lg font-black text-[#131316]">إضافة متدرب</h3>
              <button onClick={() => setAddClientModal(false)} aria-label="إغلاق" className="text-[#6B6B74] hover:text-[#131316] font-bold text-lg"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round"><path d="M6 6l12 12M18 6L6 18"/></svg></button>
            </div>

            <p className="text-xs text-[#6B6B74] leading-relaxed">
              كل كود بيربط متدرب واحد بس. اصدر كود، ابعتله الرسالة الجاهزة، وهو يكتبه في خانة «كود دعوة الكابتن» وقت التسجيل أو من صفحته بعد كده.
            </p>

            {!isCoachActive ? (
              <div className="rounded-2xl bg-[#FFF0E9] border border-[#F0531B]/20 px-3.5 py-3 space-y-1.5">
                <p className="text-[12px] font-bold text-[#131316]">إصدار الأكواد محتاج رخصة مدرب مفعّلة</p>
                <p className="text-[11px] text-[#6B6B74] leading-relaxed">الدفع لسه مش متاح، ولما يفتح هتقدر تصدر أكواد لمتدربينك.</p>
              </div>
            ) : newInvite ? (
              <div className="rounded-2xl bg-[#FFF0E9] border border-[#F0531B]/25 p-4 space-y-3">
                <div className="flex items-center justify-between gap-2">
                  <p className="text-[11px] font-bold text-[#6B6B74]">الكود الجديد — لمتدرب واحد</p>
                  <span className="text-[10px] font-bold text-[#F0531B]">{inviteStatusAr(newInvite.status)}</span>
                </div>
                <p className="font-mono text-xl font-black text-[#131316] tracking-widest text-center select-all">{newInvite.code}</p>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                  <button type="button" onClick={() => copyText(newInvite.code, 'اتنسخ الكود')} className="py-2.5 rounded-xl bg-white border border-[#E9E9EB] text-[#131316] font-bold text-[11.5px]">نسخ الكود</button>
                  <button type="button" onClick={() => copyText(inviteMessage(newInvite.code), 'اتنسخت الرسالة الجاهزة')} className="py-2.5 rounded-xl bg-[#F0531B] hover:bg-[#d94815] text-white font-bold text-[11.5px]">نسخ الرسالة الجاهزة</button>
                </div>
                <p className="rounded-xl bg-white border border-[#E9E9EB] px-3 py-2.5 text-[11.5px] leading-[1.9] text-[#131316]">{inviteMessage(newInvite.code)}</p>
                <button type="button" onClick={mintInvite} disabled={mintingInvite} className="w-full py-2 rounded-xl text-[11px] font-bold text-[#6B6B74] hover:text-[#131316] disabled:opacity-60">
                  {mintingInvite ? 'بصدر...' : 'اصدر كود تاني'}
                </button>
              </div>
            ) : (
              <button
                type="button"
                onClick={mintInvite}
                disabled={mintingInvite}
                className="w-full py-3.5 rounded-xl bg-[#F0531B] hover:bg-[#d94815] text-white font-black text-[12.5px] disabled:opacity-60"
              >
                {mintingInvite ? 'بصدر الكود...' : 'اصدر كود لمتدرب جديد'}
              </button>
            )}

            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <p className="text-[12px] font-black text-[#131316]">أكوادك</p>
                {invitesLoading && <span className="text-[10.5px] text-[#6B6B74]">بنجيب...</span>}
              </div>
              {invites.length === 0 ? (
                <p className="text-[11.5px] text-[#6B6B74] leading-relaxed">
                  {invitesLoading ? 'لحظة...' : 'لسه مفيش أكواد. أول كود هتعمله هيظهر هنا مع مين استخدمه وإمتى.'}
                </p>
              ) : (
                <ul className="space-y-2 max-h-64 overflow-y-auto">
                  {invites.map((row) => (
                    <li key={row.id} className="rounded-xl border border-[#E9E9EB] px-3 py-2.5 space-y-1">
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-mono text-[12px] font-black text-[#131316] tracking-wider select-all">{row.code}</span>
                        <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${row.status === 'unused' ? 'bg-[#FFF0E9] text-[#F0531B]' : 'bg-[#F4F4F5] text-[#6B6B74]'}`}>
                          {inviteStatusAr(row.status)}
                        </span>
                      </div>
                      <div className="flex items-center justify-between gap-2 text-[10.5px] text-[#6B6B74]">
                        <span className="truncate">
                          {row.status === 'used' && row.used_by_email
                            ? `${row.used_by_email}${row.used_at ? ' · ' + shortDate(row.used_at) : ''}`
                            : row.created_at
                              ? `اتعمل ${shortDate(row.created_at)}`
                              : ''}
                        </span>
                        {row.status === 'unused' ? (
                          <button
                            type="button"
                            onClick={() => revokeInvite(row.id)}
                            disabled={revokingId === row.id}
                            className="shrink-0 text-[#F0531B] font-bold hover:underline disabled:opacity-60"
                          >
                            {revokingId === row.id ? '...' : 'إلغاء'}
                          </button>
                        ) : null}
                      </div>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Modal: Custom Macro Target Form */}
      {editMacroModal && (
        <div className="fixed inset-0 bg-black/45 backdrop-blur-md flex items-center justify-center p-4 z-[120]">
          <div className="bg-white border border-[#E9E9EB] rounded-3xl max-w-lg w-full p-8 space-y-6 shadow-2xl">
            <div className="flex justify-between items-center border-b border-[#E9E9EB] pb-4">
              <div>
                <h3 className="text-xl font-bold text-[#131316]">تعيين أهداف الماكروز للمتدرب</h3>
                <p className="text-xs text-[#6B6B74]">{editMacroModal.email}</p>
              </div>
              <button 
                onClick={() => setEditMacroModal(null)} 
                className="text-[#6B6B74] hover:text-[#131316] font-bold text-lg"
              >
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round"><path d="M6 6l12 12M18 6L6 18"/></svg>
              </button>
            </div>

            <div className="space-y-4">
              <div>
                <label className="text-xs text-[#6B6B74] font-bold block mb-1">سعرات النهاردة</label>
                <input 
                  type="number" 
                  value={customCalories} 
                  onChange={e => setCustomCalories(Number(e.target.value))}
                  className="w-full bg-[#F4F4F5] border border-[#E9E9EB] text-[#131316] rounded-xl p-3 text-sm focus:ring-2 focus:ring-[#F0531B]/30 outline-none"
                />
              </div>

              <div className="grid grid-cols-3 gap-3">
                <div>
                  <label className="text-xs text-[#6B6B74] font-bold block mb-1">بروتين (جم)</label>
                  <input 
                    type="number" 
                    value={customProtein} 
                    onChange={e => setCustomProtein(Number(e.target.value))}
                    className="w-full bg-[#F4F4F5] border border-[#E9E9EB] text-[#131316] rounded-xl p-3 text-sm focus:ring-2 focus:ring-[#F0531B]/30 outline-none"
                  />
                </div>
                <div>
                  <label className="text-xs text-[#6B6B74] font-bold block mb-1">كارب</label>
                  <input 
                    type="number" 
                    value={customCarbs} 
                    onChange={e => setCustomCarbs(Number(e.target.value))}
                    className="w-full bg-[#F4F4F5] border border-[#E9E9EB] text-[#131316] rounded-xl p-3 text-sm focus:ring-2 focus:ring-[#F0531B]/30 outline-none"
                  />
                </div>
                <div>
                  <label className="text-xs text-[#6B6B74] font-bold block mb-1">دهون</label>
                  <input 
                    type="number" 
                    value={customFat} 
                    onChange={e => setCustomFat(Number(e.target.value))}
                    className="w-full bg-[#F4F4F5] border border-[#E9E9EB] text-[#131316] rounded-xl p-3 text-sm focus:ring-2 focus:ring-[#F0531B]/30 outline-none"
                  />
                </div>
              </div>

              <div className="flex gap-3 pt-4 border-t border-[#E9E9EB]">
                <button
                  type="button"
                  onClick={handleSaveMacroOverride}
                  disabled={submittingMacros}
                  className="flex-1 py-3 bg-[#F0531B] hover:bg-[#d94815] text-white font-bold text-xs rounded-xl transition-colors"
                >
                  {submittingMacros ? 'بنحفظ...' : 'تطبيق الخطة فورياً'}
                </button>

                {editMacroModal.has_custom_macros && (
                  <button
                    type="button"
                    onClick={() => handleResetMacroOverride(editMacroModal.id)}
                    className="px-4 py-3 bg-white hover:bg-[#F4F4F5] text-[#131316] border border-[#E9E9EB] rounded-xl text-xs font-bold transition-colors"
                  >
                    استعادة الحساب التلقائي
                  </button>
                )}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Modal: Client Workout & Check-In Details */}
      {selectedClient && (
        <div className="fixed inset-0 bg-black/45 backdrop-blur-md flex items-center justify-center p-4 z-50">
          <div className="bg-white border border-[#E9E9EB] rounded-3xl max-w-2xl w-full p-8 max-h-[90vh] overflow-y-auto space-y-6  custom-scrollbar">
            <div className="flex justify-between items-center border-b border-[#E9E9EB] pb-4">
              <div>
                <h3 className="text-xl font-bold text-[#131316]">
                  {selectedClient.client.full_name || selectedClient.client.email.split('@')[0]}
                </h3>
                <div className="flex items-center gap-3 mt-1 text-xs text-[#6B6B74] font-mono">
                  <span dir="ltr">{selectedClient.client.email}</span>
                  {selectedClient.client.phone_number && (
                    <span className="text-[#F0531B] font-bold" dir="ltr">{selectedClient.client.phone_number}</span>
                  )}
                </div>
              </div>
              <button 
                onClick={() => setSelectedClient(null)} 
                className="text-[#6B6B74] hover:text-[#131316] font-bold text-lg"
              >
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round"><path d="M6 6l12 12M18 6L6 18"/></svg>
              </button>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
              {[
                { label: 'الهدف', value: goalAr(selectedClient.client.goal) },
                { label: 'الوزن الحالي', value: `${selectedClient.client.weight_kg} كجم` },
                { label: 'الطول', value: `${selectedClient.client.height_cm} سم` },
                { label: 'أيام التمرين', value: `${selectedClient.client.days_per_week} أيام في الأسبوع` },
              ].map((f) => (
                <div key={f.label} className="bg-[#F4F4F5] rounded-xl p-3">
                  <div className="text-[10px] font-bold text-[#6B6B74]">{f.label}</div>
                  <div className="text-[12.5px] font-black text-[#131316] mt-0.5">{f.value}</div>
                </div>
              ))}
            </div>

            {selectedClient.adherence && (
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
                <div className="rounded-xl bg-[#FFF0E9] border border-[#F0531B]/20 p-3">
                  <div className="text-[10px] font-bold text-[#6B6B74]">الالتزام (آخر 14 يوم)</div>
                  <div className="text-[13px] font-black text-[#131316] mt-0.5">
                    {selectedClient.adherence.trained_days} من {selectedClient.adherence.planned_sessions} تمرينة
                  </div>
                </div>
                <div className="rounded-xl bg-[#F4F4F5] p-3">
                  <div className="text-[10px] font-bold text-[#6B6B74]">أيام فيها أكل مسجل</div>
                  <div className="text-[13px] font-black text-[#131316] mt-0.5">
                    {selectedClient.meal_days?.length ?? 0} يوم
                  </div>
                </div>
                <div className="rounded-xl bg-[#F4F4F5] p-3">
                  <div className="text-[10px] font-bold text-[#6B6B74]">آخر وزن مسجل</div>
                  <div className="text-[13px] font-black text-[#131316] mt-0.5">
                    {selectedClient.weight_series && selectedClient.weight_series.length > 0
                      ? `${selectedClient.weight_series[selectedClient.weight_series.length - 1].weight_kg} كجم`
                      : 'مفيش قياس'}
                  </div>
                </div>
              </div>
            )}

            {selectedClient.weight_series && selectedClient.weight_series.length > 1 && (
              <div className="bg-white border border-[#E9E9EB] rounded-xl p-3 space-y-2">
                <div className="text-[10px] font-bold text-[#6B6B74]">الوزن على مدار الوقت</div>
                <div className="flex items-end gap-1.5 h-24">
                  {(() => {
                    const points = selectedClient.weight_series!.slice(-12);
                    const values = points.map((point) => point.weight_kg);
                    const lowest = Math.min(...values);
                    const span = Math.max(...values) - lowest || 1;
                    return points.map((point) => (
                      <div key={point.date} className="flex-1 flex flex-col items-center justify-end gap-1 h-full">
                        <span className="text-[9px] font-bold text-[#131316]">{point.weight_kg}</span>
                        <div
                          className="w-full rounded-t bg-[#F0531B]/70"
                          style={{ height: `${12 + ((point.weight_kg - lowest) / span) * 48}px` }}
                        />
                        <span className="text-[8px] text-[#6B6B74]">{point.date.slice(5)}</span>
                      </div>
                    ));
                  })()}
                </div>
              </div>
            )}

            <div className="bg-white border border-[#E9E9EB] rounded-xl p-3 space-y-2">
              <div className="text-[10px] font-bold text-[#6B6B74]">بيانات التدريب اللي المتدرب كتبها</div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                {[
                  { label: 'إصابات أو قيود', value: selectedClient.client.injuries },
                  { label: 'المعدات', value: selectedClient.client.available_equipment },
                  { label: 'أيام مفضلة', value: selectedClient.client.preferred_days },
                  { label: 'أوقات مفضلة', value: selectedClient.client.preferred_times },
                ].map((f) => (
                  <div key={f.label} className="bg-[#F4F4F5] rounded-lg px-3 py-2">
                    <div className="text-[10px] font-bold text-[#6B6B74]">{f.label}</div>
                    <div className="text-[12px] font-bold text-[#131316] mt-0.5 break-words">
                      {f.value || 'مكتبش حاجة لسه'}
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="bg-white border border-[#E9E9EB] rounded-xl p-3 space-y-2">
              <div className="text-[10px] font-bold text-[#6B6B74]">خطة وملاحظات المدرب</div>
              <textarea
                value={coachPlan}
                onChange={(e) => setCoachPlan(e.target.value)}
                rows={3}
                placeholder="الخطة: تمارين الأسبوع، التقسيم، الأوزان المستهدفة…"
                className="w-full border border-[#E9E9EB] rounded-lg px-3 py-2 text-[12px] font-bold text-[#131316] outline-none focus:ring-2 focus:ring-[#F0531B]/25"
              />
              <textarea
                value={coachNoteText}
                onChange={(e) => setCoachNoteText(e.target.value)}
                rows={2}
                placeholder="ملاحظات: إيه اللي وقف معاه، إيه اللي نجح…"
                className="w-full border border-[#E9E9EB] rounded-lg px-3 py-2 text-[12px] font-bold text-[#131316] outline-none focus:ring-2 focus:ring-[#F0531B]/25"
              />
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={handleSaveCoachNote}
                  disabled={savingCoachNote}
                  className="px-3 py-1.5 bg-[#F0531B] hover:bg-[#d94815] disabled:opacity-60 text-white font-bold rounded-lg text-[11.5px]"
                >
                  {savingCoachNote ? 'بنحفظ...' : 'احفظ الملاحظات'}
                </button>
                {selectedClient.coach_note?.updated_at && (
                  <span className="text-[10px] text-[#6B6B74]">آخر تحديث: {selectedClient.coach_note.updated_at.slice(0, 10)}</span>
                )}
              </div>
            </div>

            {selectedClient.client.custom_macros && (
              <div className="bg-[#FFF0E9] border border-[#F0531B]/25 rounded-xl p-3">
                <div className="text-[10px] font-bold text-[#6B6B74]">الخطة اللي ماشي عليها</div>
                <div className="text-[12.5px] font-black text-[#131316] mt-0.5">
                  {selectedClient.client.custom_macros.calories} سعرة · {selectedClient.client.custom_macros.protein_g} جم بروتين ·{' '}
                  {selectedClient.client.custom_macros.carbs_g} جم كارب · {selectedClient.client.custom_macros.fat_g} جم دهون
                </div>
              </div>
            )}

            <div className="space-y-3">
              <h4 className="text-sm font-bold text-[#F0531B]">آخر المتابعات</h4>
              {selectedClient.recent_checkins.length === 0 ? (
                <p className="text-xs text-[#6B6B74]">مفيش متابعات مسجلة لسه.</p>
              ) : (
                <div className="space-y-2">
                  {selectedClient.recent_checkins.map((c) => (
                    <div key={c.id} className="bg-[#F4F4F5] p-3 rounded-xl border border-[#E9E9EB] flex items-center justify-between gap-2 text-xs">
                      <span className="font-bold text-[#131316]">{c.weight_kg} كجم</span>
                      <span className="text-[#6B6B74]">
                        {typeof c.sleep_hours === 'number' ? `${c.sleep_hours} ساعات نوم` : 'مفيش بيانات نوم'}
                      </span>
                      <span className="text-[#6B6B74] text-[10px]">{shortDate(c.logged_at)}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="space-y-3">
              <h4 className="text-sm font-bold text-[#F0531B]">أكل آخر أسبوعين</h4>
              {!selectedClient.meal_days || selectedClient.meal_days.length === 0 ? (
                <p className="text-xs text-[#6B6B74]">مفيش أكل مسجل في آخر أسبوعين.</p>
              ) : (
                <div className="space-y-2">
                  {selectedClient.meal_days.slice(0, 14).map((day) => (
                    <div key={day.date} className="bg-[#F4F4F5] p-3 rounded-xl border border-[#E9E9EB] flex items-center justify-between gap-2 text-xs">
                      <span className="font-bold text-[#131316]">
                        {day.meals} وجبة · {Math.round(day.calories)} سعرة · {Math.round(day.protein_g)} جم بروتين
                      </span>
                      <span className="text-[#6B6B74] text-[10px]">{shortDate(day.date)}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="space-y-4">
              <h4 className="text-sm font-bold text-[#F0531B]">تمرين آخر أسبوعين</h4>
              {!selectedClient.workouts_14d || selectedClient.workouts_14d.length === 0 ? (
                <p className="text-xs text-[#6B6B74]">المتدرب لسه مسجلش أي تمرين في آخر أسبوعين.</p>
              ) : (
                <div className="space-y-2">
                  {selectedClient.workouts_14d.map((row, idx: number) => (
                    <div key={`${row.date}-${row.exercise_name}-${idx}`} className="bg-[#F4F4F5] p-3 rounded-xl border border-[#E9E9EB] flex items-center justify-between gap-2 text-xs">
                      <span className="font-bold text-[#131316]">{exerciseAr(row.exercise_name)}</span>
                      <span className="text-[#6B6B74]">
                        {row.sets} سيت{row.best_weight_kg ? ` · ${row.best_weight_kg} كجم` : ''}{row.reps ? ` × ${row.reps}` : ''}
                      </span>
                      <span className="text-[#6B6B74] text-[10px]">{shortDate(row.date)}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Modal: Avatar Photo Selection & Direct Upload */}
      {avatarModal && (
        <div className="fixed inset-0 bg-black/45 backdrop-blur-md flex items-center justify-center p-4 z-50 animate-in fade-in">
          <div className="bg-white border border-[#E9E9EB] rounded-3xl max-w-xl w-full p-6 sm:p-8 space-y-6  max-h-[90vh] overflow-y-auto custom-scrollbar">
            <div className="flex justify-between items-center pb-3 border-b border-[#E9E9EB]">
              <h3 className="text-lg sm:text-xl font-black text-[#131316] flex items-center gap-2">
                <span>غيّر صورة الكابتن (ارفع من جهازك أو اختار أفتار)</span>
              </h3>
              <button 
                onClick={() => setAvatarModal(false)} 
                className="text-[#6B6B74] hover:text-[#131316] font-bold text-lg"
              >
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round"><path d="M6 6l12 12M18 6L6 18"/></svg>
              </button>
            </div>

            {/* Current Active / Selected Preview */}
            <div className="flex flex-col sm:flex-row items-center gap-5 p-4 bg-[#F4F4F5] border border-[#E9E9EB] rounded-2xl">
              <div className={`relative w-24 h-24 rounded-2xl overflow-hidden border-2 shrink-0 ${
                isFemaleCoach ? 'border-[#F0531B]/30' : 'border-[#F0531B]/30'
              }`}>
                <Image 
                  src={selectedAvatarPreview || currentAvatar} 
                  alt="Preview Avatar" 
                  fill 
                  className="object-cover" 
                />
              </div>
              <div className="space-y-1 text-center sm:text-right flex-1">
                <p className="text-sm font-black text-[#131316]">معاينة صورتك المختارة</p>
                <p className="text-xs text-[#6B6B74]">
                  ارفع صورة من موبايلك أو الكمبيوتر، أو اختار أفتار رياضي من اللي تحت.
                </p>
                <button
                  type="button"
                  onClick={() => handleSaveAvatar(selectedAvatarPreview || currentAvatar)}
                  disabled={savingAvatar}
                  className="mt-2 px-5 py-2 rounded-xl text-xs font-black text-white bg-[#F0531B] hover:bg-[#d94815] transition-colors"
                >
                  {savingAvatar ? 'بنحفظ...' : 'احفظ الصورة دي'}
                </button>
              </div>
            </div>

            {/* Section 1: Upload from Device */}
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <label className="text-xs font-black text-[#6B6B74] uppercase tracking-wider flex items-center gap-2">
                  <span>رفع صورة من هاتفك أو جهازك</span>
                </label>
              </div>

              <input 
                type="file" 
                ref={fileInputRef} 
                accept="image/*" 
                onChange={handleImageFileUpload} 
                className="hidden" 
              />

              <button
                type="button"
                onClick={() => fileInputRef.current?.click()}
                className="w-full py-5 px-4 bg-[#FFF0E9] hover:bg-[#F4F4F5] border border-dashed border-[#F0531B]/35 rounded-2xl text-xs sm:text-[13px] font-bold text-[#131316] transition-colors flex flex-col items-center justify-center gap-2 group"
              >
                <span className="text-[#F0531B] group-hover:scale-105 transition-transform"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round"><path d="M12 16V4"/><path d="m7 9 5-5 5 5"/><path d="M4 15v3.5A1.5 1.5 0 0 0 5.5 20h13a1.5 1.5 0 0 0 1.5-1.5V15"/></svg></span>
                <span>اضغط هنا لاختيار صورة من هاتفك أو جهاز الكمبيوتر</span>
                <span className="text-[11px] text-[#6B6B74] font-normal">كاميرا أو معرض الصور · JPG, PNG, WebP</span>
              </button>
            </div>

            {/* Section 2: Presets Grid */}
            <div className="space-y-3">
              <label className="text-xs font-black text-[#6B6B74] uppercase tracking-wider flex items-center gap-2">
                    <span>أو اختار أفتار رياضي جاهز:</span>
              </label>

              <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
                {AVATAR_PRESETS.map((preset) => {
                  const isSelected = (selectedAvatarPreview || currentAvatar) === preset.src;
                  return (
                    <button
                      key={preset.id}
                      type="button"
                      onClick={() => setSelectedAvatarPreview(preset.src)}
                      className={`relative rounded-2xl overflow-hidden border-2 text-right p-1.5 transition-all group flex flex-col gap-1.5 bg-[#F4F4F5] ${
                        isSelected 
                          ? isFemaleCoach ? 'border-[#F0531B]/30 ring-2 ring-[#F0531B]/30' : 'border-[#F0531B]/30 ring-2 ring-[#F0531B]/30'
                          : 'border-[#E9E9EB] hover:border-[#E9E9EB]'
                      }`}
                    >
                      <div className="relative w-full h-24 rounded-xl overflow-hidden bg-black/50">
                        <Image 
                          src={preset.src} 
                          alt={preset.title} 
                          fill 
                          className="object-cover group-hover:scale-105 transition-transform duration-300" 
                        />
                        {isSelected && (
                          <span className="absolute top-1.5 right-1.5 bg-white text-[#131316] text-[10px] font-black px-1.5 py-0.5 rounded-md shadow">
                            مختار
                          </span>
                        )}
                      </div>
                      <p className="text-[11px] font-bold text-[#6B6B74] truncate px-1">{preset.title}</p>
                    </button>
                  );
                })}
              </div>
            </div>

            {/* Footer Buttons */}
            <div className="pt-2 flex gap-3 border-t border-[#E9E9EB]">
              <button
                type="button"
                onClick={() => handleSaveAvatar(selectedAvatarPreview || currentAvatar)}
                disabled={savingAvatar}
                className="flex-1 py-3 rounded-xl font-black text-xs text-white bg-[#F0531B] hover:bg-[#d94815] transition-colors"
              >
                {savingAvatar ? 'بنحفظ...' : 'تأكيد وحفظ الصورة'}
              </button>
              <button
                type="button"
                onClick={() => setAvatarModal(false)}
                className="px-5 py-3 bg-[#F4F4F5] hover:bg-[#F4F4F5] text-[#6B6B74] font-bold text-xs rounded-xl"
              >
                إلغاء
              </button>
            </div>
          </div>
        </div>
      )}

    </div>
  );
}
