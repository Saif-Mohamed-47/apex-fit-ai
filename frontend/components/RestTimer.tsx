'use client';

import { useState, useEffect } from 'react';

interface RestTimerProps {
  initialSeconds?: number;
  onFinish?: () => void;
}

export default function RestTimer({ initialSeconds = 90, onFinish }: RestTimerProps) {
  const [seconds, setSeconds] = useState(initialSeconds);
  const [isActive, setIsActive] = useState(false);
  const [selectedDuration, setSelectedDuration] = useState(initialSeconds);
  const [soundEnabled, setSoundEnabled] = useState(true);
  const [justFinished, setJustFinished] = useState(false);

  // Play realistic athletic gym countdown beep (Web Audio API - no external file required)
  const playBeepSound = () => {
    if (!soundEnabled) return;
    try {
      const AudioCtx =
        window.AudioContext ||
        (window as typeof window & { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
      if (!AudioCtx) return;
      const ctx = new AudioCtx();
      const now = ctx.currentTime;

      const createTone = (freq: number, start: number, dur: number) => {
        const osc = ctx.createOscillator();
        const gain = ctx.createGain();
        osc.type = 'sine';
        osc.frequency.setValueAtTime(freq, start);
        gain.gain.setValueAtTime(0.3, start);
        gain.gain.exponentialRampToValueAtTime(0.001, start + dur);
        osc.connect(gain);
        gain.connect(ctx.destination);
        osc.start(start);
        osc.stop(start + dur);
      };

      createTone(880, now, 0.12);
      createTone(880, now + 0.18, 0.12);
      createTone(1320, now + 0.36, 0.4);

      if (typeof window !== 'undefined' && 'vibrate' in navigator) {
        navigator.vibrate([200, 100, 200, 100, 400]);
      }
    } catch (e) {
      console.log('Audio playback error:', e);
    }
  };

  useEffect(() => {
    let interval: ReturnType<typeof setInterval> | null = null;
    if (isActive && seconds > 0) {
      interval = setInterval(() => {
        setSeconds((prev) => prev - 1);
      }, 1000);
    } else if (seconds === 0 && isActive) {
      queueMicrotask(() => {
        setIsActive(false);
        setJustFinished(true);
      });
      playBeepSound();
      if (onFinish) onFinish();
    }
    return () => {
      if (interval !== null) clearInterval(interval);
    };
  }, [isActive, seconds, onFinish, soundEnabled]);

  const startTimer = (dur: number) => {
    setSelectedDuration(dur);
    setSeconds(dur);
    setIsActive(true);
    setJustFinished(false);
  };

  const toggleTimer = () => {
    if (seconds === 0) {
      setSeconds(selectedDuration);
      setIsActive(true);
      setJustFinished(false);
    } else {
      setIsActive(!isActive);
      setJustFinished(false);
    }
  };

  const resetTimer = () => {
    setIsActive(false);
    setSeconds(selectedDuration);
    setJustFinished(false);
  };

  const formatTime = (totalSec: number) => {
    const mins = Math.floor(totalSec / 60);
    const secs = totalSec % 60;
    return `${mins}:${secs < 10 ? '0' : ''}${secs}`;
  };

  const progressPct = ((selectedDuration - seconds) / selectedDuration) * 100;

  return (
    <div className="bg-white border border-[#E9E9EB] rounded-3xl p-5 space-y-4">
      <div className="flex justify-between items-start gap-3">
        <div className="flex items-center gap-2.5">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" className="w-5 h-5 text-[#F0531B]"><circle cx="12" cy="13" r="7.5"/><path d="M12 9.5V13l2.2 1.6M9.5 3h5"/></svg>
          <div>
            <h4 className="font-bold text-[15px] text-[#131316]">عداد الراحة</h4>
            <p className="text-[11.5px] text-[#6B6B74] mt-0.5">صفارة لما الراحة تخلص</p>
          </div>
        </div>

        <button
          type="button"
          onClick={() => {
            setSoundEnabled(!soundEnabled);
            if (!soundEnabled) playBeepSound();
          }}
          className={`shrink-0 px-2.5 py-1 rounded-xl text-[11px] font-bold border transition-all ${
            soundEnabled
              ? 'bg-[#FFF0E9] text-[#F0531B] border-[#F0531B]/25'
              : 'bg-[#F4F4F5] text-[#6B6B74] border-transparent'
          }`}
        >
          <span className="inline-flex items-center gap-1">
            {soundEnabled ? (
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" className="w-3.5 h-3.5">
                <path d="M6.5 10a5.5 5.5 0 0 1 11 0c0 4 1.5 5.5 1.5 5.5H5S6.5 14 6.5 10Z" />
                <path d="M10 18.5a2.2 2.2 0 0 0 4 0" />
              </svg>
            ) : (
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" className="w-3.5 h-3.5">
                <path d="M6.5 10a5.5 5.5 0 0 1 8.4-4.7M17.5 10c0 4 1.5 5.5 1.5 5.5H8.5" />
                <path d="M10 18.5a2.2 2.2 0 0 0 4 0M4 4l16 16" />
              </svg>
            )}
            {soundEnabled ? 'الصوت شغال' : 'صامت'}
          </span>
        </button>
      </div>

      <div className="flex items-center gap-1 bg-[#F4F4F5] p-1 rounded-xl">
        {[45, 60, 90, 120, 180].map((dur) => (
          <button
            key={dur}
            onClick={() => startTimer(dur)}
            className={`flex-1 px-2 py-1.5 max-sm:min-h-[34px] rounded-lg text-[11.5px] font-bold transition-all ${
              selectedDuration === dur
                ? 'bg-[#F0531B] text-white'
                : 'text-[#6B6B74] hover:text-[#131316]'
            }`}
          >
            {dur < 60 ? `${dur} ث` : `${Math.floor(dur / 60)}:${String(dur % 60).padStart(2, '0')}`}
          </button>
        ))}
      </div>

      <div
        className={`bg-[#F4F4F5] border rounded-2xl p-4 flex items-center justify-between gap-3 transition-all ${
          justFinished
            ? 'border-[#F0531B]/60 bg-[#FFF0E9]'
            : 'border-transparent'
        }`}
      >
        <div>
          <p className="text-[11px] font-bold text-[#6B6B74]">
            {justFinished ? 'حان وقت المجموعة الجاية' : 'الوقت المتبقي'}
          </p>
          <p
            className={`text-4xl font-bold tracking-tight mt-0.5 ${
              justFinished ? 'text-[#F0531B]' : 'text-[#131316]'
            }`}
          >
            {formatTime(seconds)}
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={toggleTimer}
            className="px-4 py-2.5 rounded-xl font-bold text-[12px] bg-[#F0531B] text-white"
          >
            {isActive ? 'إيقاف مؤقت' : seconds === 0 ? 'راحة جديدة' : 'ابدأ الراحة'}
          </button>
          <button
            onClick={resetTimer}
            className="px-3 py-2.5 bg-white text-[#6B6B74] rounded-xl font-bold text-[12px]"
          >
            إعادة ضبط
          </button>
        </div>
      </div>

      <div className="w-full bg-[#F4F4F5] rounded-full h-1.5 overflow-hidden">
        <div
          className="h-full transition-all duration-1000 ease-linear bg-[#F0531B]"
          style={{ width: `${progressPct}%` }}
        />
      </div>
    </div>
  );
}
