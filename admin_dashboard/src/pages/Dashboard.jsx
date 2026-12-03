import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  BadgeDollarSign, Boxes, CircleAlert, PackageCheck, ShoppingCart, TrendingUp,
  Users, Wallet,
} from 'lucide-react'
import { api, dateTime, money } from '../lib/api'
import { StatCard } from '../components/StatCard'
import { RevenueChart, TopProductBars } from '../components/Charts'
import { StatusBadge } from '../components/StatusBadge'
import { Spinner } from '../components/ui'

export default function Dashboard() {
  const [data, setData] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    api.get('/api/admin/dashboard?days=14').then(setData).catch((e) => setError(e.message))
  }, [])

  if (error) return <div className="card p-6 text-sm text-rose-600">{error}</div>
  if (!data) return <div className="flex justify-center py-24 text-brand-600"><Spinner className="h-8 w-8" /></div>

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard label="Total sales" value={money(data.total_sales)} icon={BadgeDollarSign} tone="brand" hint="All paid orders" />
        <StatCard label="Today's sales" value={money(data.today_sales)} icon={TrendingUp} tone="blue" hint="Since 00:00 UTC" />
        <StatCard label="Total orders" value={data.total_orders} icon={ShoppingCart} tone="violet" hint={`${data.pending_orders} in progress`} />
        <StatCard label="Customers" value={data.total_customers} icon={Users} tone="amber" hint="Telegram accounts" />
        <StatCard label="Pending orders" value={data.pending_orders} icon={CircleAlert} tone="amber" />
        <StatCard label="Completed" value={data.completed_orders} icon={PackageCheck} tone="brand" />
        <StatCard label="Products" value={data.total_products} icon={Boxes} tone="violet" hint={`${data.low_stock_products} low stock`} />
        <StatCard label="Low stock" value={data.low_stock_products} icon={Wallet} tone="rose" hint="Needs restocking" />
      </div>

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-3">
        <section className="card p-5 xl:col-span-2">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h2 className="font-bold">Revenue overview</h2>
              <p className="text-xs text-slate-500">Paid order value · last 14 days</p>
            </div>
            <span className="badge bg-brand-50 text-brand-700 dark:bg-brand-500/10 dark:text-brand-300">USD</span>
          </div>
          <RevenueChart data={data.revenue_series} />
        </section>

        <section className="card p-5">
          <h2 className="font-bold">Order status</h2>
          <p className="mb-4 text-xs text-slate-500">Distribution across all orders</p>
          <div className="space-y-2">
            {Object.entries(data.status_counts).length === 0 && <p className="py-8 text-center text-sm text-slate-400">No orders yet.</p>}
            {Object.entries(data.status_counts).map(([status, count]) => (
              <div key={status} className="flex items-center justify-between rounded-xl px-1 py-1.5">
                <StatusBadge status={status} />
                <span className="text-sm font-bold">{count}</span>
              </div>
            ))}
          </div>
        </section>
      </div>

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-3">
        <section className="card overflow-hidden xl:col-span-2">
          <div className="flex items-center justify-between px-5 py-4">
            <div>
              <h2 className="font-bold">Recent orders</h2>
              <p className="text-xs text-slate-500">Latest activity in your store</p>
            </div>
            <Link to="/orders" className="text-xs font-bold text-brand-600 hover:underline">View all</Link>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead className="bg-slate-50 dark:bg-slate-800/50">
                <tr>
                  <th className="th">Order</th><th className="th">Customer</th><th className="th">Status</th>
                  <th className="th">Total</th><th className="th">Date</th>
                </tr>
              </thead>
              <tbody>
                {data.recent_orders.map((o) => (
                  <tr key={o.id} className="table-row">
                    <td className="td font-semibold">#{o.order_number}</td>
                    <td className="td">{o.customer_name}</td>
                    <td className="td"><StatusBadge status={o.status} /></td>
                    <td className="td font-semibold">{money(o.total)}</td>
                    <td className="td text-slate-500">{dateTime(o.created_at)}</td>
                  </tr>
                ))}
                {data.recent_orders.length === 0 && (
                  <tr><td colSpan="5" className="td py-10 text-center text-slate-400">No orders yet.</td></tr>
                )}
              </tbody>
            </table>
          </div>
        </section>

        <section className="card p-5">
          <h2 className="font-bold">Top products</h2>
          <p className="mb-4 text-xs text-slate-500">By revenue in the selected period</p>
          <TopProductBars items={data.top_products} />
        </section>
      </div>
    </div>
  )
}
