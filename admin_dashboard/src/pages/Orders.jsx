import { useEffect, useState } from 'react'
import {
  CheckCircle2, Download, Eye, RefreshCw, Search, ShieldCheck, Truck, Zap,
} from 'lucide-react'
import { api, dateTime, money } from '../lib/api'
import { useToast } from '../lib/toast'
import { Modal, Pagination, Spinner } from '../components/ui'
import { StatusBadge } from '../components/StatusBadge'

const STATUSES = [
  'pending', 'waiting_for_payment', 'paid', 'confirmed', 'processing',
  'packing', 'shipping', 'completed', 'cancelled', 'refunded', 'payment_failed',
]
const DELIVERY_STATUSES = ['pending', 'assigned', 'picked_up', 'in_transit', 'delivered', 'failed']

export default function Orders() {
  const toast = useToast()
  const [data, setData] = useState({ items: [], total: 0, page: 1, pages: 1 })
  const [page, setPage] = useState(1)
  const [status, setStatus] = useState('')
  const [search, setSearch] = useState('')
  const [dateFrom, setDateFrom] = useState('')
  const [dateTo, setDateTo] = useState('')
  const [loading, setLoading] = useState(true)
  const [selected, setSelected] = useState(null)
  const [busy, setBusy] = useState(false)

  const load = () => {
    setLoading(true)
    const q = new URLSearchParams({ page, per_page: 20 })
    if (status) q.set('status', status)
    if (search) q.set('search', search)
    if (dateFrom) q.set('date_from', dateFrom)
    if (dateTo) q.set('date_to', dateTo)
    api.get(`/api/admin/orders?${q}`)
      .then(setData)
      .catch((e) => toast.error(e.message))
      .finally(() => setLoading(false))
  }

  useEffect(load, [page, status, dateFrom, dateTo])

  const openOrder = async (id) => {
    try {
      setSelected(await api.get(`/api/admin/orders/${id}`))
    } catch (e) { toast.error(e.message) }
  }

  const refreshSelected = async () => {
    if (!selected) return
    const fresh = await api.get(`/api/admin/orders/${selected.id}`)
    setSelected(fresh)
    load()
  }

  const updateStatus = async (payload) => {
    setBusy(true)
    try {
      await api.patch(`/api/admin/orders/${selected.id}/status`, payload)
      toast.success('Order status updated')
      await refreshSelected()
    } catch (e) { toast.error(e.message) } finally { setBusy(false) }
  }

  const saveDelivery = async (payload) => {
    setBusy(true)
    try {
      await api.patch(`/api/admin/orders/${selected.id}/delivery`, payload)
      toast.success('Delivery updated')
      await refreshSelected()
    } catch (e) { toast.error(e.message) } finally { setBusy(false) }
  }

  const verifyPayment = async (paymentId) => {
    setBusy(true)
    try {
      const res = await api.post(`/api/admin/payments/${paymentId}/verify`)
      toast.success(`Verification result: ${res.result}`)
      await refreshSelected()
    } catch (e) { toast.error(e.message) } finally { setBusy(false) }
  }

  const simulatePayment = async () => {
    if (!window.confirm('Simulate a successful payment? Only works outside production with ABA disabled.')) return
    setBusy(true)
    try {
      await api.post(`/api/admin/orders/${selected.id}/simulate-payment`, {})
      toast.success('Payment simulated — order marked paid')
      await refreshSelected()
    } catch (e) { toast.error(e.message) } finally { setBusy(false) }
  }

  const exportXlsx = async () => {
    try {
      await api.download(`/api/admin/orders/export${status ? `?status=${status}` : ''}`, 'smartshop-orders.xlsx')
    } catch (e) { toast.error(e.message) }
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center gap-3">
        <div className="relative min-w-[220px] flex-1">
          <Search className="absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input className="input pl-10" placeholder="Search order number, customer, phone…" value={search}
            onChange={(e) => setSearch(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && (setPage(1), load())} />
        </div>
        <select className="input !w-auto" value={status} onChange={(e) => { setStatus(e.target.value); setPage(1) }}>
          <option value="">All statuses</option>
          {STATUSES.map((s) => <option key={s} value={s}>{s.replaceAll('_', ' ')}</option>)}
        </select>
        <input type="date" className="input !w-auto" value={dateFrom} onChange={(e) => { setDateFrom(e.target.value); setPage(1) }} />
        <input type="date" className="input !w-auto" value={dateTo} onChange={(e) => { setDateTo(e.target.value); setPage(1) }} />
        <button className="btn-secondary" onClick={exportXlsx}><Download className="h-4 w-4" /> Export</button>
      </div>

      <div className="card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead className="bg-slate-50 dark:bg-slate-800/50">
              <tr>
                <th className="th">Order</th><th className="th">Customer</th><th className="th">Items</th>
                <th className="th">Status</th><th className="th">Payment</th><th className="th">Total</th>
                <th className="th">Date</th><th className="th text-right">View</th>
              </tr>
            </thead>
            <tbody>
              {loading && <tr><td colSpan="8" className="py-16 text-center"><Spinner className="h-6 w-6 text-brand-600" /></td></tr>}
              {!loading && data.items.map((o) => (
                <tr key={o.id} className="table-row">
                  <td className="td font-semibold">#{o.order_number}</td>
                  <td className="td">
                    <p>{o.customer_name}</p>
                    <p className="text-xs text-slate-400">{o.phone}</p>
                  </td>
                  <td className="td text-slate-500">{o.items.reduce((n, i) => n + i.quantity, 0)}</td>
                  <td className="td"><StatusBadge status={o.status} /></td>
                  <td className="td"><StatusBadge status={o.payments[0]?.status || 'pending'} /></td>
                  <td className="td font-semibold">
                    {money(o.total)}
                    {o.currency === 'KHR' && <span className="ml-1 text-[10px] text-slate-400">KHR</span>}
                  </td>
                  <td className="td text-slate-500">{dateTime(o.created_at)}</td>
                  <td className="td text-right">
                    <button className="btn-ghost !p-2" onClick={() => openOrder(o.id)}><Eye className="h-4 w-4" /></button>
                  </td>
                </tr>
              ))}
              {!loading && data.items.length === 0 && (
                <tr><td colSpan="8" className="py-14 text-center text-slate-400">No orders match these filters.</td></tr>
              )}
            </tbody>
          </table>
        </div>
        <Pagination page={page} pages={data.pages} onChange={setPage} />
      </div>

      <OrderDetail
        order={selected}
        busy={busy}
        onClose={() => setSelected(null)}
        onStatus={updateStatus}
        onDelivery={saveDelivery}
        onVerify={verifyPayment}
        onSimulate={simulatePayment}
      />
    </div>
  )
}

function OrderDetail({ order, busy, onClose, onStatus, onDelivery, onVerify, onSimulate }) {
  const [status, setStatus] = useState('')
  const [note, setNote] = useState('')
  const [courier, setCourier] = useState('')
  const [tracking, setTracking] = useState('')
  const [deliveryStatus, setDeliveryStatus] = useState('pending')

  useEffect(() => {
    if (!order) return
    setStatus(order.status)
    setNote('')
    setCourier(order.delivery?.courier || '')
    setTracking(order.delivery?.tracking_number || '')
    setDeliveryStatus(order.delivery?.status || 'pending')
  }, [order?.id, order?.status, order?.delivery?.status])

  if (!order) return null
  const payment = order.payments[0]

  return (
    <Modal open={!!order} onClose={onClose} title={`Order #${order.order_number}`} width="max-w-3xl">
      <div className="space-y-6">
        <div className="flex flex-wrap items-center gap-3">
          <StatusBadge status={order.status} />
          <span className="text-xs text-slate-500">Placed {dateTime(order.created_at)}</span>
          {order.paid_at && <span className="text-xs text-brand-600">Paid {dateTime(order.paid_at)}</span>}
        </div>

        <div className="grid grid-cols-1 gap-4 rounded-xl bg-slate-50 p-4 text-sm dark:bg-slate-800/50 sm:grid-cols-2">
          <div>
            <p className="label">Customer</p>
            <p className="font-semibold">{order.customer_name}</p>
            <p className="text-slate-500">{order.phone}</p>
            {order.user && <p className="text-xs text-slate-400">@{order.user.username || order.user.telegram_id}</p>}
          </div>
          <div>
            <p className="label">Delivery address</p>
            <p>{order.address_line || '—'}</p>
            <p className="text-slate-500">{order.province || ''}</p>
            {order.notes && <p className="mt-1 text-xs text-amber-600">📝 {order.notes}</p>}
          </div>
        </div>

        <div className="overflow-hidden rounded-xl border border-slate-200 dark:border-slate-800">
          <table className="w-full text-sm">
            <thead className="bg-slate-50 dark:bg-slate-800/50">
              <tr><th className="th">Item</th><th className="th">SKU</th><th className="th">Qty</th><th className="th">Price</th><th className="th text-right">Total</th></tr>
            </thead>
            <tbody>
              {order.items.map((i) => (
                <tr key={i.id} className="table-row">
                  <td className="td">{i.product_name}</td>
                  <td className="td text-slate-400">{i.sku}</td>
                  <td className="td">{i.quantity}</td>
                  <td className="td">{money(i.unit_price)}</td>
                  <td className="td text-right font-semibold">{money(i.line_total)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div className="rounded-xl border border-slate-200 p-4 dark:border-slate-800">
            <p className="label">Totals</p>
            <dl className="space-y-1 text-sm">
              <Row label="Subtotal" value={money(order.subtotal)} />
              <Row label="Discount" value={`−${money(order.discount_total)}`} />
              <Row label="Delivery" value={money(order.delivery_fee)} />
              <div className="flex justify-between border-t border-slate-100 pt-1 font-bold dark:border-slate-800">
                <dt>Total</dt><dd>{money(order.total)} {order.currency !== 'USD' ? order.currency : ''}</dd>
              </div>
            </dl>
            {order.coupon_code && <p className="mt-2 text-xs text-brand-600">🎟️ Coupon {order.coupon_code}</p>}
          </div>

          <div className="rounded-xl border border-slate-200 p-4 dark:border-slate-800">
            <p className="label">Payment</p>
            {payment ? (
              <div className="space-y-2 text-sm">
                <div className="flex items-center justify-between">
                  <StatusBadge status={payment.status} />
                  <span className="font-semibold">{money(payment.amount_usd)}</span>
                </div>
                <p className="truncate text-xs text-slate-400">Tran: {payment.tran_id}</p>
                <p className="text-xs text-slate-400">Method: {payment.method} · {payment.currency}</p>
                <div className="flex flex-wrap gap-2 pt-1">
                  <button className="btn-secondary !py-1.5 !text-xs" disabled={busy} onClick={() => onVerify(payment.id)}>
                    <ShieldCheck className="h-3.5 w-3.5" /> Verify
                  </button>
                  {payment.status !== 'paid' && (
                    <button className="btn-primary !py-1.5 !text-xs" disabled={busy} onClick={onSimulate}>
                      <Zap className="h-3.5 w-3.5" /> Simulate
                    </button>
                  )}
                </div>
              </div>
            ) : (
              <p className="text-sm text-slate-400">No payment created yet.</p>
            )}
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 p-4 dark:border-slate-800">
          <p className="label flex items-center gap-1"><RefreshCw className="h-3.5 w-3.5" /> Update status</p>
          <div className="flex flex-wrap items-end gap-3">
            <div className="flex-1">
              <select className="input" value={status} onChange={(e) => setStatus(e.target.value)}>
                {STATUSES.map((s) => <option key={s} value={s}>{s.replaceAll('_', ' ')}</option>)}
              </select>
            </div>
            <input className="input flex-1" placeholder="Note / reason (optional)" value={note} onChange={(e) => setNote(e.target.value)} />
            <button className="btn-primary" disabled={busy}
              onClick={() => onStatus({ status, note: note || null, reason: note || null })}>
              <CheckCircle2 className="h-4 w-4" /> Apply
            </button>
          </div>
        </div>

        {order.delivery && (
          <div className="rounded-xl border border-slate-200 p-4 dark:border-slate-800">
            <p className="label flex items-center gap-1"><Truck className="h-3.5 w-3.5" /> Delivery</p>
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
              <input className="input" placeholder="Courier" value={courier} onChange={(e) => setCourier(e.target.value)} />
              <input className="input" placeholder="Tracking number" value={tracking} onChange={(e) => setTracking(e.target.value)} />
              <select className="input" value={deliveryStatus} onChange={(e) => setDeliveryStatus(e.target.value)}>
                {DELIVERY_STATUSES.map((s) => <option key={s} value={s}>{s.replaceAll('_', ' ')}</option>)}
              </select>
            </div>
            <button className="btn-secondary mt-3" disabled={busy}
              onClick={() => onDelivery({ courier, tracking_number: tracking, status: deliveryStatus })}>
              Save delivery
            </button>
          </div>
        )}
      </div>
    </Modal>
  )
}

function Row({ label, value }) {
  return (
    <div className="flex justify-between">
      <dt className="text-slate-500">{label}</dt><dd>{value}</dd>
    </div>
  )
}
