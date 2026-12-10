'use client';
import { useRouter } from 'next/navigation';

export default function LogoutButton() {
  const router = useRouter();

  const handleLogout = async () => {
    await fetch('/api/logout', { method: 'POST' });
    router.push('/auth');
  };

  return (
    <button
      onClick={handleLogout}
      className="border border-[#E9E9EB] text-[#6B6B74] hover:text-[#131316] bg-white px-4 py-2 rounded-xl text-[13px] font-bold transition-colors"
    >
      تسجيل الخروج
    </button>
  );
}
