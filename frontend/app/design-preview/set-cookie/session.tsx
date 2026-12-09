'use client';

import { useEffect } from 'react';

export default function PreviewSession() {
  useEffect(() => {
    const to = new URLSearchParams(window.location.search).get('to') || '/dashboard';
    document.cookie = 'token=preview-token; path=/';
    document.cookie = 'refresh_token=preview-refresh; path=/';
    window.location.replace(to);
  }, []);

  return <div style={{ minHeight: '100vh', background: '#fff' }} />;
}
