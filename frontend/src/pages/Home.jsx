import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import api from '../api/client';
import SafeImage from '../components/SafeImage';
import { formatDate, unwrapList } from '../utils/campaigns';

const CATEGORY_CARDS = [
  { name: 'Smartphones', slug: 'smartphones', emoji: '📱', aliases: ['smartphone'] },
  { name: 'Laptops', slug: 'laptops', emoji: '💻', aliases: ['laptops-computers', 'computers'] },
  { name: 'TVs & Electronics', slug: 'tvs-electronics', emoji: '📺', aliases: ['tv-electronics'] },
  { name: 'Gaming', slug: 'gaming', emoji: '🎮', aliases: ['gaming-consoles'] },
  { name: 'Fashion', slug: 'fashion', emoji: '👟', aliases: ['clothes-fashion'] },
];

function CampaignCard({ c }) {
  const firstImage = c.product_detail?.images?.[0];
  const img = firstImage?.image_url || firstImage?.image;
  return (
    <Link to={`/campaigns/${c.slug}`} className="card overflow-hidden group hover:shadow-lg transition">
      <div className="h-48 bg-gradient-to-br from-slate-100 to-slate-200 dark:from-slate-800 dark:to-slate-900 relative overflow-hidden">
        <SafeImage
          src={img}
          alt={c.product_detail?.name || c.title}
          className="w-full h-full object-cover group-hover:scale-105 transition duration-500"
        />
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
      <div className="p-4">
        <div className="text-xs text-brand-600 font-semibold mb-1">
          {c.product_detail?.category_name || 'Prize'}
        </div>
        <h3 className="font-bold text-lg leading-tight mb-1">{c.title}</h3>
        <p className="text-sm text-slate-600 dark:text-slate-400 line-clamp-2 mb-3">
          {c.product_detail?.name}
        </p>
        <div className="flex items-center justify-between text-sm mb-2">
          <span className="font-semibold">
            {c.ticket_price} {c.currency}
          </span>
          <span className="text-slate-500">{c.remaining_tickets} left</span>
        </div>
        <div className="w-full bg-slate-200 dark:bg-slate-800 rounded-full h-2.5 overflow-hidden">
          <div
            className="bg-gradient-to-r from-brand-600 to-indigo-400 h-2.5 rounded-full"
            style={{ width: `${Math.min(c.progress_percent || 0, 100)}%` }}
          />
        </div>
        <div className="mt-2 text-xs text-slate-500 flex justify-between">
          <span>{c.progress_percent || 0}% sold</span>
          <span>{c.max_tickets} tickets</span>
        </div>
        <div className="mt-1 text-xs text-slate-500">
          Draw date: {formatDate(c.draw_date)}
        </div>
      </div>
    </Link>
  );
}

