import { useEffect, useState } from 'react'
import { CreditCard, QrCode, RefreshCcw, Search, ShieldCheck, Undo2 } from 'lucide-react'
import { api, dateTime, money } from '../lib/api'
import { useToast } from '../lib/toast'
import { Modal, Pagination, Spinner } from '../components/ui'
import { StatusBadge } from '../components/StatusBadge'

const STATUSES = ['pending', 'paid', 'failed', 'expired', 'refunded', 'partially_refunded']
const COUNT_TONE = {
  pending: 'bg-amber-50 text-amber-700 dark:bg-amber-500/10 dark:text-amber-300',
  paid: 'bg-brand-50 text-brand-700 dark:bg-brand-500/10 dark:text-brand-300',
  failed: 'bg-rose-50 text-rose-700 dark:bg-rose-500/10 dark:text-rose-300',
  expired: 'bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300',
  refunded: 'bg-fuchsia-50 text-fuchsia-700 dark:bg-fuchsia-500/10 dark:text-fuchsia-300',
  partially_refunded: 'bg-violet-50 text-violet-700 dark:bg-violet-500/10 dark:text-violet-300',
}

export default function Payments() {
  const toast = useToast()
  const [data, setData] = useState({ items: [], total: 0, page: 1, pages: 1, counts: {} })
  const [page, setPage] = useState(1)
  const [status, setStatus] = useState('')
  const [search, setSearch] = useState('')
  const [loading, setLoading] = useState(true)
  const [selected, setSelected] = useState(null)
  const [busy, setBusy] = useState(false)

  const load = () => {
    setLoading(true)
    const q = new URLSearchParams({ page, per_page: 20 })
    if (status) q.set('status', status)
    if (search) q.set('search', search)
    api.get(`/api/admin/payments?${q}`)
      .then(setData)
      .catch((e) => toast.error(e.message))
      .finally(() => setLoading(false))
  }

  useEffect(load, [page, status])

  const open = async (id) => {
    try { setSelected(await api.get(`/api/admin/payments/${id}`)) }
    catch (e) { toast.error(e.message) }
  }

  const verify = async (id) => {
    setBusy(true)
    try {
      const res = await api.post(`/api/admin/payments/${id}/verify`)
      toast.success(`Verification result: ${res.result}`)
      if (selected) setSelected(await api.get(`/api/admin/payments/${id}`))
      load()
    } catch (e) { toast.error(e.message) } finally { setBusy(false) }
  }

  const refund = async (id, amount) => {
    setBusy(true)
    try {
      const res = await api.post(`/api/admin/payments/${id}/refund`, { amount })
      toast.success(`Refunded ${res.refunded} ${selected?.currency || ''}`)
      setSelected(await api.get(`/api/admin/payments/${id}`))
      load()
    } catch (e) { toast.error(e.message) } finally { setBusy(false) }
  }

  return (
    <div className="space-y-5">
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 xl:grid-cols-6">
        {STATUSES.map((s) => (
          <button key={s}
            onClick={() => { setStatus(status === s ? '' : s); setPage(1) }}
            className={`card p-4 text-left transition ${status === s ? 'ring-2 ring-brand-500' : 'hover:border-brand-300'}`}>
            <span className={`badge ${COUNT_TONE[s]}`}>{s.replaceAll('_', ' ')}</span>
            <p className="mt-2 text-xl font-extrabold">{data.counts?.[s] ?? 0}</p>
          </button>
        ))}
      </div>

      <div className="flex flex-wrap items-center gap-3">
        <div className="relative min-w-[240px] flex-1">
          <Search className="absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input className="input pl-10" placeholder="Search transaction ID / approval code…" value={search}
            onChange={(e) => setSearch(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && (setPage(1), load())} />
        </div>
        {status && <button className="btn-secondary" onClick={() => setStatus('')}>Clear filter</button>}
        <span className="text-sm text-slate-500">{data.total} transactions</span>
      </div>

      <div className="card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead className="bg-slate-50 dark:bg-slate-800/50">
              <tr>
                <th className="th">Transaction</th><th className="th">Order</th><th className="th">Customer</th>
                <th className="th">Amount</th><th className="th">Status</th><th className="th">Created</th>
                <th className="th text-right">Actions</th>
              </tr>
            </thead>
            <tbody>
              {loading && <tr><td colSpan="7" className="py-16 text-center"><Spinner className="h-6 w-6 text-brand-600" /></td></tr>}
              {!loading && data.items.map((p) => (
                <tr key={p.id} className="table-row">
                  <td className="td">
                    <p className="font-mono text-xs">{p.tran_id}</p>
                    <p className="text-[11px] text-slate-400">{p.method}</p>
                  </td>
                  <td className="td font-semibold">#{p.order_number || '—'}</td>
                  <td className="td">{p.customer_name || '—'}</td>
                  <td className="td">
                    <p className="font-semibold">{money(p.amount_usd)}</p>
                    {p.currency !== 'USD' && <p className="text-[11px] text-slate-400">{Number(p.amount).toLocaleString()} {p.currency}</p>}
                  </td>
                  <td className="td"><StatusBadge status={p.status} /></td>
                  <td className="td text-slate-500">{dateTime(p.created_at)}</td>
                  <td className="td">
                    <div className="flex justify-end gap-1">
                      <button className="btn-ghost !p-2" onClick={() => open(p.id)} title="Details"><CreditCard className="h-4 w-4" /></button>
                      <button className="btn-ghost !p-2 text-brand-600" disabled={busy} onClick={() => verify(p.id)} title="Verify with ABA">
                        <ShieldCheck className="h-4 w-4" />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
              {!loading && data.items.length === 0 && (
                <tr><td colSpan="7" className="py-14 text-center text-slate-400">No transactions found.</td></tr>
              )}
            </tbody>
          </table>
        </div>
        <Pagination page={page} pages={data.pages} onChange={setPage} />
      </div>

      <PaymentDetail payment={selected} busy={busy} onClose={() => setSelected(null)} onVerify={verify} onRefund={refund} />
    </div>
  )
}

function PaymentDetail({ payment, busy, onClose, onVerify, onRefund }) {
  const [amount, setAmount] = useState('')
  useEffect(() => setAmount(''), [payment?.id])
  if (!payment) return null

  const remaining = Number(payment.amount) - Number(payment.refunded_amount)
  const refundable = ['paid', 'partially_refunded'].includes(payment.status) && remaining > 0

  return (
    <Modal open={!!payment} onClose={onClose} title="Payment details">
      <div className="space-y-5">
        <div className="flex items-center justify-between">
          <StatusBadge status={payment.status} />
          <p className="text-2xl font-extrabold">{money(payment.amount_usd)}</p>
        </div>

        <dl className="grid grid-cols-1 gap-3 rounded-xl bg-slate-50 p-4 text-sm dark:bg-slate-800/50 sm:grid-cols-2">
          <Field label="Transaction ID" value={<span className="font-mono text-xs">{payment.tran_id}</span>} />
          <Field label="Order" value={`#${payment.order_number || '—'}`} />
          <Field label="Amount" value={`${Number(payment.amount).toLocaleString()} ${payment.currency}`} />
          <Field label="Method" value={payment.method} />
          <Field label="Approval code" value={payment.apv || '—'} />
          <Field label="PayWay status" value={payment.payway_status || '—'} />
          <Field label="Paid at" value={dateTime(payment.paid_at)} />
          <Field label="Expires at" value={dateTime(payment.expires_at)} />
          <Field label="Refunded" value={`${Number(payment.refunded_amount).toLocaleString()} ${payment.currency}`} />
          <Field label="Failure reason" value={payment.failure_reason || '—'} />
        </dl>

        {payment.qr_image_url && (
          <div className="flex items-center gap-4 rounded-xl border border-slate-200 p-4 dark:border-slate-800">
            <img src={payment.qr_image_url} alt="KHQR" className="h-28 w-28 rounded-lg border border-slate-100 object-contain dark:border-slate-800" />
            <div className="text-sm">
              <p className="flex items-center gap-1 font-semibold"><QrCode className="h-4 w-4" /> KHQR code</p>
              <p className="mt-1 text-xs text-slate-400">Stored locally for support and auditing.</p>
            </div>
          </div>
        )}

        <div className="flex flex-wrap items-end gap-2 border-t border-slate-100 pt-4 dark:border-slate-800">
          <button className="btn-secondary" disabled={busy} onClick={() => onVerify(payment.id)}>
            <RefreshCcw className="h-4 w-4" /> Re-verify with PayWay
          </button>
          {refundable && (
            <>
              <input type="number" min="0.01" step="0.01" max={remaining} className="input !w-40"
                placeholder={`Max ${remaining.toFixed(2)}`} value={amount} onChange={(e) => setAmount(e.target.value)} />
              <button className="btn-danger" disabled={busy}
                onClick={() => onRefund(payment.id, amount ? Number(amount) : null)}>
                <Undo2 className="h-4 w-4" /> Refund
              </button>
            </>
          )}
        </div>
        {refundable && <p className="text-xs text-slate-400">Refund amount is in {payment.currency}. Leave empty to refund the full remaining balance.</p>}
      </div>
    </Modal>
  )
}

function Field({ label, value }) {
  return (
    <div>
      <dt className="text-[10px] font-bold uppercase tracking-wider text-slate-400">{label}</dt>
      <dd className="mt-0.5 break-words">{value}</dd>
    </div>
  )
}
