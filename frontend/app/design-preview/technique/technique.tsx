'use client';

import ExerciseTechniqueSheet from '@/components/ExerciseTechniqueSheet';
import '@/app/dashboard/dashboard.css';

export default function TechniquePreview({ name }: { name: string }) {
  return (
    <div className="apx" dir="rtl" lang="ar" style={{ minHeight: '100vh', background: '#F4F4F5' }}>
      <ExerciseTechniqueSheet exerciseName={name} muscle="chest" onClose={() => {}} />
    </div>
  );
}
