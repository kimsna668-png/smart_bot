import { useEffect, useRef, useState } from 'react'
import { Archive, FolderTree, ImagePlus, Pencil, Plus, Search, Trash2, Upload, X } from 'lucide-react'
import { api, money } from '../lib/api'
import { useToast } from '../lib/toast'
import { Modal, Pagination, Spinner } from '../components/ui'
import { StatusBadge } from '../components/StatusBadge'

const EMPTY = {
  name: '', name_km: '', sku: '', category_id: '', price: '', discount_price: '',
  stock_quantity: 0, low_stock_threshold: 5, product_type: 'physical', status: 'active',
  is_featured: false, description: '', description_km: '', images: [],
}

export default function Products() {
  const toast = useToast()
  const [products, setProducts] = useState([])
  const [categories, setCategories] = useState([])
  const [page, setPage] = useState(1)
  const [pages, setPages] = useState(1)
  const [search, setSearch] = useState('')
  const [status, setStatus] = useState('')
  const [category, setCategory] = useState('')
  const [loading, setLoading] = useState(true)
  const [modal, setModal] = useState(false)
  const [editing, setEditing] = useState(null)
  const [form, setForm] = useState(EMPTY)
  const [saving, setSaving] = useState(false)
  const [imageUrl, setImageUrl] = useState('')
  const [catsOpen, setCatsOpen] = useState(false)
  const fileRef = useRef(null)

  const load = () => {
    setLoading(true)
    const q = new URLSearchParams({ page, per_page: 20 })
    if (search) q.set('search', search)
    if (status) q.set('status', status)
    if (category) q.set('category_id', category)
    api.get(`/api/admin/products?${q}`)
      .then((d) => { setProducts(d.items); setPages(d.pages) })
      .catch((e) => toast.error(e.message))
      .finally(() => setLoading(false))
  }

  const loadCats = () => api.get('/api/admin/categories').then(setCategories).catch(() => {})

  useEffect(loadCats, [])
  useEffect(load, [page, status, category])

  const openCreate = () => { setEditing(null); setForm({ ...EMPTY }); setModal(true) }
  const openEdit = (p) => {
    setEditing(p)
    setForm({
      ...EMPTY, ...p,
      category_id: p.category_id || '',
      price: p.price, discount_price: p.discount_price || '',
      images: (p.images || []).map((i) => i.url),
    })
    setModal(true)
  }

  const submit = async (e) => {
    e.preventDefault()
    setSaving(true)
    const payload = {
      ...form,
      category_id: form.category_id ? Number(form.category_id) : null,
      price: Number(form.price),
      discount_price: form.discount_price === '' ? null : Number(form.discount_price),
      stock_quantity: Number(form.stock_quantity),
      low_stock_threshold: Number(form.low_stock_threshold),
    }
    delete payload.images
    try {
      if (editing) {
        await api.patch(`/api/admin/products/${editing.id}`, payload)
        toast.success('Product updated')
      } else {
        await api.post('/api/admin/products', { ...payload, images: form.images })
        toast.success('Product created')
      }
      setModal(false)
      load()
    } catch (err) {
      toast.error(err.message)
    } finally {
      setSaving(false)
    }
  }

  const archive = async (p) => {
    if (!window.confirm(`Archive “${p.name}”?`)) return
    try {
      await api.del(`/api/admin/products/${p.id}`)
      toast.success('Product archived')
      load()
    } catch (e) { toast.error(e.message) }
  }

  const addImage = async (url) => {
    if (!url) return
    if (editing) {
      try {
        await api.post(`/api/admin/products/${editing.id}/images`, { url })
        toast.success('Image added')
        setImageUrl('')
        const fresh = await api.get(`/api/admin/products/${editing.id}`)
        setEditing(fresh)
        setForm((f) => ({ ...f, images: fresh.images.map((i) => i.url) }))
        load()
      } catch (e) { toast.error(e.message) }
    } else {
      setForm((f) => ({ ...f, images: [...f.images, url] }))
      setImageUrl('')
    }
  }

  const removeImage = async (url, imageId) => {
    if (editing && imageId) {
      try {
        await api.del(`/api/admin/products/${editing.id}/images/${imageId}`)
        setForm((f) => ({ ...f, images: f.images.filter((u) => u !== url) }))
        toast.success('Image removed')
      } catch (e) { toast.error(e.message) }
    } else {
      setForm((f) => ({ ...f, images: f.images.filter((u) => u !== url) }))
    }
  }

  const uploadFile = async (file) => {
    if (!file) return
    try {
      const res = await api.upload(file)
      await addImage(res.url)
    } catch (e) { toast.error(e.message) }
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center gap-3">
        <div className="relative min-w-[220px] flex-1">
          <Search className="absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input className="input pl-10" placeholder="Search products, SKU…" value={search}
            onChange={(e) => setSearch(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && (setPage(1), load())} />
        </div>
        <select className="input !w-auto" value={status} onChange={(e) => { setStatus(e.target.value); setPage(1) }}>
          <option value="">All statuses</option>
          <option value="active">Active</option>
          <option value="draft">Draft</option>
          <option value="inactive">Inactive</option>
          <option value="archived">Archived</option>
        </select>
        <select className="input !w-auto" value={category} onChange={(e) => { setCategory(e.target.value); setPage(1) }}>
          <option value="">All categories</option>
          {categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
        </select>
        <button className="btn-secondary" onClick={() => setCatsOpen(true)}><FolderTree className="h-4 w-4" /> Categories</button>
        <button className="btn-primary" onClick={openCreate}><Plus className="h-4 w-4" /> Add product</button>
      </div>

      <div className="card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead className="bg-slate-50 dark:bg-slate-800/50">
              <tr>
                <th className="th">Product</th><th className="th">Category</th><th className="th">Price</th>
                <th className="th">Stock</th><th className="th">Type</th><th className="th">Status</th>
                <th className="th text-right">Actions</th>
              </tr>
            </thead>
            <tbody>
              {loading && <tr><td colSpan="7" className="py-16 text-center"><Spinner className="h-6 w-6 text-brand-600" /></td></tr>}
              {!loading && products.map((p) => (
                <tr key={p.id} className="table-row">
                  <td className="td">
                    <div className="flex items-center gap-3">
                      {p.images?.[0]
                        ? <img src={p.images[0].url} alt="" className="h-11 w-11 rounded-xl object-cover" />
                        : <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-slate-100 text-lg dark:bg-slate-800">📦</span>}
                      <div>
                        <p className="font-semibold">{p.name} {p.is_featured && <span title="Featured">⭐</span>}</p>
                        <p className="text-xs text-slate-400">{p.sku}</p>
                      </div>
                    </div>
                  </td>
                  <td className="td text-slate-500">{p.category?.name || '—'}</td>
                  <td className="td">
                    {p.discount_price
                      ? <><span className="font-semibold text-brand-600">{money(p.discount_price)}</span> <span className="text-xs text-slate-400 line-through">{money(p.price)}</span></>
                      : <span className="font-semibold">{money(p.price)}</span>}
                  </td>
                  <td className="td">
                    <span className={`font-semibold ${p.stock_quantity <= p.low_stock_threshold ? 'text-rose-600' : ''}`}>{p.stock_quantity}</span>
                    {p.stock_quantity <= p.low_stock_threshold && <span className="ml-1 text-[10px] font-bold uppercase text-rose-500">low</span>}
                  </td>
                  <td className="td"><StatusBadge status={p.product_type} /></td>
                  <td className="td"><StatusBadge status={p.status} /></td>
                  <td className="td">
                    <div className="flex justify-end gap-1">
                      <button className="btn-ghost !p-2" onClick={() => openEdit(p)} title="Edit"><Pencil className="h-4 w-4" /></button>
                      <button className="btn-ghost !p-2 text-rose-500" onClick={() => archive(p)} title="Archive"><Archive className="h-4 w-4" /></button>
                    </div>
                  </td>
                </tr>
              ))}
              {!loading && products.length === 0 && (
                <tr><td colSpan="7" className="py-14 text-center text-slate-400">No products found.</td></tr>
              )}
            </tbody>
          </table>
        </div>
        <Pagination page={page} pages={pages} onChange={setPage} />
      </div>

      <Modal open={modal} onClose={() => setModal(false)} title={editing ? `Edit · ${editing.name}` : 'New product'} width="max-w-3xl">
        <form onSubmit={submit} className="space-y-5">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div><label className="label">Name (EN) *</label><input required className="input" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} /></div>
            <div><label className="label">Name (KM)</label><input className="input" value={form.name_km || ''} onChange={(e) => setForm({ ...form, name_km: e.target.value })} /></div>
            <div><label className="label">SKU *</label><input required className="input" value={form.sku} onChange={(e) => setForm({ ...form, sku: e.target.value.toUpperCase() })} /></div>
            <div>
              <label className="label">Category</label>
              <select className="input" value={form.category_id} onChange={(e) => setForm({ ...form, category_id: e.target.value })}>
                <option value="">Uncategorised</option>
                {categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
              </select>
            </div>
            <div><label className="label">Price (USD) *</label><input required type="number" min="0.01" step="0.01" className="input" value={form.price} onChange={(e) => setForm({ ...form, price: e.target.value })} /></div>
            <div><label className="label">Discount price</label><input type="number" min="0" step="0.01" className="input" value={form.discount_price} onChange={(e) => setForm({ ...form, discount_price: e.target.value })} /></div>
            <div><label className="label">Stock quantity</label><input type="number" min="0" className="input" value={form.stock_quantity} onChange={(e) => setForm({ ...form, stock_quantity: e.target.value })} /></div>
            <div><label className="label">Low stock threshold</label><input type="number" min="0" className="input" value={form.low_stock_threshold} onChange={(e) => setForm({ ...form, low_stock_threshold: e.target.value })} /></div>
            <div>
              <label className="label">Type</label>
              <select className="input" value={form.product_type} onChange={(e) => setForm({ ...form, product_type: e.target.value })}>
                <option value="physical">Physical</option><option value="digital">Digital</option>
              </select>
            </div>
            <div>
              <label className="label">Status</label>
              <select className="input" value={form.status} onChange={(e) => setForm({ ...form, status: e.target.value })}>
                <option value="active">Active</option><option value="draft">Draft</option>
                <option value="inactive">Inactive</option><option value="archived">Archived</option>
              </select>
            </div>
          </div>

          <label className="flex items-center gap-2 text-sm font-medium">
            <input type="checkbox" className="h-4 w-4 rounded border-slate-300 text-brand-600" checked={!!form.is_featured} onChange={(e) => setForm({ ...form, is_featured: e.target.checked })} />
            Featured product
          </label>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div><label className="label">Description (EN)</label><textarea rows="4" className="input" value={form.description || ''} onChange={(e) => setForm({ ...form, description: e.target.value })} /></div>
            <div><label className="label">Description (KM)</label><textarea rows="4" className="input" value={form.description_km || ''} onChange={(e) => setForm({ ...form, description_km: e.target.value })} /></div>
          </div>

          {form.product_type === 'digital' && (
            <div><label className="label">Digital file URL</label><input className="input" value={form.digital_file_url || ''} onChange={(e) => setForm({ ...form, digital_file_url: e.target.value })} /></div>
          )}

          <div>
            <label className="label">Images (max 8)</label>
            <div className="flex flex-wrap gap-2">
              {form.images.map((url) => {
                const imageId = editing?.images?.find((i) => i.url === url)?.id
                return (
                  <div key={url} className="group relative">
                    <img src={url} alt="" className="h-20 w-20 rounded-xl object-cover" />
                    <button type="button" onClick={() => removeImage(url, imageId)} className="absolute -right-1.5 -top-1.5 rounded-full bg-rose-600 p-1 text-white">
                      <X className="h-3 w-3" />
                    </button>
                  </div>
                )
              })}
              <button type="button" onClick={() => fileRef.current?.click()} className="flex h-20 w-20 flex-col items-center justify-center gap-1 rounded-xl border-2 border-dashed border-slate-300 text-[10px] text-slate-400 hover:border-brand-500 hover:text-brand-600 dark:border-slate-700">
                <Upload className="h-4 w-4" /> Upload
              </button>
              <input ref={fileRef} type="file" accept="image/*" className="hidden" onChange={(e) => uploadFile(e.target.files?.[0])} />
            </div>
            <div className="mt-2 flex gap-2">
              <input className="input" placeholder="or paste image URL https://…" value={imageUrl} onChange={(e) => setImageUrl(e.target.value)} />
              <button type="button" className="btn-secondary" onClick={() => addImage(imageUrl)}><ImagePlus className="h-4 w-4" /> Add</button>
            </div>
          </div>

          <div className="flex justify-end gap-2 border-t border-slate-100 pt-4 dark:border-slate-800">
            <button type="button" className="btn-secondary" onClick={() => setModal(false)}>Cancel</button>
            <button className="btn-primary" disabled={saving}>{saving ? <Spinner className="h-4 w-4" /> : 'Save product'}</button>
          </div>
        </form>
      </Modal>

      <CategoryManager open={catsOpen} onClose={() => setCatsOpen(false)} categories={categories} reload={loadCats} />
    </div>
  )
}

function CategoryManager({ open, onClose, categories, reload }) {
  const toast = useToast()
  const [name, setName] = useState('')
  const [icon, setIcon] = useState('📦')
  const [busy, setBusy] = useState(false)

  const add = async (e) => {
    e.preventDefault()
    setBusy(true)
    try {
      await api.post('/api/admin/categories', { name, icon, is_active: true })
      setName('')
      toast.success('Category created')
      reload()
    } catch (err) { toast.error(err.message) } finally { setBusy(false) }
  }

  const remove = async (cat) => {
    if (!window.confirm(`Delete category “${cat.name}”?`)) return
    try { await api.del(`/api/admin/categories/${cat.id}`); toast.success('Category deleted'); reload() }
    catch (err) { toast.error(err.message) }
  }

  const toggle = async (cat) => {
    try { await api.patch(`/api/admin/categories/${cat.id}`, { is_active: !cat.is_active }); reload() }
    catch (err) { toast.error(err.message) }
  }

  return (
    <Modal open={open} onClose={onClose} title="Manage categories" width="max-w-lg">
      <form onSubmit={add} className="mb-5 flex gap-2">
        <input className="input !w-16 text-center" value={icon} onChange={(e) => setIcon(e.target.value)} maxLength={2} />
        <input required className="input" placeholder="Category name" value={name} onChange={(e) => setName(e.target.value)} />
        <button className="btn-primary" disabled={busy}>Add</button>
      </form>
      <div className="divide-y divide-slate-100 dark:divide-slate-800">
        {categories.map((c) => (
          <div key={c.id} className="flex items-center gap-3 py-3">
            <span className="text-xl">{c.icon || '📂'}</span>
            <div className="flex-1">
              <p className="text-sm font-semibold">{c.name}</p>
              <p className="text-xs text-slate-400">{c.slug} · {c.is_active ? 'Active' : 'Hidden'}</p>
            </div>
            <button className="btn-ghost !py-1 !px-2 text-xs" onClick={() => toggle(c)}>{c.is_active ? 'Hide' : 'Show'}</button>
            <button className="btn-ghost !p-2 text-rose-500" onClick={() => remove(c)}><Trash2 className="h-4 w-4" /></button>
          </div>
        ))}
        {categories.length === 0 && <p className="py-6 text-center text-sm text-slate-400">No categories yet.</p>}
      </div>
    </Modal>
  )
}
