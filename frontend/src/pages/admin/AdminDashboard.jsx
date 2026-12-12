import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import SafeImage, { resolveImageSrc } from '../../components/SafeImage';
import api, { API_BASE_URL } from '../../api/client';
import { useAuth } from '../../context/AuthContext';
import { unwrapList } from '../../utils/campaigns';

function Stat({ label, value, sub }) {
  return (
    <div className="card p-5">
      <div className="text-sm text-slate-500 mb-1">{label}</div>
      <div className="text-2xl font-extrabold">{value}</div>
      {sub && <div className="text-xs text-slate-400 mt-1">{sub}</div>}
    </div>
  );
}

const emptyProduct = { name:'', slug:'', description:'', category:'', brand:'', model_name:'', condition:'new', retail_value:'', currency:'ETB', is_active:true, is_featured:false, specificationsText:'' };
const emptyCampaign = { product:'', title:'', slug:'', description:'', ticket_price:'', currency:'ETB', max_tickets:'', max_tickets_per_customer:0, min_tickets_per_purchase:1, closes_at:'', draw_date:'', draw_trigger:'deadline', status:'draft', is_demo:true, is_paid:true, terms_and_conditions:'', eligibility_requirements:'', min_age:18 };

function slugify(s){ return (s||'').toLowerCase().trim().replace(/[^a-z0-9]+/g,'-').replace(/(^-|-$)/g,''); }

