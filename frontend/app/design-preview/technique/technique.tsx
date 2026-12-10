'use client';

import ExerciseTechniqueSheet from '@/components/ExerciseTechniqueSheet';
import '@/app/dashboard/dashboard.css';

export default function TechniquePreview({ name, variant }: { name: string; variant?: 'dumbbell' | 'machine' | null }) {
  return (
    <div className="apx" dir="rtl" lang="ar" style={{ minHeight: '100vh', background: '#F4F4F5' }}>
      <ExerciseTechniqueSheet exerciseName={name} muscle="chest" initialVariant={variant} onClose={() => {}} />
    </div>
  );
}
