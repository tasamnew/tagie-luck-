import React, { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import api from '../api/client';
import { useAuth } from '../context/AuthContext';
import { formatDateTime, getCampaignAvailability } from '../utils/campaigns';

export default function CampaignDetail() {
  const { slug } = useParams();
  const { user } = useAuth();
  const [c, setC] = useState(null);
  const [methods, setMethods] = useState([]);
  const [loading, setLoading] = useState(true);
  const [msg, setMsg] = useState(null);
  const [busy, setBusy] = useState(false);
  const [drawResult, setDrawResult] = useState(null);
  const [reveal, setReveal] = useState(false);
  const [showPay, setShowPay] = useState(false);
  const [form, setForm] = useState({
    payment_method_id: '',
    quantity: 1,
    customer_transaction_reference: '',
    proof_image: null,
  });
  const [submitResult, setSubmitResult] = useState(null);

  useEffect(() => {
    let cancelled = false;

    const load = async () => {
      setLoading(true);
      setMsg(null);
      setDrawResult(null);
      setReveal(false);

      try {
        const { data } = await api.get(`/campaigns/${slug}/`);
        if (cancelled) return;
        setC(data);

        const m = await api
          .get(`/payments/methods/?campaign_id=${data.id}`)
          .catch(() => ({ data: [] }));
        if (cancelled) return;

        const mlist = m.data?.results || m.data || [];
        setMethods(mlist);
        setForm((f) => ({
          ...f,
          payment_method_id: f.payment_method_id || (mlist.length ? String(mlist[0].id) : ''),
        }));

        if (data.status === 'completed') {
          try {
            const r = await api.get(`/draws/public/result/${data.id}/`);
            if (!cancelled) setDrawResult(r.data);
          } catch (err) {
            if (err?.response?.status !== 404 && !cancelled) {
              console.error('Failed to load draw result:', err);
            }
          }
        }
      } catch (e) {
        if (!cancelled) {
          setC(null);
          setMsg({ type: 'error', text: 'Campaign not found.' });
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    };

    load();
    return () => {
      cancelled = true;
    };
  }, [slug]);

  const selectedMethod = methods.find(
    (m) => String(m.id) === String(form.payment_method_id)
  );
  const qty = Math.max(1, parseInt(form.quantity || 1, 10) || 1);
  const unitPrice = Number(c?.ticket_price) || 0;
  const total = Number((unitPrice * qty).toFixed(2));

  const submitProof = async (e) => {
    e.preventDefault();
    if (!user) {
      setMsg({ type: 'error', text: 'Please login to participate.' });
      return;
    }
    if (!form.payment_method_id) {
      setMsg({ type: 'error', text: 'Please select a payment method.' });
      return;
    }
    if (!form.customer_transaction_reference.trim()) {
      setMsg({ type: 'error', text: 'Transaction reference number is required.' });
      return;
    }
    if (!form.proof_image) {
      setMsg({ type: 'error', text: 'Please upload a payment screenshot.' });
      return;
    }

    setBusy(true);
    setMsg(null);
    try {
      const fd = new FormData();
      fd.append('campaign_id', c.id);
      fd.append('payment_method_id', form.payment_method_id);
      fd.append('quantity', String(qty));
      fd.append('customer_transaction_reference', form.customer_transaction_reference.trim());
      fd.append('proof_image', form.proof_image);

      const { data } = await api.post('/payments/submit-proof/', fd);
      setSubmitResult(data);
      setMsg({
        type: 'success',
        text: data.detail || 'Your payment is awaiting administrator approval.',
      });
      setShowPay(false);
      setForm((f) => ({
        ...f,
        quantity: 1,
        customer_transaction_reference: '',
        proof_image: null,
      }));
    } catch (e) {
      setMsg({
        type: 'error',
        text: e.response?.data?.detail || 'Could not submit payment proof.',
      });
    } finally {
      setBusy(false);
    }
  };

  if (loading) {
    return <div className="max-w-7xl mx-auto px-4 py-10 text-slate-500">Loading campaign...</div>;
  }
  if (!c) {
    return (
      <div className="max-w-7xl mx-auto px-4 py-10">
        {msg?.text || 'Campaign not found.'}{' '}
        <Link to="/campaigns" className="text-brand-600">Back</Link>
      </div>
    );
  }

  const p = c.product_detail || {};
  const img = p.images?.[0]?.image;
  const {
    isOpen,
    soldOut: isSoldOut,
    pastClose: isPastClose,
    beforeStart: isBeforeStart,
    statusOpen,
  } = getCampaignAvailability(c);

  return (
    <div className="max-w-7xl mx-auto px-4 py-10">
      <Link to="/campaigns" className="text-sm text-slate-500 hover:text-brand-600">
        ← Back to campaigns
      </Link>
      {msg && (
        <div
          className={`mt-4 p-4 rounded-xl ${
            msg.type === 'error'
              ? 'bg-red-50 text-red-700 border border-red-200'
              : 'bg-green-50 text-green-700 border border-green-200'
          }`}
        >
          {msg.text}
        </div>
      )}
      {submitResult && (
        <div className="mt-4 card p-5 border-green-200 bg-green-50 dark:bg-green-950/20">
          <div className="font-semibold text-green-800 dark:text-green-300">
            Payment request submitted
          </div>
          <div className="text-sm text-green-700 dark:text-green-400 mt-1">
            Your payment is awaiting administrator approval. No ticket is issued until approval.
          </div>
          <div className="mt-2 text-sm">
            Payment request reference:{' '}
            <span className="font-mono font-bold">{submitResult.payment_request_reference}</span>
          </div>
          <div className="mt-3">
            <Link to="/my-tickets" className="text-brand-600 text-sm font-medium">
              View my tickets & payment requests →
            </Link>
          </div>
        </div>
      )}
      <div className="grid lg:grid-cols-2 gap-8 mt-4">
        <div>
          <div className="card overflow-hidden">
            <div className="h-80 bg-slate-100 dark:bg-slate-800">
              {img ? (
                <img src={img} alt={p.name} className="w-full h-full object-cover" />
              ) : (
                <div className="w-full h-full grid place-items-center text-7xl">🎁</div>
              )}
            </div>
            {p.images?.length > 1 && (
              <div className="grid grid-cols-4 gap-2 p-3">
                {p.images.slice(0, 4).map((im) => (
                  <img
                    key={im.id}
                    src={im.image}
                    alt={im.alt_text}
                    className="h-20 w-full object-cover rounded-lg"
                  />
                ))}
              </div>
            )}
          </div>
          <div className="card p-6 mt-6">
            <h2 className="font-bold text-xl mb-3">Product Details</h2>
            <p className="text-slate-600 dark:text-slate-400 mb-4">
              {p.description || c.description}
            </p>
            <dl className="grid grid-cols-2 gap-3 text-sm">
              <div>
                <dt className="text-slate-500">Brand</dt>
                <dd className="font-medium">{p.brand || '-'}</dd>
              </div>
              <div>
                <dt className="text-slate-500">Model</dt>
                <dd className="font-medium">{p.model_name || '-'}</dd>
              </div>
              <div>
                <dt className="text-slate-500">Condition</dt>
                <dd className="font-medium capitalize">{p.condition || '-'}</dd>
              </div>
              <div>
                <dt className="text-slate-500">Retail value</dt>
                <dd className="font-medium">
                  {p.retail_value} {p.currency}
                </dd>
              </div>
            </dl>
            {p.specifications && Object.keys(p.specifications).length > 0 && (
              <div className="mt-4">
                <h3 className="font-semibold mb-2">Specifications</h3>
                <div className="grid grid-cols-2 gap-2 text-sm">
                  {Object.entries(p.specifications).map(([k, v]) => (
                    <div
                      key={k}
                      className="bg-slate-50 dark:bg-slate-800 rounded-lg px-3 py-2"
                    >
                      <span className="text-slate-500">{k}: </span>
                      <span className="font-medium">{String(v)}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>

        <div>
          <div className="card p-6">
            <div className="flex gap-2 mb-3 flex-wrap">
              <span className="px-2 py-1 rounded-full text-xs font-semibold bg-slate-100 dark:bg-slate-800">
                {c.status}
              </span>
              {c.is_demo && (
                <span className="px-2 py-1 rounded-full text-xs font-semibold bg-amber-100 text-amber-800">
                  DEMO CAMPAIGN
                </span>
              )}
              {c.legal_authorization_verified && (
                <span className="px-2 py-1 rounded-full text-xs font-semibold bg-green-100 text-green-800">
                  Authorization verified
                </span>
              )}
            </div>
            <h1 className="text-3xl font-extrabold mb-2">{c.title}</h1>
            <p className="text-slate-600 dark:text-slate-400 mb-6">{c.description}</p>

            <div className="grid grid-cols-2 gap-4 mb-6">
              <div className="bg-slate-50 dark:bg-slate-800 rounded-xl p-4">
                <div className="text-sm text-slate-500">Ticket price</div>
                <div className="text-2xl font-extrabold">
                  {c.ticket_price}{' '}
                  <span className="text-base font-semibold">{c.currency}</span>
                </div>
              </div>
              <div className="bg-slate-50 dark:bg-slate-800 rounded-xl p-4">
                <div className="text-sm text-slate-500">Remaining</div>
                <div className="text-2xl font-extrabold">
                  {c.remaining_tickets}{' '}
                  <span className="text-base font-semibold">/ {c.max_tickets}</span>
                </div>
              </div>
            </div>

            <div className="mb-2 flex justify-between text-sm">
              <span className="font-medium">Campaign progress</span>
              <span className="text-slate-500">
                {c.tickets_sold_count} sold ({c.progress_percent}%)
              </span>
            </div>
            <div className="w-full bg-slate-200 dark:bg-slate-800 rounded-full h-3 mb-6">
              <div
                className="bg-gradient-to-r from-brand-600 to-indigo-400 h-3 rounded-full transition-all"
                style={{ width: `${Math.min(c.progress_percent || 0, 100)}%` }}
              />
            </div>

            <div className="space-y-2 text-sm mb-6">
              <div className="flex justify-between">
                <span className="text-slate-500">Closes</span>
                <span className="font-medium">{formatDateTime(c.closes_at)}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Draw date</span>
                <span className="font-medium">{formatDateTime(c.draw_date)}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Draw trigger</span>
                <span className="font-medium">{c.draw_trigger}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Min age</span>
                <span className="font-medium">{c.min_age}+</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Max tickets/customer</span>
                <span className="font-medium">
                  {c.max_tickets_per_customer || 'No limit'}
                </span>
              </div>
            </div>

            {isOpen ? (
              <div>
                {!showPay ? (
                  <button
                    onClick={() => {
                      if (!user) {
                        setMsg({ type: 'error', text: 'Please login to participate.' });
                        return;
                      }
                      setShowPay(true);
                      setMsg(null);
                    }}
                    className="btn-primary w-full text-lg py-4"
                  >
                    Get Ticket
                  </button>
                ) : (
                  <form
                    onSubmit={submitProof}
                    className="space-y-4 border border-slate-200 dark:border-slate-800 rounded-xl p-4 bg-slate-50 dark:bg-slate-900/40"
                  >
                    <div className="font-semibold text-lg">Payment & Ticket Request</div>
                    <p className="text-xs text-slate-500">
                      Submit payment proof for administrator verification. A ticket is issued only after admin approval.
                    </p>

                    <div>
                      <label className="block text-sm font-medium mb-1">Payment method</label>
                      <select
                        className="w-full px-3 py-3 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
                        value={form.payment_method_id}
                        onChange={(e) => setForm({ ...form, payment_method_id: e.target.value })}
                        required
                      >
                        <option value="">Select payment method</option>
                        {methods.map((m) => (
                          <option key={m.id} value={m.id}>
                            {m.name} ({m.provider_type})
                          </option>
                        ))}
                      </select>
                      {methods.length === 0 && (
                        <p className="text-xs text-amber-700 mt-1">
                          No payment methods configured yet. Ask admin to add one.
                        </p>
                      )}
                    </div>

                    {selectedMethod && (
                      <div className="rounded-xl bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 p-4 text-sm">
                        <div className="font-semibold mb-2">Payment instructions</div>
                        <div className="grid sm:grid-cols-2 gap-2">
                          <div>
                            <span className="text-slate-500">Provider:</span>{' '}
                            <span className="font-medium">{selectedMethod.name}</span>
                          </div>
                          <div>
                            <span className="text-slate-500">Account holder:</span>{' '}
                            <span className="font-medium">{selectedMethod.account_holder_name}</span>
                          </div>
                          <div>
                            <span className="text-slate-500">Account/Phone:</span>{' '}
                            <span className="font-mono font-medium">
                              {selectedMethod.account_number}
                            </span>
                          </div>
                          <div>
                            <span className="text-slate-500">Amount to pay:</span>{' '}
                            <span className="font-bold text-brand-600">
                              {total} {c.currency}
                            </span>
                          </div>
                        </div>
                        {selectedMethod.instructions && (
                          <p className="mt-2 text-slate-600 dark:text-slate-400 whitespace-pre-line">
                            {selectedMethod.instructions}
                          </p>
                        )}
                      </div>
                    )}

                    <div className="grid sm:grid-cols-2 gap-4">
                      <div>
                        <label className="block text-sm font-medium mb-1">Number of tickets</label>
                        <input
                          type="number"
                          min={c.min_tickets_per_purchase || 1}
                          max={c.max_tickets_per_customer || c.remaining_tickets}
                          className="w-full px-3 py-3 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
                          value={form.quantity}
                          onChange={(e) => setForm({ ...form, quantity: e.target.value })}
                          required
                        />
                      </div>
                      <div>
                        <label className="block text-sm font-medium mb-1">
                          Transaction reference
                        </label>
                        <input
                          className="w-full px-3 py-3 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
                          value={form.customer_transaction_reference}
                          onChange={(e) =>
                            setForm({ ...form, customer_transaction_reference: e.target.value })
                          }
                          placeholder="e.g. TXN123..."
                          required
                        />
                      </div>
                    </div>

                    <div>
                      <label className="block text-sm font-medium mb-1">
                        Payment screenshot (receipt)
                      </label>
                      <input
                        type="file"
                        accept="image/*"
                        className="w-full text-sm"
                        onChange={(e) =>
                          setForm({ ...form, proof_image: e.target.files?.[0] || null })
                        }
                        required
                      />
                      <p className="text-xs text-slate-500 mt-1">
                        Upload a clear screenshot of your payment receipt. Admin will verify before issuing tickets.
                      </p>
                    </div>

                    <div className="flex gap-2">
                      <button type="submit" disabled={busy} className="btn-primary flex-1">
                        {busy
                          ? 'Submitting...'
                          : `Submit for Approval (${total} ${c.currency})`}
                      </button>
                      <button
                        type="button"
                        className="btn-outline"
                        onClick={() => setShowPay(false)}
                      >
                        Cancel
                      </button>
                    </div>
                  </form>
                )}
                <p className="text-xs text-slate-500 mt-3 text-center">
                  {c.is_demo
                    ? 'Demo campaign: use demo payment methods. Tickets are issued only after admin approval.'
                    : 'Tickets are issued only after administrator verifies your payment proof.'}
                </p>
              </div>
            ) : (
              <div className="p-4 rounded-xl bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 text-sm">
                This campaign is not currently accepting entries (status: {c.status}).
                {isSoldOut && ' All tickets have been sold.'}
                {!isSoldOut && isPastClose && ' The closing time has already passed.'}
                {!isSoldOut && isBeforeStart && ' Entries have not opened yet.'}
                {!isSoldOut && !isPastClose && !isBeforeStart && !statusOpen &&
                  ' This campaign is not active.'}
              </div>
            )}
          </div>

          <div className="card p-6 mt-6">
            <h2 className="font-bold text-lg mb-2">Terms & Eligibility</h2>
            <p className="text-sm text-slate-600 dark:text-slate-400 whitespace-pre-line">
              {c.terms_and_conditions ||
                'Standard TAGIE LUCK terms apply. Participants must meet eligibility requirements and local laws.'}
            </p>
            {c.eligibility_requirements && (
              <p className="text-sm text-slate-600 dark:text-slate-400 mt-3 whitespace-pre-line">
                <span className="font-semibold">Eligibility: </span>
                {c.eligibility_requirements}
              </p>
            )}
            {c.participation_instructions && (
              <p className="text-sm text-slate-600 dark:text-slate-400 mt-3 whitespace-pre-line">
                <span className="font-semibold">How to participate: </span>
                {c.participation_instructions}
              </p>
            )}
            {c.refund_policy && (
              <p className="text-sm text-slate-600 dark:text-slate-400 mt-3 whitespace-pre-line">
                <span className="font-semibold">Refund policy: </span>
                {c.refund_policy}
              </p>
            )}
          </div>

          {drawResult && (
            <div className="card p-6 mt-6 border-amber-200 dark:border-amber-800">
              <h2 className="font-bold text-xl mb-3">🏆 Draw Result (Published)</h2>
              {!reveal ? (
                <div className="text-center py-6">
                  <div className="text-5xl mb-4 animate-bounce">🎉</div>
                  <p className="text-slate-600 dark:text-slate-400 mb-4">
                    The winner was selected securely by the backend. Click to reveal the official result.
                  </p>
                  <button className="btn-primary" onClick={() => setReveal(true)}>
                    Reveal Winner
                  </button>
                </div>
              ) : (
                <div className="bg-amber-50 dark:bg-amber-950/30 rounded-xl p-5 text-center">
                  <div className="text-sm text-amber-700 dark:text-amber-300">
                    Winning Ticket
                  </div>
                  <div className="text-3xl font-mono font-extrabold tracking-widest my-2">
                    {drawResult.winning_ticket_number}
                  </div>
                  <div className="text-lg font-semibold">{drawResult.winner_public_name}</div>
                  <div className="text-sm text-slate-500 mt-2">
                    Drawn: {new Date(drawResult.selected_at).toLocaleString()}
                  </div>
                  <div className="text-xs text-slate-500 mt-2">
                    Eligible tickets: {drawResult.eligible_tickets_count} | Method:{' '}
                    {drawResult.selection_method}
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}