import React, { Suspense, useEffect, useState } from 'react';
import { Routes, Route, Link, NavLink, useNavigate } from 'react-router-dom';
import { useAuth } from './context/AuthContext';

const Home = React.lazy(() => import('./pages/Home'));
const Campaigns = React.lazy(() => import('./pages/Campaigns'));
const CampaignDetail = React.lazy(() => import('./pages/CampaignDetail'));
const Winners = React.lazy(() => import('./pages/Winners'));
const Login = React.lazy(() => import('./pages/Login'));
const Register = React.lazy(() => import('./pages/Register'));
const MyTickets = React.lazy(() => import('./pages/MyTickets'));
const Profile = React.lazy(() => import('./pages/Profile'));
const AdminDashboard = React.lazy(() => import('./pages/admin/AdminDashboard'));

function Navbar() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [dark, setDark] = useState(localStorage.getItem('theme') === 'dark');
  const [open, setOpen] = useState(false);
  useEffect(() => {
    document.documentElement.classList.toggle('dark', dark);
    localStorage.setItem('theme', dark ? 'dark' : 'light');
  }, [dark]);
  const navLink = ({ isActive }) => `px-3 py-2 rounded-lg text-sm font-medium ${isActive ? 'bg-brand-600 text-white' : 'text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800'}`;
  return (
    <header className="sticky top-0 z-40 border-b border-slate-200/70 dark:border-slate-800 bg-white/90 dark:bg-slate-950/90 backdrop-blur">
      <div className="max-w-7xl mx-auto px-4 py-3 flex items-center justify-between gap-4">
        <Link to="/" className="flex items-center gap-2">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-brand-600 to-indigo-400 text-white grid place-items-center font-black shadow-glow">TL</div>
          <div>
            <div className="font-extrabold text-lg leading-tight tracking-tight">TAGIE <span className="text-brand-600">LUCK</span></div>
            <div className="text-[11px] text-slate-500 -mt-0.5">Transparent prize campaigns</div>
          </div>
        </Link>
        <button className="md:hidden btn-outline px-3 py-2" onClick={() => setOpen(v => !v)}>Menu</button>
        <nav className={`md:flex items-center gap-2 ${open ? 'flex flex-col absolute top-full left-0 right-0 bg-white dark:bg-slate-950 p-4 border-b border-slate-200 dark:border-slate-800' : 'hidden md:flex'}`}>
          <NavLink to="/" className={navLink} end onClick={() => setOpen(false)}>Home</NavLink>
          <NavLink to="/campaigns" className={navLink} onClick={() => setOpen(false)}>Campaigns</NavLink>
          <NavLink to="/winners" className={navLink} onClick={() => setOpen(false)}>Winners</NavLink>
          {user && <NavLink to="/my-tickets" className={navLink} onClick={() => setOpen(false)}>My Tickets</NavLink>}
          {user?.is_staff && <NavLink to="/admin" className={navLink} onClick={() => setOpen(false)}>Admin</NavLink>}
        </nav>
        <div className="hidden md:flex items-center gap-2">
          <button className="btn-outline px-3 py-2" onClick={() => setDark(d => !d)} aria-label="Toggle theme">{dark ? '☀️ Light' : '🌙 Dark'}</button>
          {!user ? (
            <>
              <Link to="/login" className="btn-outline">Login</Link>
              <Link to="/register" className="btn-primary">Sign Up</Link>
            </>
          ) : (
            <>
              <Link to="/profile" className="btn-outline">{user.username}</Link>
              <button className="btn-primary" onClick={async () => { await logout(); navigate('/'); }}>Logout</button>
            </>
          )}
        </div>
      </div>
      {open && (
        <div className="md:hidden px-4 pb-4 flex gap-2 flex-wrap">
          <button className="btn-outline px-3 py-2" onClick={() => setDark(d => !d)}>{dark ? '☀️ Light' : '🌙 Dark'}</button>
          {!user ? (<><Link to="/login" className="btn-outline" onClick={()=>setOpen(false)}>Login</Link><Link to="/register" className="btn-primary" onClick={()=>setOpen(false)}>Sign Up</Link></>) :
          (<><Link to="/profile" className="btn-outline" onClick={()=>setOpen(false)}>Profile</Link><button className="btn-primary" onClick={async()=>{await logout(); navigate('/'); setOpen(false);}}>Logout</button></>)}
        </div>
      )}
    </header>
  );
}

function Footer() {
  return (
    <footer className="border-t border-slate-200 dark:border-slate-800 mt-16">
      <div className="max-w-7xl mx-auto px-4 py-10 grid md:grid-cols-4 gap-8 text-sm">
        <div>
          <div className="font-extrabold text-xl mb-2">TAGIE <span className="text-brand-600">LUCK</span></div>
          <p className="text-slate-600 dark:text-slate-400">A transparent, secure prize-campaign platform. Paid random campaigns are disabled until legal authorization is verified.</p>
        </div>
        <div>
          <div className="font-semibold mb-2">Platform</div>
          <ul className="space-y-2 text-slate-600 dark:text-slate-400">
            <li><Link to="/campaigns">Browse campaigns</Link></li>
            <li><Link to="/winners">Winners</Link></li>
            <li><a href="#how-it-works">How it works</a></li>
          </ul>
        </div>
        <div>
          <div className="font-semibold mb-2">Trust & Legal</div>
          <ul className="space-y-2 text-slate-600 dark:text-slate-400">
            <li>Terms & Conditions</li>
            <li>Privacy Policy</li>
            <li>Responsible Participation (18+)</li>
            <li>Refund & Cancellation Policy</li>
          </ul>
        </div>
        <div>
          <div className="font-semibold mb-2">Support</div>
          <p className="text-slate-600 dark:text-slate-400">Need help? Contact support from your account.</p>
          <p className="mt-3 text-slate-500">Verified payments and transparent prize campaigns.</p>
        </div>
      </div>
      <div className="text-center text-xs text-slate-500 pb-8">© {new Date().getFullYear()} TAGIE LUCK. All rights reserved.</div>
    </footer>
  );
}

function PageLoader() {
  return (
    <div className="flex min-h-[50vh] items-center justify-center gap-3 text-slate-500" role="status">
      <span className="h-6 w-6 animate-spin rounded-full border-2 border-slate-300 border-t-brand-600 dark:border-slate-700" />
      <span className="text-sm">Loading...</span>
    </div>
  );
}

export default function App() {
  return (
    <div className="min-h-screen flex flex-col">
      <Navbar />
      <main className="flex-1">
        <Suspense fallback={<PageLoader />}>
          <Routes>
            <Route path="/" element={<Home />} />
            <Route path="/campaigns" element={<Campaigns />} />
            <Route path="/campaigns/:slug" element={<CampaignDetail />} />
            <Route path="/winners" element={<Winners />} />
            <Route path="/login" element={<Login />} />
            <Route path="/register" element={<Register />} />
            <Route path="/my-tickets" element={<MyTickets />} />
            <Route path="/profile" element={<Profile />} />
            <Route path="/admin" element={<AdminDashboard />} />
          </Routes>
        </Suspense>
      </main>
      <Footer />
    </div>
  );
}
