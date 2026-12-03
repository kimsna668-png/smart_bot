import { useEffect, useState } from 'react'
import { Pencil, Plus, TicketPercent, Trash2 } from 'lucide-react'
import { api, dateOnly, money } from '../lib/api'
import { useToast } from '../lib/toast'
import { Modal, Spinner } from '../components/ui'

const EMPTY = {
  code: '', description: '', coupon_type: 'percent', value: 10, min_subtotal: 0,
  max_discount: '', usage_limit: '', per_user_limit: 1,
  starts_at: '', expires_at: '', is_active: true,
}

const toLocalInput = (value) => (value ? new Date(value).toISOString().slice(0, 16) : '')

export default function Promotions() {
  const toast = useToast()
  const [coupons, setCoupons] = useState([])
  const [loading, setLoading] = useState(true)
  const [modal, setModal] = useState(false)
  const [editing, setEditing] = useState(null)
  const [form, setForm] = useState(EMPTY)
  const [saving, setSaving] = useState(false)

  const load = () => {
    setLoading(true)
    api.get('/api/admin/coupons').then(setCoupons).catch((e) => toast.error(e.message)).finally(() => setLoading(false))
  }
  useEffect(load, [])

  const openCreate = () => { setEditing(null); setForm({ ...EMPTY }); setModal(true) }
  const openEdit = (c) => {
    setEditing(c)
    setForm({
      ...EMPTY, ...c,
      max_discount: c.max_discount ?? '', usage_limit: c.usage_limit ?? '',
      starts_at: toLocalInput(c.starts_at), expires_at: toLocalInput(c.expires_at),
    })
    setModal(true)
  }

  const submit = async (e) => {
    e.preventDefault()
    setSaving(true)
    const payload = {
      ...form,
      code: form.code.trim().toUpperCase(),
      value: Number(form.value),
      min_subtotal: Number(form.min_subtotal || 0),
      max_discount: form.max_discount === '' ? null : Number(form.max_discount),
      usage_limit: form.usage_limit === '' ? null : Number(form.usage_limit),
      per_user_limit: Number(form.per_user_limit || 1),
      starts_at: form.starts_at ? new Date(form.starts_at).toISOString() : null,
      expires_at: form.expires_at ? new Date(form.expires_at).toISOString() : null,
    }
    try {
      if (editing) {
        const { code, ...rest } = payload
        await api.patch(`/api/admin/coupons/${editing.id}`, rest)
        toast.success('Coupon updated')
      } else {
        await api.post('/api/admin/coupons', payload)
        toast.success('Coupon created')
      }
      setModal(false)
      load()
    } catch (err) { toast.error(err.message) } finally { setSaving(false) }
  }

  const toggle = async (c) => {
    try { await api.patch(`/api/admin/coupons/${c.id}`, { is_active: !c.is_active }); load() }
    catch (e) { toast.error(e.message) }
  }

  const remove = async (c) => {
    if (!window.confirm(`Deactivate coupon “${c.code}”? Codes used by customers are disabled instead of deleted.`)) return
    try { await api.del(`/api/admin/coupons/${c.id}`); toast.success('Coupon deactivated'); load() }
    catch (e) { toast.error(e.message) }
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-sm text-slate-500">{coupons.filter((c) => c.is_active).length} active campaigns</p>
        </div>
        <button className="btn-primary" onClick={openCreate}><Plus className="h-4 w-4" /> New coupon</button>
      </div>

      {loading ? (
        <div className="flex justify-center py-24 text-brand-600"><Spinner className="h-8 w-8" /></div>
      ) : coupons.length === 0 ? (
        <div className="card flex flex-col items-center gap-3 py-16 text-center">
          <TicketPercent className="h-10 w-10 text-slate-300 dark:text-slate-700" />
          <p className="font-semibold">No coupons yet</p>
          <p className="max-w-sm text-sm text-slate-400">Create a percentage or fixed discount to drive repeat purchases.</p>
          <button className="btn-primary" onClick={openCreate}><Plus className="h-4 w-4" /> Create coupon</button>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-2 xl:grid-cols-3">
          {coupons.map((c) => {
            const expired = c.expires_at && new Date(c.expires_at) < new Date()
            return (
              <div key={c.id} className={`card relative overflow-hidden p-5 ${!c.is_active || expired ? 'opacity-60' : ''}`}>
                <div className="absolute -right-6 -top-6 h-24 w-24 rotate-12 rounded-2xl bg-brand-500/10" />
                <div className="relative flex items-start justify-between">
                  <div>
                    <span className="badge bg-brand-50 text-brand-700 dark:bg-brand-500/10 dark:text-brand-300">
                      {c.coupon_type === 'percent' ? 'Percentage' : 'Fixed'}
                    </span>
                    <p className="mt-2 font-mono text-lg font-extrabold tracking-wide">{c.code}</p>
                    <p className="text-xs text-slate-500">{c.description || 'No description'}</p>
                  </div>
                  <p className="text-xl font-extrabold text-brand-600">
                    {c.coupon_type === 'percent' ? `${Number(c.value)}%` : money(c.value)}
                  </p>
                </div>

                <dl className="relative mt-4 grid grid-cols-2 gap-2 text-xs">
                  <Info label="Min spend" value={money(c.min_subtotal)} />
                  <Info label="Max discount" value={c.max_discount ? money(c.max_discount) : '—'} />
                  <Info label="Used" value={`${c.used_count}${c.usage_limit ? ` / ${c.usage_limit}` : ''}`} />
                  <Info label="Per user" value={c.per_user_limit} />
                  <Info label="Starts" value={c.starts_at ? dateOnly(c.starts_at) : 'now'} />
                  <Info label="Expires" value={c.expires_at ? dateOnly(c.expires_at) : '∞'} />
                </dl>

                <div className="relative mt-4 flex items-center justify-between border-t border-slate-100 pt-3 dark:border-slate-800">
                  <span className={`badge ${c.is_active && !expired ? 'bg-brand-100 text-brand-700 dark:bg-brand-500/10 dark:text-brand-300' : 'bg-slate-100 text-slate-500 dark:bg-slate-800 dark:text-slate-400'}`}>
                    {expired ? 'expired' : c.is_active ? 'active' : 'paused'}
                  </span>
                  <div className="flex gap-1">
                    <button className="btn-ghost !py-1 !px-2 text-xs" onClick={() => toggle(c)}>{c.is_active ? 'Pause' : 'Resume'}</button>
                    <button className="btn-ghost !p-2" onClick={() => openEdit(c)}><Pencil className="h-4 w-4" /></button>
                    <button className="btn-ghost !p-2 text-rose-500" onClick={() => remove(c)}><Trash2 className="h-4 w-4" /></button>
                  </div>
                </div>
              </div>
            )
          })}
        </div>
      )}

      <Modal open={modal} onClose={() => setModal(false)} title={editing ? `Edit · ${editing.code}` : 'New coupon'}>
        <form onSubmit={submit} className="space-y-4">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div><label className="label">Code *</label><input required className="input font-mono uppercase" value={form.code} onChange={(e) => setForm({ ...form, code: e.target.value.toUpperCase() })} /></div>
            <div>
              <label className="label">Type</label>
              <select className="input" value={form.coupon_type} onChange={(e) => setForm({ ...form, coupon_type: e.target.value })}>
                <option value="percent">Percentage (%)</option>
                <option value="fixed">Fixed amount (USD)</option>
              </select>
            </div>
            <div><label className="label">Value *</label><input required type="number" min="0.01" step="0.01" className="input" value={form.value} onChange={(e) => setForm({ ...form, value: e.target.value })} /></div>
            <div><label className="label">Minimum subtotal</label><input type="number" min="0" step="0.01" className="input" value={form.min_subtotal} onChange={(e) => setForm({ ...form, min_subtotal: e.target.value })} /></div>
            <div><label className="label">Max discount (optional)</label><input type="number" min="0" step="0.01" className="input" value={form.max_discount} onChange={(e) => setForm({ ...form, max_discount: e.target.value })} /></div>
            <div><label className="label">Total usage limit</label><input type="number" min="1" className="input" placeholder="Unlimited" value={form.usage_limit} onChange={(e) => setForm({ ...form, usage_limit: e.target.value })} /></div>
            <div><label className="label">Per-user limit</label><input type="number" min="1" className="input" value={form.per_user_limit} onChange={(e) => setForm({ ...form, per_user_limit: e.target.value })} /></div>
            <div><label className="label">Starts at</label><input type="datetime-local" className="input" value={form.starts_at} onChange={(e) => setForm({ ...form, starts_at: e.target.value })} /></div>
            <div><label className="label">Expires at</label><input type="datetime-local" className="input" value={form.expires_at} onChange={(e) => setForm({ ...form, expires_at: e.target.value })} /></div>
            <label className="flex items-center gap-2 self-end text-sm font-medium">
              <input type="checkbox" className="h-4 w-4 rounded border-slate-300 text-brand-600" checked={!!form.is_active} onChange={(e) => setForm({ ...form, is_active: e.target.checked })} />
              Active
            </label>
          </div>
          <div><label className="label">Description</label><textarea rows="2" className="input" value={form.description || ''} onChange={(e) => setForm({ ...form, description: e.target.value })} /></div>

          <div className="flex justify-end gap-2 border-t border-slate-100 pt-4 dark:border-slate-800">
            <button type="button" className="btn-secondary" onClick={() => setModal(false)}>Cancel</button>
            <button className="btn-primary" disabled={saving}>{saving ? <Spinner className="h-4 w-4" /> : 'Save coupon'}</button>
          </div>
        </form>
      </Modal>
    </div>
  )
}

function Info({ label, value }) {
  return (
    <div>
      <dt className="text-[10px] font-bold uppercase tracking-wider text-slate-400">{label}</dt>
      <dd className="font-semibold">{value}</dd>
    </div>
  )
}
