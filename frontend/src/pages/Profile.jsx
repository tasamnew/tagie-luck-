import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import api from '../api/client';
import { useAuth } from '../context/AuthContext';

export default function Profile() {
  const { user, refreshUser } = useAuth();
  const [form, setForm] = useState(null);
  const [msg, setMsg] = useState('');
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (user) setForm({
      first_name: user.first_name || '', last_name: user.last_name || '',
      display_name: user.display_name || '', phone_number: user.phone_number || '',
      notify_email: !!user.notify_email, notify_sms: !!user.notify_sms,
      notify_campaign_updates: !!user.notify_campaign_updates, notify_winner_announcements: !!user.notify_winner_announcements,
      profile: { full_name: user.profile?.full_name || '', city: user.profile?.city || '', country: user.profile?.country || 'Ethiopia', bio: user.profile?.bio || '' }
    });
  }, [user]);

  if (!user) return <div className="max-w-4xl mx-auto px-4 py-10">Please <Link to="/login" className="text-brand-600">login</Link>.</div>;
  if (!form) return null;
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.type === 'checkbox' ? e.target.checked : e.target.value });
  const setP = (k) => (e) => setForm({ ...form, profile: { ...form.profile, [k]: e.target.value } });

  const save = async (e) => {
    e.preventDefault(); setBusy(true); setMsg('');
    try { await api.patch('/auth/me/', form); await refreshUser(); setMsg('Profile updated.'); }
    catch (err) { setMsg(err.response?.data?.detail || 'Update failed.'); }
    finally { setBusy(false); }
  };

  return (
    <div className="max-w-4xl mx-auto px-4 py-10">
      <h1 className="text-4xl font-extrabold mb-2">My Profile</h1>
      <p className="text-slate-600 dark:text-slate-400 mb-8">Manage your account and notification preferences.</p>
      {msg && <div className="mb-4 p-3 rounded-lg bg-slate-100 dark:bg-slate-800 text-sm">{msg}</div>}
      <div className="grid md:grid-cols-3 gap-6">
        <div className="card p-6">
          <div className="w-16 h-16 rounded-2xl bg-brand-100 dark:bg-brand-900/40 text-brand-700 dark:text-brand-300 grid place-items-center text-2xl font-bold mb-4">{user.username?.[0]?.toUpperCase()}</div>
          <div className="font-bold text-lg">{user.display_name || user.username}</div>
          <div className="text-sm text-slate-500">{user.email}</div>
          <div className="text-sm text-slate-500 mt-2">Joined: {new Date(user.date_joined).toLocaleDateString()}</div>
          <div className="mt-4 space-y-2 text-sm">
            <div>Email verified: {user.is_email_verified ? '✅' : '⏳'}</div>
            <div>Phone: {user.phone_number || '-'}</div>
            <div>Roles: {(user.roles || []).join(', ') || 'user'}</div>
          </div>
        </div>
        <form onSubmit={save} className="card p-6 md:col-span-2 space-y-4">
          <div className="grid sm:grid-cols-2 gap-4">
            <div><label className="block text-sm font-medium mb-1">First name</label><input className="w-full px-4 py-3 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900" value={form.first_name} onChange={set('first_name')} /></div>
            <div><label className="block text-sm font-medium mb-1">Last name</label><input className="w-full px-4 py-3 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900" value={form.last_name} onChange={set('last_name')} /></div>
          </div>
          <div className="grid sm:grid-cols-2 gap-4">
            <div><label className="block text-sm font-medium mb-1">Display name (public-safe)</label><input className="w-full px-4 py-3 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900" value={form.display_name} onChange={set('display_name')} /></div>
            <div><label className="block text-sm font-medium mb-1">Phone</label><input className="w-full px-4 py-3 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900" value={form.phone_number} onChange={set('phone_number')} /></div>
          </div>
          <div className="grid sm:grid-cols-2 gap-4">
            <div><label className="block text-sm font-medium mb-1">City</label><input className="w-full px-4 py-3 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900" value={form.profile.city} onChange={setP('city')} /></div>
            <div><label className="block text-sm font-medium mb-1">Country</label><input className="w-full px-4 py-3 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900" value={form.profile.country} onChange={setP('country')} /></div>
          </div>
          <div className="space-y-2 pt-2">
            <div className="font-semibold">Notification preferences</div>
            <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={form.notify_email} onChange={set('notify_email')} /> Email notifications</label>
            <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={form.notify_sms} onChange={set('notify_sms')} /> SMS notifications</label>
            <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={form.notify_campaign_updates} onChange={set('notify_campaign_updates')} /> Campaign updates</label>
            <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={form.notify_winner_announcements} onChange={set('notify_winner_announcements')} /> Winner announcements</label>
          </div>
          <button disabled={busy} className="btn-primary">{busy ? 'Saving...' : 'Save Profile'}</button>
        </form>
      </div>
    </div>
  );
}
