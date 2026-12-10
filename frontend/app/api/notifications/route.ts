import { NextResponse } from 'next/server';
import { authenticatedFetch } from '@/lib/api';

export async function GET() {
  const res = await authenticatedFetch('/notifications/');
  if (!res.ok) return NextResponse.json({ error: 'Failed to load' }, { status: res.status });
  const data = await res.json();

  // TODO(backend): drop this fallback once the API sends `unread_count` on the list and
  // `read_at` on each message. Until then a message with no `read_at` counts as unread.
  const unreadCount =
    typeof data?.unread_count === 'number'
      ? data.unread_count
      : Array.isArray(data?.messages)
        ? data.messages.filter((message: { read_at?: string | null }) => !message.read_at).length
        : 0;

  return NextResponse.json({ ...data, unread_count: unreadCount });
}
