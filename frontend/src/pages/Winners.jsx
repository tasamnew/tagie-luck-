import React, { useEffect, useState } from 'react';
import api from '../api/client';

export default function Winners() {
  const [winners, setWinners] = useState([]);
  const [loading, setLoading] = useState(true);
  useEffect(() => {
    api.get('/draws/public/winners/').then(r => setWinners(r.data.results || r.data || [])).finally(() => setLoading(false));
  }, []);
  return (
    <div className="max-w-7xl mx-auto px-4 py-10">
      <h1 className="text-4xl font-extrabold mb-2">Winners</h1>
      <p className="text-slate-600 dark:text-slate-400 mb-8">Published draw results. Personal information is protected — only privacy-safe display names are shown.</p>
      {loading ? <div className="text-slate-500">Loading...</div> : (
        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-5">
          {winners.map(w => (
            <div key={w.id} className="card p-6">
              <div className="flex items-center gap-4">
                <div className="w-14 h-14 rounded-2xl bg-amber-100 text-amber-700 grid place-items-center text-2xl">🏆</div>
                <div>
                  <div className="font-bold text-lg">{w.public_display_name}</div>
                  <div className="text-sm text-slate-500">{w.campaign_title}</div>
                </div>
              </div>
              <div className="mt-4 space-y-1 text-sm">
                <div><span className="text-slate-500">Prize:</span> <span className="font-medium">{w.product_name}</span></div>
                <div><span className="text-slate-500">Ticket:</span> <span className="font-mono font-medium">{w.ticket_number}</span></div>
                <div><span className="text-slate-500">Draw date:</span> <span className="font-medium">{new Date(w.selected_at).toLocaleString()}</span></div>
                <div><span className="text-slate-500">Winner claim:</span> <span className={`font-medium ${w.is_claimed ? 'text-green-700' : 'text-amber-600'}`}>{w.is_claimed ? `Claimed ${new Date(w.claimed_at).toLocaleDateString()}` : 'Not claimed yet'}</span></div>
                <div><span className="text-slate-500">Admin status:</span> <span className={`font-medium ${w.is_prize_given ? 'text-green-700' : 'text-amber-600'}`}>{w.is_prize_given ? `Prize given ${new Date(w.prize_given_at).toLocaleDateString()}` : 'Pending handover'}</span></div>
              </div>
            </div>
          ))}
          {winners.length === 0 && <div className="card p-8 text-slate-500 col-span-full">No published winners yet.</div>}
        </div>
      )}
    </div>
  );
}
