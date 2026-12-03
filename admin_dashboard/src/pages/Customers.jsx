import { useEffect, useState } from 'react'
import { Ban, CheckCircle2, Eye, Search, UserRound } from 'lucide-react'
import { api, dateOnly, dateTime, money } from '../lib/api'
import { useToast } from '../lib/toast'
import { Modal, Pagination, Spinner } from '../components/ui'
import { StatusBadge } from '../components/StatusBadge'

export default function Customers() {
  const toast = useToast()
  const [data, setData] = useState({ items: [], total: 0, page: 1, pages: 1 })
  const [page, setPage] = useState(1)
  const [search, setSearch] = useState('')
  const [loading, setLoading] = useState(true)
  const [detail, setDetail] = useState(null)
  const [busy, setBusy] = useState(false)

  const load = () => {
    setLoading(true)
    const q = new URLSearchParams({ page, per_page: 20 })
    if (search) q.set('search', search)
    api.get(`/api/admin/customers?${q}`)
      .then(setData)
      .catch((e) => toast.error(e.message))
      .finally(() => setLoading(false))
  }

  useEffect(load, [page])

  const open = async (id) => {
    try { setDetail(await api.get(`/api/admin/customers/${id}`)) }
    catch (e) { toast.error(e.message) }
  }

  const patch = async (payload) => {
    setBusy(true)
    try {
      await api.patch(`/api/admin/customers/${detail.customer.id}`, payload)
      toast.success('Customer updated')
      setDetail(await api.get(`/api/admin/customers/${detail.customer.id}`))
      load()
    } catch (e) { toast.error(e.message) } finally { setBusy(false) }
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center gap-3">
        <div className="relative min-w-[240px] flex-1">
          <Search className="absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input className="input pl-10" placeholder="Search name, username, phone, Telegram ID…" value={search}
            onChange={(e) => setSearch(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && (setPage(1), load())} />
        </div>
        <span className="text-sm text-slate-500">{data.total} customers</span>
      </div>

      <div className="card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead className="bg-slate-50 dark:bg-slate-800/50">
              <tr>
                <th className="th">Customer</th><th className="th">Telegram</th><th className="th">Language</th>
                <th className="th">Orders</th><th className="th">Spent</th><th className="th">Joined</th>
                <th className="th">Status</th><th className="th text-right">View</th>
              </tr>
            </thead>
            <tbody>
              {loading && <tr><td colSpan="8" className="py-16 text-center"><Spinner className="h-6 w-6 text-brand-600" /></td></tr>}
              {!loading && data.items.map((c) => (
                <tr key={c.id} className="table-row">
                  <td className="td">
                    <div className="flex items-center gap-3">
                      <span className="flex h-9 w-9 items-center justify-center rounded-full bg-slate-100 text-sm font-bold text-slate-500 dark:bg-slate-800">
                        {(c.first_name || '?').slice(0, 1).toUpperCase()}
                      </span>
                      <div>
                        <p className="font-semibold">{c.first_name} {c.last_name || ''}</p>
                        <p className="text-xs text-slate-400">{c.phone || 'no phone'}</p>
                      </div>
                    </div>
                  </td>
                  <td className="td text-slate-500">@{c.username || c.telegram_id}</td>
                  <td className="td uppercase text-slate-500">{c.language}</td>
                  <td className="td font-semibold">{c.total_orders}</td>
                  <td className="td font-semibold">{money(c.total_spent)}</td>
                  <td className="td text-slate-500">{dateOnly(c.created_at)}</td>
                  <td className="td">
                    <span className={`badge ${c.is_blocked ? 'bg-rose-100 text-rose-700 dark:bg-rose-500/10 dark:text-rose-300' : 'bg-brand-100 text-brand-700 dark:bg-brand-500/10 dark:text-brand-300'}`}>
                      {c.is_blocked ? 'blocked' : 'active'}
                    </span>
                  </td>
                  <td className="td text-right">
                    <button className="btn-ghost !p-2" onClick={() => open(c.id)}><Eye className="h-4 w-4" /></button>
                  </td>
                </tr>
              ))}
              {!loading && data.items.length === 0 && (
                <tr><td colSpan="8" className="py-14 text-center text-slate-400">No customers found.</td></tr>
              )}
            </tbody>
          </table>
        </div>
        <Pagination page={page} pages={data.pages} onChange={setPage} />
      </div>

      <Modal open={!!detail} onClose={() => setDetail(null)} title="Customer profile" width="max-w-3xl">
        {detail && (
          <div className="space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl bg-slate-50 p-4 dark:bg-slate-800/50">
              <div className="flex items-center gap-3">
                <span className="flex h-12 w-12 items-center justify-center rounded-full bg-brand-100 text-lg font-bold text-brand-700 dark:bg-brand-500/10 dark:text-brand-300">
                  <UserRound className="h-6 w-6" />
                </span>
                <div>
                  <p className="font-bold">{detail.customer.first_name} {detail.customer.last_name || ''}</p>
                  <p className="text-xs text-slate-500">@{detail.customer.username || '—'} · ID {detail.customer.telegram_id}</p>
                  <p className="text-xs text-slate-400">Joined {dateOnly(detail.customer.created_at)} · last seen {dateTime(detail.customer.last_seen_at)}</p>
                </div>
              </div>
              <div className="flex gap-2">
                <button className={detail.customer.is_blocked ? 'btn-primary' : 'btn-danger'} disabled={busy}
                  onClick={() => patch({ is_blocked: !detail.customer.is_blocked })}>
                  {detail.customer.is_blocked ? <><CheckCircle2 className="h-4 w-4" /> Unblock</> : <><Ban className="h-4 w-4" /> Block</>}
                </button>
              </div>
            </div>

            <div className="grid grid-cols-3 gap-4">
              <Metric label="Orders" value={detail.customer.total_orders} />
              <Metric label="Total spent" value={money(detail.customer.total_spent)} />
              <Metric label="Phone" value={detail.customer.phone || '—'} small />
            </div>

            <div>
              <p className="label">Order history</p>
              <div className="overflow-hidden rounded-xl border border-slate-200 dark:border-slate-800">
                <table className="w-full text-sm">
                  <thead className="bg-slate-50 dark:bg-slate-800/50">
                    <tr><th className="th">Order</th><th className="th">Status</th><th className="th">Total</th><th className="th">Date</th></tr>
                  </thead>
                  <tbody>
                    {detail.orders.map((o) => (
                      <tr key={o.id} className="table-row">
                        <td className="td font-semibold">#{o.order_number}</td>
                        <td className="td"><StatusBadge status={o.status} /></td>
                        <td className="td">{money(o.total)}</td>
                        <td className="td text-slate-500">{dateTime(o.created_at)}</td>
                      </tr>
                    ))}
                    {detail.orders.length === 0 && (
                      <tr><td colSpan="4" className="py-8 text-center text-slate-400">No orders yet.</td></tr>
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}
      </Modal>
    </div>
  )
}

function Metric({ label, value, small }) {
  return (
    <div className="rounded-xl border border-slate-200 p-3 dark:border-slate-800">
      <p className="text-[10px] font-bold uppercase tracking-wider text-slate-400">{label}</p>
      <p className={`mt-1 font-bold ${small ? 'text-sm' : 'text-lg'}`}>{value}</p>
    </div>
  )
}
