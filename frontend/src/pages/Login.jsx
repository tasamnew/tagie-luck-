import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

export default function Login() {
  const { login } = useAuth();
  const nav = useNavigate();
  const [form, setForm] = useState({ username: '', password: '' });
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true); setError('');
    try {
      await login(form.username, form.password);
      nav('/');
    } catch (err) {
      setError(err.response?.data?.detail || 'Login failed. Check your credentials.');
    } finally { setBusy(false); }
  };

  return (
    <div className="max-w-md mx-auto px-4 py-16">
      <div className="card p-8">
        <h1 className="text-3xl font-extrabold mb-2">Welcome back</h1>
        <p className="text-slate-600 dark:text-slate-400 mb-6">Log in to manage your tickets and campaigns.</p>
        {error && <div className="mb-4 p-3 rounded-lg bg-red-50 text-red-700 text-sm border border-red-200">{error}</div>}
        <form onSubmit={submit} className="space-y-4">
          <div>
            <label className="block text-sm font-medium mb-1">Username</label>
            <input className="w-full px-4 py-3 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900" value={form.username} onChange={e=>setForm({...form, username:e.target.value})} required />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">Password</label>
            <input type="password" className="w-full px-4 py-3 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900" value={form.password} onChange={e=>setForm({...form, password:e.target.value})} required />
          </div>
          <button disabled={busy} className="btn-primary w-full">{busy ? 'Logging in...' : 'Login'}</button>
        </form>
        <p className="text-sm text-slate-500 mt-4">No account? <Link to="/register" className="text-brand-600 font-medium">Create one</Link></p>
        <p className="text-xs text-slate-400 mt-4">Demo admin: <span className="font-mono">admin / AdminPass123!</span></p>
      </div>
    </div>
  );
}
