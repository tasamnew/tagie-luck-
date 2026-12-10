import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

export default function Register() {
  const { register } = useAuth();
  const nav = useNavigate();
  const [form, setForm] = useState({ username:'', email:'', phone_number:'', full_name:'', password:'', password_confirm:'' });
  const [error, setError] = useState('');
  const [ok, setOk] = useState('');
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true); setError(''); setOk('');
    try {
      await register(form);
      setOk('Account created. You can now log in. Check console/email for verification token in dev mode.');
      setTimeout(() => nav('/login'), 1200);
    } catch (err) {
      const d = err.response?.data;
      setError(typeof d === 'string' ? d : d?.detail || JSON.stringify(d) || 'Registration failed.');
    } finally { setBusy(false); }
  };

  return (
    <div className="max-w-lg mx-auto px-4 py-14">
      <div className="card p-8">
        <h1 className="text-3xl font-extrabold mb-2">Create your account</h1>
        <p className="text-slate-600 dark:text-slate-400 mb-6">Join TAGIE LUCK to participate in authorized prize campaigns.</p>
        {error && <div className="mb-4 p-3 rounded-lg bg-red-50 text-red-700 text-sm border border-red-200 whitespace-pre-wrap">{error}</div>}
        {ok && <div className="mb-4 p-3 rounded-lg bg-green-50 text-green-700 text-sm border border-green-200">{ok}</div>}
        <form onSubmit={submit} className="space-y-4">
          <div className="grid sm:grid-cols-2 gap-4">
            <div><label className="block text-sm font-medium mb-1">Full name</label><input className="w-full px-4 py-3 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900" value={form.full_name} onChange={set('full_name')} /></div>
            <div><label className="block text-sm font-medium mb-1">Username</label><input className="w-full px-4 py-3 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900" value={form.username} onChange={set('username')} required /></div>
          </div>
          <div><label className="block text-sm font-medium mb-1">Email</label><input type="email" className="w-full px-4 py-3 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900" value={form.email} onChange={set('email')} required /></div>
          <div><label className="block text-sm font-medium mb-1">Phone number</label><input className="w-full px-4 py-3 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900" value={form.phone_number} onChange={set('phone_number')} placeholder="+251..." /></div>
          <div className="grid sm:grid-cols-2 gap-4">
            <div><label className="block text-sm font-medium mb-1">Password</label><input type="password" className="w-full px-4 py-3 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900" value={form.password} onChange={set('password')} required minLength={8} /></div>
            <div><label className="block text-sm font-medium mb-1">Confirm password</label><input type="password" className="w-full px-4 py-3 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900" value={form.password_confirm} onChange={set('password_confirm')} required /></div>
          </div>
          <p className="text-xs text-slate-500">By registering you agree to the Terms, Privacy Policy, and confirm you meet eligibility/age requirements for real campaigns.</p>
          <button disabled={busy} className="btn-primary w-full">{busy ? 'Creating account...' : 'Create Account'}</button>
        </form>
        <p className="text-sm text-slate-500 mt-4">Already have an account? <Link to="/login" className="text-brand-600 font-medium">Login</Link></p>
      </div>
    </div>
  );
}
