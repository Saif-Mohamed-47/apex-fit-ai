import { redirect } from 'next/navigation';

// The queue now lives in one admin page with the rest of the console.
export default function AdminActivationsRedirect() {
  redirect('/admin');
}
