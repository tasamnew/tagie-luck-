import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import api, { API_BASE_URL } from '../api/client';
import { useAuth } from '../context/AuthContext';

export default function MyTickets() {
  const { user } = useAuth();
  const [tickets, setTickets] = useState([]);
  const [payments, setPayments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [claimBusy, setClaimBusy] = useState(null);
  const [claimMsg, setClaimMsg] = useState('');

  useEffect(() => {
    if (!user) return;
    Promise.all([
      api.get('/tickets/mine/').then(r => r.data.results || r.data || []).catch(() => []),
      api.get('/payments/mine/').then(r => r.data.results || r.data || []).catch(() => []),
    ]).then(([t, p]) => { setTickets(t); setPayments(p); }).finally(() => setLoading(false));
  }, [user]);

  const claimPrize = async (t) => {
    setClaimBusy(t.id);
    setClaimMsg('');
    try {
      await api.post(`/draws/claims/${t.winner_record_id}/claim/`);
      const r = await api.get('/tickets/mine/');
      setTickets(r.data.results || r.data || []);
      setClaimMsg('Prize claim recorded. The admin will hand over your prize.');
    } catch (e) {
      setClaimMsg(e.response?.data?.detail || 'Could not record your prize claim.');
    } finally {
      setClaimBusy(null);
    }
  };

  if (!user) return <div className="max-w-5xl mx-auto px-4 py-10">Please <Link to="/login" className="text-brand-600">login</Link> to view your tickets.</div>;

  return (
    <div className="max-w-6xl mx-auto px-4 py-10 space-y-10">
      <div>
        <h1 className="text-4xl font-extrabold mb-2">My Tickets</h1>
        <p className="text-slate-600 dark:text-slate-400">Your purchased tickets and their draw status.</p>
      </div>

      {claimMsg && <div className="p-4 rounded-xl bg-slate-100 dark:bg-slate-800 text-sm">{claimMsg}</div>}

      {loading ? <div className="text-slate-500">Loading...</div> : (
        <>
          <div className="card overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-slate-50 dark:bg-slate-800/60 text-left">
                <tr>
                  <th className="p-4">Ticket #</th>
                  <th className="p-4">Campaign</th>
                  <th className="p-4">Amount</th>
                  <th className="p-4">Ticket Status</th>
                  <th className="p-4">Draw</th>
                  <th className="p-4">Prize Claim</th>
                  <th className="p-4">Date</th>
                </tr>
              </thead>
              <tbody>
                {tickets.map(t => (
                  <tr key={t.id} className="border-t border-slate-200 dark:border-slate-800">
                    <td className="p-4 font-mono font-semibold">{t.ticket_number}</td>
                    <td className="p-4"><Link to={`/campaigns/${t.campaign_slug}`} className="text-brand-600 hover:underline">{t.campaign_title}</Link></td>
                    <td className="p-4">{t.price_amount} {t.currency}</td>
                    <td className="p-4"><span className={`px-2 py-1 rounded-full text-xs font-semibold ${t.status==='confirmed'?'bg-green-100 text-green-700':t.status==='reserved'?'bg-amber-100 text-amber-700':'bg-slate-100 text-slate-700'}`}>{t.status}</span></td>
                    <td className="p-4">{t.draw_status === 'won' ? <span className="font-semibold text-amber-600">🏆 Won</span> : (t.draw_status || '-')}</td>
                    <td className="p-4">
                      {t.draw_status === 'won' && t.winner_record_id ? (
                        <div className="space-y-1">
                          {t.winner_claimed_at ? (
                            <div className="text-green-700 font-semibold text-xs">✓ Claimed {new Date(t.winner_claimed_at).toLocaleDateString()}</div>
                          ) : (
                            <button className="btn-primary px-3 py-1.5 text-xs" disabled={claimBusy===t.id} onClick={() => claimPrize(t)}>
                              {claimBusy===t.id ? 'Claiming...' : 'Claim prize'}
                            </button>
                          )}
                          <div className="text-xs text-slate-500">
                            Admin: {t.winner_prize_given_at ? <span className="text-green-700 font-medium">Prize given</span> : 'Pending'}
                          </div>
                        </div>
                      ) : '-'}
                    </td>
                    <td className="p-4 text-slate-500">{new Date(t.created_at).toLocaleString()}</td>
                  </tr>
                ))}
                {tickets.length === 0 && <tr><td className="p-6 text-slate-500" colSpan={7}>No tickets yet. <Link to="/campaigns" className="text-brand-600">Browse campaigns</Link>.</td></tr>}
              </tbody>
            </table>
          </div>

          <div>
            <h2 className="text-2xl font-extrabold mb-2">Payment Requests</h2>
            <p className="text-slate-600 dark:text-slate-400 mb-4">Track your submitted payment proofs and approval status.</p>
            <div className="space-y-4">
              {payments.map(p => (
                <div key={p.id} className="card p-5">
                  <div className="flex flex-col md:flex-row md:items-start justify-between gap-3">
                    <div>
                      <div className="font-semibold">{p.campaign_title} <span className="text-slate-400 font-normal">({p.quantity} ticket{p.quantity>1?'s':''})</span></div>
                      <div className="text-sm text-slate-500 mt-1">Reference: <span className="font-mono">{p.transaction_reference}</span></div>
                      <div className="text-sm text-slate-500">Tx ref: {p.customer_transaction_reference || '-'} | Amount: {p.amount} {p.currency}</div>
                      <div className="text-sm text-slate-500">Method: {p.payment_method_name || p.provider} | {new Date(p.created_at).toLocaleString()}</div>
                      {p.review_note && <div className={`text-sm mt-2 ${p.status==='rejected'?'text-red-600':'text-slate-600 dark:text-slate-400'}`}>Admin note: {p.review_note}</div>}
                      {p.ticket_numbers?.length > 0 && <div className="text-sm mt-2 text-green-700">Tickets: <span className="font-mono">{p.ticket_numbers.join(', ')}</span></div>}
                    </div>
                    <div className="flex items-center gap-3">
                      {p.proof_image && <a className="text-sm text-brand-600 underline" href={p.proof_image.startsWith('http') ? p.proof_image : `${API_BASE_URL}${p.proof_image}`} target="_blank" rel="noreferrer">Receipt</a>}
                      <span className={`px-3 py-1 rounded-full text-xs font-semibold ${p.status==='approved'||p.status==='verified'?'bg-green-100 text-green-700':p.status==='pending'?'bg-amber-100 text-amber-700':p.status==='rejected'?'bg-red-100 text-red-700':'bg-slate-100 text-slate-700'}`}>{p.status}</span>
                    </div>
                  </div>
                  {p.status === 'rejected' && (
                    <div className="mt-3 text-sm text-slate-600 dark:text-slate-400">You can correct the issue and submit a new payment proof from the campaign page.</div>
                  )}
                </div>
              ))}
              {payments.length === 0 && <div className="card p-6 text-slate-500">No payment requests yet.</div>}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