export default function AdminDashboard() {
  const { user } = useAuth();
  const [stats, setStats] = useState(null);
  const [campaigns, setCampaigns] = useState([]);
  const [payments, setPayments] = useState([]);
  const [winners, setWinners] = useState([]);
  const [methods, setMethods] = useState([]);
  const [products, setProducts] = useState([]);
  const [categories, setCategories] = useState([]);
  const [msg, setMsg] = useState('');
  const [busy, setBusy] = useState('');
  const [rejectNotes, setRejectNotes] = useState({});
  const [newMethod, setNewMethod] = useState({ name:'', provider_type:'telebirr', account_holder_name:'', account_number:'', instructions:'', is_active:true });
  const [productForm, setProductForm] = useState(emptyProduct);
  const [editingProductSlug, setEditingProductSlug] = useState(null);
  const [productImages, setProductImages] = useState([]);
  const [imagePreviews, setImagePreviews] = useState([]);
  const [campaignForm, setCampaignForm] = useState(emptyCampaign);
  const [loading, setLoading] = useState({
    stats: true, campaigns: true, payments: true, methods: true,
    products: true, categories: true, winners: true,
  });

  // Load each section independently so a slow endpoint no longer blocks the
  // rest of the dashboard. Products, payments, etc. render as soon as their
  // own request finishes.
  const load = () => {
    const sections = [
      ['stats', '/admin/reports/dashboard/', setStats, (d) => d],
      ['campaigns', '/campaigns/?page_size=100', setCampaigns, unwrapList],
      ['payments', '/payments/admin/?page_size=100', setPayments, unwrapList],
      ['methods', '/payments/admin/methods/', setMethods, unwrapList],
      ['products', '/products/items/?page_size=100', setProducts, unwrapList],
      ['categories', '/products/categories/', setCategories, unwrapList],
      ['winners', '/draws/admin/winners/?page_size=100', setWinners, unwrapList],
    ];

    sections.forEach(([key, url, setter, transform]) => {
      setLoading((prev) => ({ ...prev, [key]: true }));
      api
        .get(url)
        .then((r) => setter(transform(r.data)))
        .catch((e) => {
          if (key === 'stats') {
            setMsg(
              e.response?.data?.detail ||
                'Failed to load admin data. Make sure you are logged in as staff.'
            );
          }
        })
        .finally(() => setLoading((prev) => ({ ...prev, [key]: false })));
    });
  };
  useEffect(() => { if (user?.is_staff) load(); }, [user]);

  const runAction = async (label, fn) => {
    setBusy(label); setMsg('');
    try { const r = await fn(); setMsg(typeof r === 'string' ? r : (r?.detail || JSON.stringify(r))); await load(); }
    catch (e) { setMsg(e.response?.data?.detail || JSON.stringify(e.response?.data) || 'Action failed.'); }
    finally { setBusy(''); }
  };

  const createMethod = async (e) => {
    e.preventDefault();
    setBusy('method-create'); setMsg('');
    try {
      await api.post('/payments/admin/methods/', newMethod);
      setNewMethod({ name:'', provider_type:'telebirr', account_holder_name:'', account_number:'', instructions:'', is_active:true });
      setMsg('Payment method saved.');
      await load();
    } catch (e) { setMsg(e.response?.data?.detail || JSON.stringify(e.response?.data) || 'Failed to save payment method.'); }
    finally { setBusy(''); }
  };

  const onProductImages = (files) => {
    const arr = Array.from(files || []);
    const valid = [];
    for (const f of arr) {
      if (!['image/jpeg','image/png','image/webp','image/gif'].includes(f.type)) { setMsg('Only JPG, PNG, WEBP, GIF images are allowed.'); continue; }
      if (f.size > 5*1024*1024) { setMsg('Each image must be 5MB or less.'); continue; }
      valid.push(f);
    }
    setProductImages(valid);
    setImagePreviews(valid.map(f => ({ name: f.name, url: URL.createObjectURL(f) })));
  };

  const parseSpecs = (text) => {
    const specs = {};
    (text || '').split('\n').forEach(line => {
      const idx = line.indexOf(':');
      if (idx > -1) {
        const k = line.slice(0, idx).trim();
        const v = line.slice(idx+1).trim();
        if (k) specs[k] = v;
      }
    });
    return specs;
  };
  const specsToText = (obj) => Object.entries(obj || {}).map(([k,v]) => `${k}: ${v}`).join('\n');

  const resetProductForm = () => { setProductForm(emptyProduct); setEditingProductSlug(null); setProductImages([]); setImagePreviews([]); };

  const editProduct = (p) => {
    setEditingProductSlug(p.slug);
    setProductForm({
      name: p.name || '', slug: p.slug || '', description: p.description || '', category: p.category || '',
      brand: p.brand || '', model_name: p.model_name || '', condition: p.condition || 'new',
      retail_value: p.retail_value || '', currency: p.currency || 'ETB', is_active: !!p.is_active, is_featured: !!p.is_featured,
      specificationsText: specsToText(p.specifications)
    });
    setProductImages([]); setImagePreviews([]);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const saveProduct = async (e) => {
    e.preventDefault();
    setBusy('save-product'); setMsg('');
    try {
      const payload = {
        name: productForm.name,
        slug: productForm.slug || slugify(productForm.name),
        description: productForm.description,
        category: Number(productForm.category),
        brand: productForm.brand,
        model_name: productForm.model_name,
        condition: productForm.condition,
        retail_value: productForm.retail_value,
        currency: productForm.currency || 'ETB',
        is_active: !!productForm.is_active,
        is_featured: !!productForm.is_featured,
        specifications: parseSpecs(productForm.specificationsText),
      };
      let product;
      if (editingProductSlug) {
        const r = await api.patch(`/products/items/${editingProductSlug}/`, payload);
        product = r.data;
      } else {
        const r = await api.post('/products/items/', payload);
        product = r.data;
      }
      // upload images (if any)
      for (let i = 0; i < productImages.length; i++) {
        const fd = new FormData();
        fd.append('product', product.id);
        fd.append('image', productImages[i]);
        fd.append('alt_text', product.name);
        fd.append('is_primary', i === 0 && !editingProductSlug ? 'true' : 'false');
        fd.append('sort_order', String(i));
        await api.post('/products/images/', fd);
      }
      setMsg(editingProductSlug ? 'Product updated.' : 'Product created.');
      resetProductForm();
      await load();
    } catch (e) {
      setMsg(e.response?.data?.detail || JSON.stringify(e.response?.data) || 'Failed to save product.');
    } finally { setBusy(''); }
  };

  const deleteProduct = async (p) => {
    if (!window.confirm(`Delete product "${p.name}"? This may fail if campaigns reference it.`)) return;
    await runAction(`del-product-${p.id}`, async () => { await api.delete(`/products/items/${p.slug}/`); return 'Product deleted.'; });
  };

  const deleteImage = async (imgId) => {
    await runAction(`del-img-${imgId}`, async () => { await api.delete(`/products/images/${imgId}/`); return 'Image deleted.'; });
  };

  const saveCampaign = async (e) => {
    e.preventDefault();
    setBusy('save-campaign'); setMsg('');
    try {
      const payload = {
        ...campaignForm,
        product: Number(campaignForm.product),
        ticket_price: campaignForm.ticket_price,
        max_tickets: Number(campaignForm.max_tickets),
        max_tickets_per_customer: Number(campaignForm.max_tickets_per_customer || 0),
        min_tickets_per_purchase: Number(campaignForm.min_tickets_per_purchase || 1),
        min_age: Number(campaignForm.min_age || 18),
        slug: campaignForm.slug || slugify(campaignForm.title),
        closes_at: campaignForm.closes_at ? new Date(campaignForm.closes_at).toISOString() : null,
        draw_date: campaignForm.draw_date ? new Date(campaignForm.draw_date).toISOString() : null,
      };
      await api.post('/campaigns/', payload);
      setMsg('Campaign created. You can publish it from Django Admin or campaign actions when ready.');
      setCampaignForm(emptyCampaign);
      await load();
    } catch (e) {
      setMsg(e.response?.data?.detail || JSON.stringify(e.response?.data) || 'Failed to create campaign.');
    } finally { setBusy(''); }
  };

  if (!user) return <div className="max-w-5xl mx-auto px-4 py-10">Please <Link to="/login" className="text-brand-600">login</Link>.</div>;
  if (!user.is_staff) return <div className="max-w-5xl mx-auto px-4 py-10 card p-8">Access denied. Admin/staff role required.</div>;

  return (
    <div className="max-w-7xl mx-auto px-4 py-10 space-y-8">
      <div className="flex flex-col md:flex-row md:items-end justify-between gap-4">
        <div>
          <h1 className="text-4xl font-extrabold">Admin Dashboard</h1>
          <p className="text-slate-600 dark:text-slate-400 mt-1">Manage products, campaigns, payment verification, and draws.</p>
        </div>
        <div className="flex gap-2 flex-wrap">
          <a href={`${API_BASE_URL}/admin/`} target="_blank" rel="noreferrer" className="btn-outline">Django Admin</a>
          <a href={`${API_BASE_URL}/api/docs/`} target="_blank" rel="noreferrer" className="btn-outline">API Docs</a>
        </div>
      </div>

      {msg && <div className="p-4 rounded-xl bg-slate-100 dark:bg-slate-800 text-sm whitespace-pre-wrap">{msg}</div>}

      {stats && (
        <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-4">
          <Stat label="Total Users" value={stats.users.total} sub={`${stats.users.active} active`} />
          <Stat label="Campaigns" value={stats.campaigns.total} sub={`${stats.campaigns.active} active`} />
          <Stat label="Tickets (Confirmed)" value={stats.tickets.confirmed} sub={`${stats.tickets.reserved} reserved`} />
          <Stat label="Pending Payments" value={stats.payments.pending} sub={`${stats.payments.verified} approved/verified`} />
          <Stat label="Revenue (Verified)" value={`${stats.payments.total_revenue} ETB`} sub={`30d: ${stats.payments.revenue_30d}`} />
          <Stat label="Winners" value={stats.winners.total} sub={`${stats.winners.pending_claims} pending claims`} />
        </div>
      )}

      {/* Product Management */}
      <div className="grid lg:grid-cols-2 gap-6">
        <div className="card p-6">
          <div className="flex items-center justify-between gap-3 mb-4">
            <h2 className="font-bold text-xl">Product Management</h2>
            <button className="btn-outline px-3 py-2 text-sm" onClick={resetProductForm}>+ Add New Product</button>
          </div>
          <form onSubmit={saveProduct} className="space-y-3">
            <div className="grid sm:grid-cols-2 gap-3">
              <input className="px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm" placeholder="Product name *" value={productForm.name} onChange={e=>setProductForm({...productForm, name:e.target.value, slug: editingProductSlug ? productForm.slug : slugify(e.target.value)})} required />
              <input className="px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm" placeholder="Slug" value={productForm.slug} onChange={e=>setProductForm({...productForm, slug:e.target.value})} required />
            </div>
            <textarea className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm" rows={3} placeholder="Product description" value={productForm.description} onChange={e=>setProductForm({...productForm, description:e.target.value})} />
            <div className="grid sm:grid-cols-2 gap-3">
              <select className="px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm" value={productForm.category} onChange={e=>setProductForm({...productForm, category:e.target.value})} required>
                <option value="">Select category *</option>
                {categories.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
              </select>
              <select className="px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm" value={productForm.condition} onChange={e=>setProductForm({...productForm, condition:e.target.value})}>
                <option value="new">New</option>
                <option value="used">Used</option>
              </select>
            </div>
            <div className="grid sm:grid-cols-3 gap-3">
              <input className="px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm" placeholder="Brand" value={productForm.brand} onChange={e=>setProductForm({...productForm, brand:e.target.value})} />
              <input className="px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm" placeholder="Model" value={productForm.model_name} onChange={e=>setProductForm({...productForm, model_name:e.target.value})} />
              <input type="number" step="0.01" className="px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm" placeholder="Value (ETB) *" value={productForm.retail_value} onChange={e=>setProductForm({...productForm, retail_value:e.target.value})} required />
            </div>
            <textarea className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm" rows={3} placeholder={"Specifications (one per line, e.g.\nStorage: 256GB\nRAM: 8GB)"} value={productForm.specificationsText} onChange={e=>setProductForm({...productForm, specificationsText:e.target.value})} />
            <div>
              <label className="block text-sm font-medium mb-1">Product images (multiple)</label>
              <input type="file" accept="image/jpeg,image/png,image/webp,image/gif" multiple onChange={e=>onProductImages(e.target.files)} className="text-sm" />
              <p className="text-xs text-slate-500 mt-1">JPG/PNG/WEBP/GIF, max 5MB each. Images are uploaded to the server and stored in media storage.</p>
              {imagePreviews.length > 0 && (
                <div className="mt-2 grid grid-cols-4 gap-2">
                  {imagePreviews.map((p, i) => (
                    <div key={i} className="relative">
                      <SafeImage src={p.url} alt={p.name} className="h-20 w-full object-cover rounded-lg border border-slate-200 dark:border-slate-700" />
                      <div className="text-[10px] truncate text-slate-500">{p.name}</div>
                    </div>
                  ))}
                </div>
              )}
            </div>
            <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={productForm.is_active} onChange={e=>setProductForm({...productForm,is_active:e.target.checked})} /> Active (visible on website)</label>
            <div className="flex gap-2">
              <button className="btn-primary" disabled={busy==='save-product'}>{busy==='save-product' ? 'Saving...' : (editingProductSlug ? 'Update Product' : 'Save Product')}</button>
              {editingProductSlug && <button type="button" className="btn-outline" onClick={resetProductForm}>Cancel</button>}
            </div>
          </form>
        </div>

        <div className="card p-6">
          <h2 className="font-bold text-xl mb-4">
            Saved Products ({products.length})
            {loading.products && <span className="ml-2 text-sm font-normal text-slate-400">Loading...</span>}
          </h2>
          <div className="space-y-3 max-h-[40rem] overflow-auto pr-1">
            {products.map(p => (
              <div key={p.id} className="border border-slate-200 dark:border-slate-800 rounded-xl p-4">
                <div className="flex gap-3">
                  <div className="w-16 h-16 rounded-lg bg-slate-100 dark:bg-slate-800 overflow-hidden flex-shrink-0">
                    <SafeImage src={p.images?.[0]?.image_url || p.images?.[0]?.image} alt={p.name} className="w-full h-full object-cover" />
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="font-semibold truncate">{p.name}</div>
                    <div className="text-xs text-slate-500">{p.category_name} • {p.condition} • {p.retail_value} {p.currency}</div>
                    <div className="text-xs text-slate-500">{p.brand} {p.model_name} {p.is_active ? '' : '• (inactive)'}</div>
                  </div>
                </div>
                {p.images?.length > 0 && (
                  <div className="mt-2 flex gap-2 flex-wrap">
                    {p.images.map(img => (
                      <div key={img.id} className="relative group">
                        <SafeImage src={img.image_url || img.image} alt={p.name} className="w-12 h-12 object-cover rounded border border-slate-200 dark:border-slate-700" />
                        <button type="button" onClick={()=>deleteImage(img.id)} className="absolute -top-1 -right-1 bg-red-600 text-white rounded-full w-4 h-4 text-[10px] leading-none hidden group-hover:block">×</button>
                      </div>
                    ))}
                  </div>
                )}
                <div className="mt-3 flex gap-2 flex-wrap">
                  <button className="btn-outline px-3 py-1.5 text-xs" onClick={()=>editProduct(p)}>Edit</button>
                  <button className="btn-outline px-3 py-1.5 text-xs border-red-300 text-red-700" onClick={()=>deleteProduct(p)}>Delete</button>
                </div>
              </div>
            ))}
            {loading.products && products.length === 0 && (
              <div className="text-slate-500 text-sm">Loading products...</div>
            )}
            {!loading.products && products.length === 0 && (
              <div className="text-slate-500 text-sm">No products yet. Add your first real product using the form.</div>
            )}
          </div>
        </div>
      </div>

      {/* Create Campaign (select existing product) */}
      <div className="card p-6">
        <h2 className="font-bold text-xl mb-4">Create Campaign (select existing product)</h2>
        <form onSubmit={saveCampaign} className="grid md:grid-cols-2 gap-3">
          <select className="px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm" value={campaignForm.product} onChange={e=>setCampaignForm({...campaignForm, product:e.target.value})} required>
            <option value="">Select saved product *</option>
            {products.map(p => <option key={p.id} value={p.id}>{p.name} ({p.retail_value} {p.currency})</option>)}
          </select>
          <input className="px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm" placeholder="Campaign title *" value={campaignForm.title} onChange={e=>setCampaignForm({...campaignForm, title:e.target.value, slug: slugify(e.target.value)})} required />
          <input className="px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm" placeholder="Slug" value={campaignForm.slug} onChange={e=>setCampaignForm({...campaignForm, slug:e.target.value})} required />
          <input type="number" step="0.01" className="px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm" placeholder="Ticket price (ETB) *" value={campaignForm.ticket_price} onChange={e=>setCampaignForm({...campaignForm, ticket_price:e.target.value})} required />
          <input type="number" className="px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm" placeholder="Total tickets *" value={campaignForm.max_tickets} onChange={e=>setCampaignForm({...campaignForm, max_tickets:e.target.value})} required />
          <input type="number" className="px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm" placeholder="Max tickets per customer (0=no limit)" value={campaignForm.max_tickets_per_customer} onChange={e=>setCampaignForm({...campaignForm, max_tickets_per_customer:e.target.value})} />
          <div><label className="text-xs text-slate-500">Closing date/time</label><input type="datetime-local" className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm" value={campaignForm.closes_at} onChange={e=>setCampaignForm({...campaignForm, closes_at:e.target.value})} /></div>
          <div><label className="text-xs text-slate-500">Draw date/time</label><input type="datetime-local" className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm" value={campaignForm.draw_date} onChange={e=>setCampaignForm({...campaignForm, draw_date:e.target.value})} /></div>
          <select className="px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm" value={campaignForm.draw_trigger} onChange={e=>setCampaignForm({...campaignForm, draw_trigger:e.target.value})}>
            <option value="deadline">Draw at deadline</option>
            <option value="sold_out">Draw when sold out</option>
            <option value="manual_review">Manual review</option>
          </select>
          <select className="px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm" value={campaignForm.status} onChange={e=>setCampaignForm({...campaignForm, status:e.target.value})}>
            <option value="draft">Draft</option>
            <option value="published">Published</option>
            <option value="active">Active</option>
          </select>
          <textarea className="md:col-span-2 px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm" rows={2} placeholder="Description / participation instructions" value={campaignForm.description} onChange={e=>setCampaignForm({...campaignForm, description:e.target.value})} />
          <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={campaignForm.is_demo} onChange={e=>setCampaignForm({...campaignForm,is_demo:e.target.checked})} /> Demo campaign (safe)</label>
          <div className="md:col-span-2"><button className="btn-primary" disabled={busy==='save-campaign'}>{busy==='save-campaign'?'Creating...':'Create Campaign'}</button></div>
        </form>
        <p className="text-xs text-slate-500 mt-3">This uses an existing saved product (no duplicate product record). For full rules/images/authorization settings, use Django Admin.</p>
      </div>

      {/* Winners & prize claims */}
      <div className="card p-6">
        <div className="flex items-center justify-between gap-3 mb-4">
          <h2 className="font-bold text-xl">Winners & Prize Claims</h2>
          <span className="text-xs text-slate-500">{winners.filter(w => !w.prize_given_at).length} awaiting handover</span>
        </div>
        <div className="space-y-3 max-h-[28rem] overflow-auto pr-1">
          {winners.map(w => (
            <div key={w.id} className="border border-slate-200 dark:border-slate-800 rounded-xl p-4">
              <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
                <div>
                  <div className="font-semibold">{w.public_display_name} <span className="text-slate-400 font-normal">• {w.campaign_title}</span></div>
                  <div className="text-xs text-slate-500">User: {w.username} ({w.email}) | Ticket: <span className="font-mono">{w.ticket_number}</span></div>
                  <div className="text-xs mt-1">
                    <span className="text-slate-500">Winner claim:</span>{' '}
                    {w.claimed_at ? <span className="text-green-700 font-medium">Claimed {new Date(w.claimed_at).toLocaleString()}</span> : <span className="text-amber-600 font-medium">Not claimed yet</span>}
                  </div>
                  <div className="text-xs">
                    <span className="text-slate-500">Admin status:</span>{' '}
                    {w.prize_given_at ? <span className="text-green-700 font-medium">Prize given {new Date(w.prize_given_at).toLocaleString()}</span> : <span className="text-amber-600 font-medium">Pending</span>}
                  </div>
                </div>
                {w.prize_given_at ? (
                  <span className="px-2 py-1 rounded-full text-xs font-semibold bg-green-100 text-green-700 self-start">Prize given</span>
                ) : (
                  <button className="btn-primary px-3 py-2 text-xs self-start" disabled={busy===`give-${w.id}`} onClick={() => runAction(`give-${w.id}`, async () => (await api.post(`/draws/admin/claims/${w.id}/give/`)).data)}>
                    {busy===`give-${w.id}` ? 'Saving...' : 'Mark prize given'}
                  </button>
                )}
              </div>
            </div>
          ))}
          {loading.winners && winners.length === 0 && (
            <div className="text-slate-500 text-sm">Loading winners...</div>
          )}
          {!loading.winners && winners.length === 0 && <div className="text-slate-500 text-sm">No winners yet.</div>}
        </div>
      </div>

      {/* Payment verification + methods + campaigns list (existing) */}
      <div className="grid lg:grid-cols-2 gap-6">
        <div className="card p-6">
          <h2 className="font-bold text-xl mb-4">Payment Verification ({payments.filter(p=>p.status==='pending').length} pending)</h2>
          <div className="space-y-4 max-h-[32rem] overflow-auto pr-1">
            {payments.slice(0,30).map(p => (
              <div key={p.id} className="border border-slate-200 dark:border-slate-800 rounded-xl p-4">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <div className="font-semibold">{p.customer_username} <span className="text-slate-400 font-normal">• {p.campaign_title}</span></div>
                    <div className="text-xs text-slate-500 font-mono mt-1">Ref: {p.transaction_reference}</div>
                    <div className="text-xs text-slate-500">Tx Ref: {p.customer_transaction_reference || p.provider_transaction_id || '-'} | Qty: {p.quantity} | Amount: {p.amount} {p.currency}</div>
                  </div>
                  <span className={`px-2 py-1 rounded-full text-xs font-semibold ${p.status==='approved'||p.status==='verified'?'bg-green-100 text-green-700':p.status==='pending'?'bg-amber-100 text-amber-700':p.status==='rejected'?'bg-red-100 text-red-700':'bg-slate-100 text-slate-700'}`}>{p.status}</span>
                </div>
                {p.proof_image && <div className="mt-2"><a href={resolveImageSrc(p.proof_image)} target="_blank" rel="noreferrer" className="text-sm text-brand-600 underline">View/enlarge screenshot</a></div>}
                {p.review_note && <div className="mt-2 text-xs text-slate-500">Review note: {p.review_note}</div>}
                {p.status === 'pending' && (
                  <div className="mt-3 space-y-2">
                    <button className="btn-primary px-3 py-2 text-xs" disabled={busy===`approve-${p.id}`} onClick={() => runAction(`approve-${p.id}`, async () => (await api.post(`/payments/${p.id}/approve/`, { review_note: 'Approved by admin' })).data)}>Approve & Issue Tickets</button>
                    <div className="flex gap-2">
                      <input className="flex-1 px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm" placeholder="Rejection reason (required)" value={rejectNotes[p.id] || ''} onChange={e => setRejectNotes({...rejectNotes, [p.id]: e.target.value})} />
                      <button className="btn-outline px-3 py-2 text-xs border-red-300 text-red-700" disabled={busy===`reject-${p.id}`} onClick={() => runAction(`reject-${p.id}`, async () => (await api.post(`/payments/${p.id}/reject/`, { reason: rejectNotes[p.id] || '' })).data)}>Reject</button>
                    </div>
                  </div>
                )}
              </div>
            ))}
            {loading.payments && payments.length === 0 && (
              <div className="text-slate-500 text-sm">Loading payments...</div>
            )}
            {!loading.payments && payments.length === 0 && (
              <div className="text-slate-500 text-sm">No payment requests yet.</div>
            )}
          </div>
        </div>

        <div className="space-y-6">
          <div className="card p-6">
            <h2 className="font-bold text-xl mb-4">Campaigns</h2>
            <div className="space-y-3 max-h-[20rem] overflow-auto pr-1">
              {campaigns.map(c => (
                <div key={c.id} className="border border-slate-200 dark:border-slate-800 rounded-xl p-4">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <div className="font-semibold">{c.title}</div>
                      <div className="text-xs text-slate-500">{c.status} | {c.tickets_sold_count}/{c.max_tickets} tickets | {c.is_demo ? 'DEMO' : 'REAL'}</div>
                    </div>
                    <Link to={`/campaigns/${c.slug}`} className="text-brand-600 text-sm">View</Link>
                  </div>
                  <div className="mt-3 flex flex-wrap gap-2">
                    <button className="btn-outline px-3 py-2 text-xs" disabled={busy===`ready-${c.id}`} onClick={() => runAction(`ready-${c.id}`, async () => (await api.get(`/draws/readiness/${c.id}/`)).data)}>Readiness</button>
                    <button className="btn-outline px-3 py-2 text-xs" disabled={busy===`draw-${c.id}`} onClick={() => runAction(`draw-${c.id}`, async () => (await api.post(`/draws/run/${c.id}/`)).data)}>Run draw</button>
                    <button className="btn-outline px-3 py-2 text-xs" disabled={busy===`pub-${c.id}`} onClick={() => runAction(`pub-${c.id}`, async () => (await api.post(`/draws/publish/${c.id}/`)).data)}>Publish</button>
                  </div>
                </div>
              ))}
              {loading.campaigns && campaigns.length === 0 && (
                <div className="text-slate-500 text-sm">Loading campaigns...</div>
              )}
              {!loading.campaigns && campaigns.length === 0 && (
                <div className="text-slate-500 text-sm">No campaigns yet.</div>
              )}
            </div>
          </div>

          <div className="card p-6">
            <h2 className="font-bold text-xl mb-4">Payment Methods</h2>
            <form onSubmit={createMethod} className="grid sm:grid-cols-2 gap-3 mb-4">
              <input className="px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm" placeholder="Method name" value={newMethod.name} onChange={e=>setNewMethod({...newMethod,name:e.target.value})} required />
              <select className="px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm" value={newMethod.provider_type} onChange={e=>setNewMethod({...newMethod,provider_type:e.target.value})}>
                <option value="telebirr">Telebirr</option><option value="cbe_birr">CBE Birr</option><option value="bank_transfer">Bank Transfer</option><option value="other">Other</option>
              </select>
              <input className="px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm" placeholder="Account holder name" value={newMethod.account_holder_name} onChange={e=>setNewMethod({...newMethod,account_holder_name:e.target.value})} required />
              <input className="px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm" placeholder="Account/phone number" value={newMethod.account_number} onChange={e=>setNewMethod({...newMethod,account_number:e.target.value})} required />
              <textarea className="sm:col-span-2 px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm" placeholder="Payment instructions" value={newMethod.instructions} onChange={e=>setNewMethod({...newMethod,instructions:e.target.value})} />
              <button className="btn-primary sm:col-span-2" disabled={busy==='method-create'}>{busy==='method-create'?'Saving...':'Add Payment Method'}</button>
            </form>
            <div className="space-y-2 max-h-40 overflow-auto">
              {methods.map(m => (
                <div key={m.id} className="flex items-center justify-between gap-3 text-sm border border-slate-200 dark:border-slate-800 rounded-lg p-3">
                  <div><div className="font-medium">{m.name} {m.is_active ? <span className="text-green-600 text-xs">(active)</span> : <span className="text-slate-400 text-xs">(inactive)</span>}</div><div className="text-xs text-slate-500">{m.account_holder_name} • {m.account_number}</div></div>
                  <button className="text-xs btn-outline px-2 py-1" onClick={() => runAction(`toggle-method-${m.id}`, async () => { await api.patch(`/payments/admin/methods/${m.id}/`, { is_active: !m.is_active }); return 'Updated'; })}>{m.is_active ? 'Disable' : 'Enable'}</button>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

