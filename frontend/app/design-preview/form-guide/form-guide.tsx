'use client';

import { useState } from 'react';
import ExerciseFormGuideModal from '@/components/ExerciseFormGuideModal';
import '@/app/dashboard/dashboard.css';

export default function FormGuidePreview({ name }: { name: string }) {
  const [open, setOpen] = useState(true);
  return (
    <div className="apx" dir="rtl" lang="ar" style={{ minHeight: '100vh' }}>
      <div className="apx-wrap" style={{ paddingTop: 24 }}>
        <button type="button" className="apx-btn" onClick={() => setOpen(true)}>
          افتح دليل التكنيك
        </button>
      </div>
      <ExerciseFormGuideModal exerciseName={name} isOpen={open} onClose={() => setOpen(false)} />
    </div>
  );
}