export default function Home() {
  const [campaigns, setCampaigns] = useState([]);
  const [winners, setWinners] = useState([]);
  const featuredCampaigns = campaigns.filter((c) => c.status !== 'completed');
  const [categories, setCategories] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    let cancelled = false;

    // Start all three requests together, but only block the campaign grid on
    // the campaign request. Winners and categories fill in when they arrive.
    setLoading(true);
    setError(null);

    api
      .get('/campaigns/?ordering=-created_at')
      .then((r) => {
        if (cancelled) return;
        setCampaigns(unwrapList(r.data));
      })
      .catch((err) => {
        if (cancelled) return;
        setCampaigns([]);
        setError(
          err.response?.data?.detail ||
            'Could not load campaigns. Make sure the Django backend is running.'
        );
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    api
      .get('/draws/public/winners/')
      .then((r) => {
        if (!cancelled) setWinners(unwrapList(r.data));
      })
      .catch(() => {});

    api
      .get('/products/categories/')
      .then((r) => {
        if (!cancelled) setCategories(unwrapList(r.data));
      })
      .catch(() => {});

    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <div>
      <section className="relative overflow-hidden">
        <div className="absolute inset-0 bg-gradient-to-br from-brand-900 via-indigo-900 to-slate-900" />
        <div
          className="absolute inset-0 opacity-20"
          style={{
            backgroundImage: 'radial-gradient(circle at 1px 1px, white 1px, transparent 0)',
            backgroundSize: '28px 28px',
          }}
        />
        <div className="relative max-w-7xl mx-auto px-4 py-20 md:py-28 grid md:grid-cols-2 gap-10 items-center">
          <div>
            <h1 className="text-4xl md:text-6xl font-black text-white leading-tight">
              Win Premium Prizes with <span className="text-amber-300">TAGIE LUCK</span>
            </h1>
            <p className="mt-5 text-lg text-indigo-100 max-w-xl">
              Discover authorized prize campaigns, get your unique ticket, follow the draw live, and celebrate winners with full transparency.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link to="/campaigns" className="btn-primary">
                Explore Campaigns
              </Link>
              <a href="#how-it-works" className="btn-outline border-white/30 text-white hover:bg-white/10">
                How it works
              </a>
            </div>
            <div className="mt-8 grid grid-cols-3 gap-4 max-w-md text-white/90">
              <div>
                <div className="text-2xl font-extrabold">{campaigns.length}+</div>
                <div className="text-xs text-indigo-200">Campaigns</div>
              </div>
              <div>
                <div className="text-2xl font-extrabold">100%</div>
                <div className="text-xs text-indigo-200">Auditable draws</div>
              </div>
              <div>
                <div className="text-2xl font-extrabold">18+</div>
                <div className="text-xs text-indigo-200">Responsible play</div>
              </div>
            </div>
          </div>
          <div>
            <div className="card p-6 bg-slate-900 border-slate-700 text-white shadow-lg">
              <div className="text-sm text-amber-300 mb-3 font-semibold">Live campaign preview</div>
              <div className="space-y-4">
                {featuredCampaigns.slice(0, 2).map((c) => (
                  <div key={c.id} className="bg-slate-800 border border-slate-700 rounded-xl p-4">
                    <div className="flex justify-between gap-3">
                      <div>
                        <div className="font-semibold text-white">{c.title}</div>
                        <div className="text-xs text-slate-200">
                          {c.ticket_price} {c.currency} / ticket
                        </div>
                      </div>
                      <div className="text-amber-300 font-bold">{c.progress_percent || 0}%</div>
                    </div>
                    <div className="mt-3 w-full bg-slate-700 rounded-full h-2">
                      <div
                        className="bg-amber-300 h-2 rounded-full"
                        style={{ width: `${Math.min(c.progress_percent || 0, 100)}%` }}
                      />
                    </div>
                  </div>
                ))}
                {featuredCampaigns.length === 0 && (
                  <div className="text-slate-200 text-sm">
                    Active campaigns will appear here once created in admin or seeded.
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>
      </section>

      <section className="max-w-7xl mx-auto px-4 py-14">
        <div className="flex items-end justify-between gap-4 mb-6">
          <div>
            <h2 className="text-3xl font-extrabold">Featured Campaigns</h2>
            <p className="text-slate-600 dark:text-slate-400 mt-1">
              Join verified prize campaigns and follow transparent draws.
            </p>
          </div>
          <Link to="/campaigns" className="btn-outline">
            View all
          </Link>
        </div>

        {error && (
          <div className="mb-6 p-4 rounded-xl bg-red-50 text-red-700 border border-red-200">
            {error}
          </div>
        )}

        {loading ? (
          <div className="text-slate-500">Loading campaigns...</div>
        ) : (
          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-6">
            {featuredCampaigns.slice(0, 6).map((c) => (
              <CampaignCard key={c.id} c={c} />
            ))}
            {featuredCampaigns.length === 0 && !error && (
              <div className="card p-8 text-slate-500 col-span-full">
                No campaigns yet. Create an active or published campaign linked to your
                product in Django Admin, or run <code>python manage.py seed_demo</code> in
                the backend.
              </div>
            )}
          </div>
        )}
      </section>

      <section className="bg-white dark:bg-slate-900/40 border-y border-slate-200 dark:border-slate-800">
        <div className="max-w-7xl mx-auto px-4 py-14">
          <div className="mb-6">
            <h2 className="text-3xl font-extrabold">Browse Categories</h2>
            <p className="text-slate-600 dark:text-slate-400 mt-1">
              From electronics to fashion — prizes for every interest.
            </p>
          </div>
          <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-5 gap-4">
            {CATEGORY_CARDS.map((category) => {
              const match = categories.find((c) =>
                c.slug === category.slug ||
                category.aliases.includes(c.slug) ||
                c.name?.toLowerCase().includes(category.name.toLowerCase().split(' ')[0])
              );
              const slug = match?.slug || category.slug;
              return (
                <Link
                  key={category.name}
                  to={`/campaigns?category=${encodeURIComponent(slug)}`}
                  className="group card rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 text-center shadow-sm hover:shadow-lg hover:-translate-y-1 transition duration-300"
                >
                  <div className="text-3xl mb-3" aria-hidden="true">{category.emoji}</div>
                  <div className="font-semibold text-sm text-slate-900 dark:text-slate-100">
                    {category.name}
                  </div>
                </Link>
              );
            })}
          </div>
        </div>
      </section>

      <section id="how-it-works" className="max-w-7xl mx-auto px-4 py-14">
        <h2 className="text-3xl font-extrabold mb-2">How TAGIE LUCK Works</h2>
        <p className="text-slate-600 dark:text-slate-400 mb-8">Simple, transparent, and secure.</p>
        <div className="grid md:grid-cols-4 gap-5">
          {[
            ['1. Choose a campaign', 'Browse verified campaigns and pick the prize you want to win.'],
            ['2. Get your ticket', 'Register and complete an authorized/verified payment to receive a unique ticket number.'],
            ['3. Follow the draw', 'Track progress in real time. The backend selects the winner securely when conditions are met.'],
            ['4. Winner announced', 'Results are published transparently and the winner is notified privately.'],
          ].map(([title, desc]) => (
            <div key={title} className="card p-6">
              <div className="w-10 h-10 rounded-xl bg-brand-100 dark:bg-brand-900/40 text-brand-700 dark:text-brand-300 grid place-items-center font-bold mb-4">
                ✓
              </div>
              <h3 className="font-bold mb-2">{title}</h3>
              <p className="text-sm text-slate-600 dark:text-slate-400">{desc}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="max-w-7xl mx-auto px-4 py-14">
        <div className="flex items-end justify-between gap-4 mb-6">
          <div>
            <h2 className="text-3xl font-extrabold">Latest Winners</h2>
            <p className="text-slate-600 dark:text-slate-400 mt-1">
              Real transparency. Public names are privacy-safe.
            </p>
          </div>
          <Link to="/winners" className="btn-outline">
            All winners
          </Link>
        </div>
        <div className="grid md:grid-cols-3 gap-5">
          {winners.slice(0, 3).map((w) => (
            <div key={w.id} className="card p-5">
              <div className="flex items-center gap-3">
                <div className="w-12 h-12 rounded-full bg-amber-100 text-amber-700 grid place-items-center text-xl">
                  🏆
                </div>
                <div>
                  <div className="font-bold">{w.public_display_name}</div>
                  <div className="text-sm text-slate-500">{w.product_name}</div>
                </div>
              </div>
              <div className="mt-4 text-xs text-slate-500">
                Ticket: <span className="font-mono">{w.ticket_number}</span>
              </div>
              <div className="text-xs text-slate-500">
                Draw: {new Date(w.selected_at).toLocaleString()}
              </div>
              <div className="text-xs mt-1">
                <span className="text-slate-500">Winner claim:</span>{' '}
                {w.is_claimed ? <span className="text-green-700 font-medium">Claimed</span> : <span className="text-amber-600 font-medium">Pending</span>}
              </div>
              <div className="text-xs">
                <span className="text-slate-500">Admin status:</span>{' '}
                {w.is_prize_given ? <span className="text-green-700 font-medium">Prize given</span> : <span className="text-amber-600 font-medium">Pending</span>}
              </div>
            </div>
          ))}
          {winners.length === 0 && (
            <div className="card p-6 text-slate-500 col-span-full">
              No published winners yet. Complete a demo draw to see results here.
            </div>
          )}
        </div>
      </section>

      <section className="max-w-7xl mx-auto px-4 pb-16">
        <div className="card p-8 md:p-10 bg-gradient-to-r from-brand-600 to-indigo-600 text-white">
          <div className="grid md:grid-cols-2 gap-6 items-center">
            <div>
              <h2 className="text-3xl font-extrabold">Ready to try TAGIE LUCK?</h2>
              <p className="mt-2 text-indigo-100">
                Create an account and explore the demo campaigns. Real-money campaigns remain disabled until legal and payment approvals are verified.
              </p>
            </div>
            <div className="flex md:justify-end gap-3">
              <Link to="/register" className="bg-white text-brand-700 px-5 py-3 rounded-xl font-semibold">
                Create Account
              </Link>
              <Link to="/campaigns" className="border border-white/40 px-5 py-3 rounded-xl font-semibold">
                Browse Campaigns
              </Link>
            </div>
          </div>
        </div>
      </section>

      <section className="max-w-5xl mx-auto px-4 pb-16">
        <h2 className="text-3xl font-extrabold mb-6 text-center">Frequently Asked Questions</h2>
        <div className="space-y-3">
          {[
            [
              'Is TAGIE LUCK legal?',
              'Paid random prize campaigns must be authorized by the relevant authorities. The platform keeps paid campaigns disabled until authorization is verified.',
            ],
            [
              'How is the winner selected?',
              'The backend uses a cryptographically secure random selection over verified eligible tickets only. The draw is recorded and auditable.',
            ],
            [
              'Can admins change the winner?',
              'No. The draw record is immutable after creation and protected by audit logs.',
            ],
            [
              'Are transactions secure?',
              'Payments follow each campaign’s verified terms. Campaigns marked DEMO are clearly identified; real campaigns use approved payment methods.',
            ],
          ].map(([q, a]) => (
            <details key={q} className="card p-5 group">
              <summary className="font-semibold cursor-pointer list-none flex justify-between items-center">
                {q} <span className="text-slate-400 group-open:rotate-45 transition">+</span>
              </summary>
              <p className="mt-3 text-sm text-slate-600 dark:text-slate-400">{a}</p>
            </details>
          ))}
        </div>
      </section>
    </div>
  );
}