'use client';

import { useState, useRef, useEffect } from 'react';
import Image from 'next/image';
import { forGender } from '@/lib/gender';

export interface VerifiedTargets {
  protein_g: number;
  target_calories: number;
  carbs_g: number;
  fat_g: number;
  workout_split: string;
}

export interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
  targets?: VerifiedTargets;
  flagMismatch?: boolean;
  flagMessage?: string;
}

// The assistant's own name must never reach the screen. Coach replies come from
// the backend, so the name can arrive inside the streamed text; this strips it at
// display time only. The stored/served text is left untouched.
const HIDDEN_NAMES = [/instinct\s+ai\s+agent/gi, /instinct\s+agent/gi, /\bai\s+agent\b/gi, /\binstinct\b/gi];

function hideAssistantName(text: string): string {
  if (!text) return text;
  let out = text;
  for (const pattern of HIDDEN_NAMES) out = out.replace(pattern, '');
  return out
    .replace(/[ \t]{2,}/g, ' ')
    .replace(/\s+([،,.!؟:])/g, '$1')
    .replace(/^[\s،,.!؟:\-]+/, '')
    .trim();
}

const CloseIcon = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
    <line x1="18" y1="6" x2="6" y2="18" />
    <line x1="6" y1="6" x2="18" y2="18" />
  </svg>
);

const SendIcon = () => (
  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round">
    <line x1="22" y1="2" x2="11" y2="13" />
    <polygon points="22 2 15 22 11 13 2 9 22 2" />
  </svg>
);

const ChatIcon = () => (
  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <path d="M21 11.5a8.4 8.4 0 0 1-9 8.4 9.4 9.4 0 0 1-3.8-.8L3 21l1.9-4.6A8.4 8.4 0 0 1 12 3.1a8.4 8.4 0 0 1 9 8.4Z" />
  </svg>
);

const VerifiedTargetsCard = ({ targets }: { targets: VerifiedTargets }) => (
  <div className="mb-2 p-3 bg-white border border-[#E9E9EB] rounded-xl text-[11.5px] text-[#131316]">
    <div className="flex items-center gap-1.5 font-black text-[11px] mb-1.5">
      <span className="w-1.5 h-1.5 rounded-full bg-[#F0531B]" />
      أرقامك المعتمدة
    </div>
    <div className="grid grid-cols-2 gap-1.5 text-[#6B6B74]">
      <div>
        <span>بروتين: </span>
        <strong className="text-[#131316]">{targets.protein_g} جم</strong>
      </div>
      <div>
        <span>سعرات: </span>
        <strong className="text-[#131316]">{targets.target_calories}</strong>
      </div>
      <div className="col-span-2">
        <span>السبليت: </span>
        <strong className="text-[#131316]">{targets.workout_split}</strong>
      </div>
    </div>
  </div>
);

interface ChatWidgetProps {
  userGender?: string;
  coachGender?: string;
  subscriptionTier?: string;
  messagesSentToday?: number;
  dailyLimit?: number;
}

