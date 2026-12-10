import React, { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import api from '../api/client';
import { formatDate, unwrapList } from '../utils/campaigns';

export default function Campaigns() {
  const [campaigns, setCampaigns] = useState([]);
  const [categories, setCategories] = useState([]);
  const [q, setQ] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [params, setParams] = useSearchParams();
  const category = params.get('category') || '';

  useEffect(() => {
    let cancelled = false;

    api
      .get('/products/categories/')
      .then((r) => {
        if (cancelled) return;
        setCategories(list);
      })
      .catch(() => {
        // Campaign loading can continue if categories fail to load.
      });

    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);

    const p = new URLSearchParams();
    if (q.trim()) p.set('search', q.trim());
    if (category) p.set('product__category__slug', category);

    const queryString = p.toString();
    const url = queryString ? `/campaigns/?${queryString}` : '/campaigns/';

    api
      .get(url)
      .then((r) => {
        if (!cancelled) {
          setCampaigns(unwrapList(r.data));
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setCampaigns([]);
          setError(
            err.response?.data?.detail ||
              'Could not load campaigns. Make sure the Django backend is running.'
          );
        }
      })
      .finally(() => {
        if (!cancelled) {
          setLoading(false);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [q, category]);

  return (
    <div className="max-w-7xl mx-auto px-4 py-10">
      <div className="flex flex-col md:flex-row md:items-end justify-between gap-4 mb-8">
        <div>
          <h1 className="text-4xl font-extrabold">Prize Campaigns</h1>
          <p className="text-slate-600 dark:text-slate-400 mt-1">
            Browse active and upcoming prize campaigns. Demo campaigns are clearly labeled.
          </p>
        </div>
        <div className="flex gap-2 flex-wrap">
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Search campaigns..."
            className="px-4 py-3 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 w-full md:w-72"
          />
          <select
            value={category}
            onChange={(e) => {
              const n = new URLSearchParams(params);
              if (e.target.value) n.set('category', e.target.value);
              else n.delete('category');
              setParams(n);
            }}
            className="px-4 py-3 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
          >
            <option value="">All categories</option>
            {categories.map((c) => (
              <option key={c.id} value={c.slug}>
                {c.name}
              </option>
            ))}
          </select>
        </div>
      </div>

      {error && (
        <div className="mb-6 p-4 rounded-xl bg-red-50 text-red-700 border border-red-200">
          {error}
        </div>
      )}

      {loading ? (
        <div className="text-slate-500">Loading...</div>
      ) : (
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-6">
          {campaigns.map((c) => {
            const img = c.product_detail?.images?.[0]?.image;
            return (
              <Link
                to={`/campaigns/${c.slug}`}
                key={c.id}
                className="card overflow-hidden hover:shadow-lg transition"
              >
                <div className="h-52 bg-slate-100 dark:bg-slate-800 relative">
                  {img ? (
                    <img
                      src={img}
                      alt={c.title}
                      className="w-full h-full object-cover"
                    />
                  ) : (
                    <div className="w-full h-full grid place-items-center text-5xl">
                      🎁
                    </div>
                  )}
                  <div className="absolute top-3 left-3 flex gap-2">
                    <span className="px-2 py-1 rounded-full text-xs font-semibold bg-white/90 text-slate-800">
                      {c.status}
                    </span>
                    {c.is_demo && (
                      <span className="px-2 py-1 rounded-full text-xs font-semibold bg-amber-100 text-amber-800">
                        DEMO
                      </span>
                    )}
                  </div>
                </div>
                <div className="p-5">
                  <div className="text-xs text-brand-600 font-semibold mb-1">
                    {c.product_detail?.category_name}
                  </div>
                  <h3 className="font-bold text-xl mb-1">{c.title}</h3>
                  <p className="text-sm text-slate-500 mb-4">
                    {c.product_detail?.brand} {c.product_detail?.model_name}
                  </p>
                  <div className="flex justify-between text-sm mb-2">
                    <span>
                      <span className="font-bold">
                        {c.ticket_price} {c.currency}
                      </span>{' '}
                      <span className="text-slate-500">/ ticket</span>
                    </span>
                    <span className="text-slate-500">
                      {c.remaining_tickets} remaining
                    </span>
                  </div>
                  <div className="w-full bg-slate-200 dark:bg-slate-800 rounded-full h-2.5">
                    <div
                      className="bg-brand-600 h-2.5 rounded-full"
                      style={{ width: `${Math.min(c.progress_percent || 0, 100)}%` }}
                    />
                  </div>
                  <div className="mt-3 flex justify-between text-xs text-slate-500">
                    <span>
                      {c.tickets_sold_count}/{c.max_tickets} tickets
                    </span>
                    <span>
                      {c.closes_at ? `Closes ${formatDate(c.closes_at)}` : 'No closing date'}
                    </span>
                  </div>
                  <div className="mt-1 text-xs text-slate-500">
                    Draw date: {formatDate(c.draw_date)}
                  </div>
                </div>
              </Link>
            );
          })}
          {campaigns.length === 0 && !error && (
            <div className="card p-8 text-slate-500 col-span-full">
              {q.trim() || category ? (
                <>
                  {category && !q.trim()
                    ? 'No campaigns available in this category yet.'
                    : 'No campaigns match your search or category filter.'}{' '}
                  <button
                    type="button"
                    className="text-brand-600 font-medium"
                    onClick={() => {
                      setQ('');
                      const next = new URLSearchParams(params);
                      next.delete('category');
                      setParams(next);
                    }}
                  >
                    Clear filters
                  </button>{' '}
                  to see all available campaigns.
                </>
              ) : (
                <>
                  No campaigns found. Create an active or published campaign linked to your
                  product in Django Admin, or run <code>python manage.py seed_demo</code> in
                  the backend.
                </>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}