export default function ChatWidget({
  userGender = 'male',
  // coachGender stays on the props so a caller can keep passing it, but the
  // avatar is the app's mark now, so nothing reads it.
  subscriptionTier = 'free',
  messagesSentToday = 0,
  dailyLimit = 5,
}: ChatWidgetProps) {
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);
  const abortControllerRef = useRef<AbortController | null>(null);

  const isUnlimited = subscriptionTier === 'pro' || subscriptionTier === 'vip_coach';
  const effectiveLimit = isUnlimited ? Infinity : (dailyLimit || 5);
  const [quotaUsed, setQuotaUsed] = useState(messagesSentToday || 0);
  const [quotaLocked, setQuotaLocked] = useState(false);

  useEffect(() => {
    // Deferred: this only mirrors a prop, and updating during the effect body
    // would render the widget twice for nothing.
    queueMicrotask(() => setQuotaUsed(messagesSentToday || 0));
  }, [messagesSentToday]);

  const isQuotaExceeded = !isUnlimited && (quotaUsed >= effectiveLimit || quotaLocked);
  const remainingQuota = isUnlimited ? null : Math.max(0, effectiveLimit - quotaUsed);

  useEffect(() => {
    if (scrollRef.current) scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
  }, [messages]);

  const stopStreaming = () => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
      abortControllerRef.current = null;
    }
    setIsLoading(false);
  };

  const sendMessage = async (presetText?: string) => {
    const textToSend = presetText || input;
    if (!textToSend.trim() || isLoading) return;

    if (isQuotaExceeded) {
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: `وصلت لحد رسايل النهاردة (${effectiveLimit}/${effectiveLimit}). الكوتة بتتجدد تلقائياً كل 24 ساعة، أو ترقّي لباقة أبيكس برو وتكلم الكوتش بلا حدود.`,
        },
      ]);
      return;
    }

    const userMessage: ChatMessage = { role: 'user', content: textToSend };
    const historyPayload = messages.map((m) => ({ role: m.role, content: m.content }));
    const newMessages = [...messages, userMessage];
    setMessages(newMessages);
    if (!presetText) setInput('');
    setIsLoading(true);

    const controller = new AbortController();
    abortControllerRef.current = controller;

    // Create draft assistant message slot
    const assistantIndex = newMessages.length;
    setMessages([...newMessages, { role: 'assistant', content: '' }]);

    try {
      const res = await fetch('/api/chat/stream', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: textToSend, history: historyPayload }),
        signal: controller.signal,
      });

      if (!res.ok || !res.body) {
        if (res.status === 403) {
          const errData = await res.json().catch(() => null);
          const detailMsg =
            errData?.detail ||
            'انتهت كوتة الرسائل اليومية المجانية. بتتجدد تلقائياً كل 24 ساعة.';
          setQuotaLocked(true);
          setQuotaUsed(effectiveLimit);
          setMessages((prev) => {
            const copy = [...prev];
            if (copy[assistantIndex]) {
              copy[assistantIndex] = {
                role: 'assistant',
                content: detailMsg,
              };
            }
            return copy;
          });
          return;
        }
        throw new Error('Streaming connection failed');
      }

      if (!isUnlimited) {
        setQuotaUsed((prev) => prev + 1);
      }

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n\n');
        buffer = lines.pop() || '';

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            try {
              const payload = JSON.parse(line.slice(6).trim());

              if (payload.event === 'targets') {
                // Event 1: Verified Targets FIRST
                setMessages((prev) => {
                  const copy = [...prev];
                  if (copy[assistantIndex]) {
                    copy[assistantIndex] = { ...copy[assistantIndex], targets: payload.data };
                  }
                  return copy;
                });
              } else if (payload.event === 'chunk') {
                // Token stream chunk
                setMessages((prev) => {
                  const copy = [...prev];
                  if (copy[assistantIndex]) {
                    copy[assistantIndex] = {
                      ...copy[assistantIndex],
                      content: copy[assistantIndex].content + payload.content,
                    };
                  }
                  return copy;
                });
              } else if (payload.event === 'error') {
                // Upstream provider failure: never render it as coach prose
                setMessages((prev) => {
                  const copy = [...prev];
                  if (copy[assistantIndex]) {
                    copy[assistantIndex] = {
                      ...copy[assistantIndex],
                      content:
                        payload.message || 'مش قادرين نوصل للكوتش الذكي دلوقتي. جرّب تاني بعد شوية.',
                    };
                  }
                  return copy;
                });
              } else if (payload.event === 'flag') {
                // Validator flag (only flags, never rewrites text)
                if (payload.mismatch) {
                  setMessages((prev) => {
                    const copy = [...prev];
                    if (copy[assistantIndex]) {
                      copy[assistantIndex] = {
                        ...copy[assistantIndex],
                        flagMismatch: true,
                        flagMessage: payload.message,
                      };
                    }
                    return copy;
                  });
                }
              }
            } catch {
              // A malformed SSE frame is skipped; the stream keeps going.
            }
          }
        }
      }
    } catch (e) {
      if (e instanceof Error && e.name === 'AbortError') {
        // The person stopped the reply; nothing to report.
      } else {
        setMessages((prev) => {
          const copy = [...prev];
          if (copy[assistantIndex]) {
            copy[assistantIndex] = {
              ...copy[assistantIndex],
              content: copy[assistantIndex].content || 'عذراً، انقطع الاتصال بالكوتش. جرّب تاني.',
            };
          }
          return copy;
        });
      }
    } finally {
      setIsLoading(false);
      abortControllerRef.current = null;
    }
  };

  // The assistant is the app, not a person: the mark stands in for it. A stock
  // portrait of a real face reads as "a human coach is typing", which is not
  // who answers.
  const coachMark = '/brand/icon-512.png';

  const quickPrompts = [
    'إيه أحسن بديل لتمرينة البنش برس لو الجهاز مشغول؟',
    'إزاي أحسب احتياجي اليومي من البروتين بدقة؟',
    'إزاي أزود أوزاني بأمان بدون إصابات؟',
    'حاسس بإرهاق، أتمرن النهاردة ولا آخد راحة؟',
  ].map((prompt) => forGender(prompt, userGender));

  return (
    <div
      id="apex-coach-chat-widget"
      className="fixed z-[9999]"
      style={{
        position: 'fixed',
        bottom: '24px',
        right: '24px',
        left: 'auto',
        top: 'auto',
        zIndex: 9999,
      }}
    >
      {/* Floating launcher */}
      <button
        type="button"
        onClick={() => setIsOpen(true)}
        className={`group relative w-14 h-14 sm:w-16 sm:h-16 rounded-full bg-white border-2 border-[#F0531B]/70 hover:border-[#F0531B] shadow-[0_10px_30px_rgba(19,19,22,0.18)] hover:shadow-[0_12px_34px_rgba(240,83,27,0.28)] flex items-center justify-center transition-all duration-200 hover:scale-105 active:scale-95 cursor-pointer ${
          isOpen ? 'hidden' : 'flex'
        }`}
        aria-label="افتح المحادثة"
      >
        <div className="relative w-full h-full rounded-full overflow-hidden">
          <Image
            src={coachMark}
            alt=""
            fill
            className="object-cover group-hover:scale-110 transition-transform duration-300"
            priority
          />
        </div>

        <span className="absolute bottom-0 right-0 w-3.5 h-3.5 bg-[#F0531B] border-2 border-white rounded-full" />

        {isQuotaExceeded && (
          <span className="absolute -top-1 -left-1 text-[9px] font-black px-1.5 py-0.5 rounded-full shadow-sm bg-[#131316] text-white">
            0/5
          </span>
        )}

        <div className="absolute right-full mr-3 top-1/2 -translate-y-1/2 bg-white border border-[#E9E9EB] px-3 py-1.5 rounded-xl shadow-xl whitespace-nowrap opacity-0 group-hover:opacity-100 pointer-events-none transition-all duration-200 hidden sm:block">
          <div className="flex items-center gap-1.5 leading-none">
            <span className="w-1.5 h-1.5 rounded-full bg-[#F0531B]" />
            <span className="text-[11.5px] font-black text-[#131316]">متصل</span>
          </div>
          <span className="text-[10px] text-[#6B6B74] block mt-1">
            {isQuotaExceeded ? 'انتهت كوتة الرسائل النهاردة' : 'اضغط للتحدث مع الكوتش'}
          </span>
        </div>
      </button>

      {/* Chat panel */}
      <div
        className={`w-[92vw] sm:w-96 bg-white border border-[#E9E9EB] rounded-3xl shadow-2xl flex flex-col h-[520px] transition-all duration-300 ease-in-out origin-bottom-right overflow-hidden ${
          isOpen ? 'scale-100 opacity-100' : 'scale-0 opacity-0 pointer-events-none'
        }`}
        style={{ position: 'absolute', bottom: '0', right: '0' }}
      >
        {/* Header */}
        <div className="p-3.5 border-b border-[#E9E9EB] flex justify-between items-center gap-2 bg-white">
          <div className="flex items-center gap-2.5 min-w-0">
            <div className="relative w-10 h-10 rounded-full overflow-hidden border-2 border-[#F0531B]/50 shrink-0">
              <Image src={coachMark} alt="" fill className="object-cover" />
            </div>
            <div className="min-w-0">
              <div className="flex items-center gap-2">
                <span className="inline-flex items-center gap-1 text-[10px] text-[#6B6B74]">
                  <span className="w-1.5 h-1.5 rounded-full bg-[#F0531B]" />
                  متصل دلوقتي
                </span>
                {isUnlimited ? (
                  <span className="text-[9px] font-bold text-[#131316] bg-[#F4F4F5] px-1.5 py-0.5 rounded-full whitespace-nowrap">
                    {Number.isFinite(effectiveLimit) ? `حتى ${effectiveLimit} رسالة في اليوم` : 'من غير حد يومي'}
                  </span>
                ) : (
                  <span
                    className={`text-[9px] font-bold px-1.5 py-0.5 rounded-full whitespace-nowrap ${
                      remainingQuota === 0 ? 'bg-[#131316] text-white' : 'bg-[#F4F4F5] text-[#6B6B74]'
                    }`}
                  >
                    فاضل {remainingQuota} من {effectiveLimit === Infinity ? 5 : effectiveLimit} رسالة النهاردة
                  </span>
                )}
              </div>
            </div>
          </div>
          <button
            type="button"
            onClick={() => setIsOpen(false)}
            className="w-8 h-8 rounded-full bg-[#F4F4F5] hover:bg-[#E9E9EB] text-[#6B6B74] hover:text-[#131316] flex items-center justify-center transition-colors shrink-0"
            aria-label="إغلاق المحادثة"
          >
            <CloseIcon />
          </button>
        </div>

        {/* Messages */}
        <div className="flex-1 overflow-y-auto p-3.5 space-y-3 custom-scrollbar bg-white" ref={scrollRef}>
          {messages.length === 0 && (
            <div className="space-y-3">
              <div className="p-3.5 rounded-2xl border border-[#F0531B]/20 bg-[#FFF0E9]">
                <p className="font-black text-[13px] text-[#131316] mb-1.5">
                  {userGender === 'female' ? 'أهلاً بيكي يا بطلة' : 'أهلاً بيك يا وحش'}
                </p>
                <p className="text-[11.5px] text-[#4B4B54] leading-relaxed">
                  {userGender === 'female'
                    ? 'أنا معاكي خطوة بخطوة؛ اسأليني في أي وقت عن تكنيك التمارين، بدائل الأجهزة، أو تعديل السعرات والماكروز بدقة.'
                    : 'أنا معاك خطوة بخطوة؛ اسألني عن التكنيك الصح، أوزان التمارين، بدائل الأجهزة بالدمبل، أو تظبيط الماكروز والبروتين.'}
                </p>
              </div>

              <div className="space-y-1.5 pt-1">
                <p className="text-[10.5px] font-bold text-[#6B6B74]">اسأل بسرعة</p>
                <div className="flex flex-col gap-1.5">
                  {quickPrompts.map((prompt, idx) => (
                    <button
                      key={idx}
                      type="button"
                      onClick={() => sendMessage(prompt)}
                      className="text-right text-[11.5px] bg-[#F4F4F5] hover:bg-white text-[#4B4B54] hover:text-[#131316] p-2.5 rounded-xl border border-transparent hover:border-[#E9E9EB] transition-colors flex items-center justify-between gap-2 group"
                    >
                      <span className="truncate">{prompt}</span>
                      <span className="text-[#F0531B] shrink-0 group-hover:translate-x-[-2px] transition-transform">
                        <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round">
                          <path d="m14 6-6 6 6 6" />
                        </svg>
                      </span>
                    </button>
                  ))}
                </div>
              </div>
            </div>
          )}

          {messages.map((m, i) => (
            <div
              key={i}
              className={`p-3 rounded-2xl text-[12px] sm:text-[12.5px] max-w-[88%] leading-relaxed ${
                m.role === 'user'
                  ? 'bg-[#F0531B] text-white mr-auto'
                  : 'bg-[#F4F4F5] border border-[#E9E9EB] text-[#131316] ml-auto'
              }`}
            >
              {m.targets && <VerifiedTargetsCard targets={m.targets} />}
              <div className="whitespace-pre-line">{m.role === 'assistant' ? hideAssistantName(m.content) : m.content}</div>
              {m.flagMismatch && (
                <div className="mt-2 text-[11px] text-[#131316] bg-[#FFF0E9] border border-[#F0531B]/20 p-2 rounded-lg">
                  تنبيه: {m.flagMessage}
                </div>
              )}
            </div>
          ))}

          {isLoading && (
            <div className="flex items-center justify-between gap-2 text-[11.5px] text-[#131316] bg-[#F4F4F5] p-2.5 rounded-xl border border-[#E9E9EB]">
              <div className="flex items-center gap-2">
                <span className="w-1.5 h-1.5 rounded-full bg-[#F0531B] animate-ping" />
                <span>الكوتش بيكتب...</span>
              </div>
              <button
                type="button"
                onClick={stopStreaming}
                className="font-bold text-[11px] bg-white text-[#131316] border border-[#E9E9EB] hover:border-[#131316] px-2.5 py-1 rounded-lg transition-colors"
              >
                إيقاف
              </button>
            </div>
          )}
        </div>

        {/* Input or quota lockout */}
        {isQuotaExceeded ? (
          <div className="p-3.5 border-t border-[#E9E9EB] bg-white flex flex-col gap-2">
            <p className="text-[11.5px] text-[#131316] leading-relaxed">
              انتهت الكوتة المجانية النهاردة ({effectiveLimit}/{effectiveLimit}). بتتجدد تلقائياً كل 24 ساعة.
            </p>
            <button
              type="button"
              onClick={() => {
                setIsOpen(false);
                window.dispatchEvent(new CustomEvent('open-pricing-modal'));
              }}
              className="w-full py-2.5 bg-[#F0531B] hover:bg-[#d94815] text-white font-black text-[12px] rounded-xl transition-colors"
            >
              ترقية لباقة أبيكس برو
            </button>
          </div>
        ) : (
          <div className="p-3 border-t border-[#E9E9EB] flex gap-2 bg-white">
            <input
              className="flex-1 min-w-0 bg-[#F4F4F5] text-[#131316] px-3.5 py-2.5 rounded-xl text-[12px] sm:text-[12.5px] outline-none border border-[#E9E9EB] focus:border-[#F0531B] transition-colors disabled:opacity-50"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && sendMessage()}
              placeholder="اسأل الكوتش عن تمرينك أو أكلك..."
              disabled={isLoading}
            />
            <button
              type="button"
              onClick={() => sendMessage()}
              className="bg-[#F0531B] hover:bg-[#d94815] text-white px-3.5 py-2.5 rounded-xl text-[12px] font-bold disabled:opacity-40 transition-colors flex items-center gap-1.5 shrink-0"
              disabled={isLoading || !input.trim()}
            >
              <span>إرسال</span>
              <SendIcon />
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
