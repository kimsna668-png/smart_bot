import { useId, useMemo, useState } from 'react'
import { money } from '../lib/api'

export function RevenueChart({ data = [] }) {
  const id = useId()
  const [hover, setHover] = useState(null)
  const width = 760
  const height = 240
  const pad = { l: 42, r: 12, t: 12, b: 28 }
  const max = Math.max(10, ...data.map((d) => d.revenue))
  const stepX = data.length > 1 ? (width - pad.l - pad.r) / (data.length - 1) : 0
  const x = (i) => pad.l + i * stepX
  const y = (v) => pad.t + (height - pad.t - pad.b) * (1 - v / max)

  const line = useMemo(
    () => data.map((d, i) => `${i === 0 ? 'M' : 'L'}${x(i).toFixed(1)},${y(d.revenue).toFixed(1)}`).join(' '),
    [data, max],
  )
  const area = data.length ? `${line} L${x(data.length - 1)},${height - pad.b} L${pad.l},${height - pad.b} Z` : ''
  const ticks = [0, 0.25, 0.5, 0.75, 1]

  if (!data.length) return <p className="py-16 text-center text-sm text-slate-400">No sales data yet.</p>

  return (
    <div className="relative">
      <svg viewBox={`0 0 ${width} ${height}`} className="h-60 w-full" onMouseLeave={() => setHover(null)}>
        <defs>
          <linearGradient id={`grad-${id}`} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#10b981" stopOpacity="0.32" />
            <stop offset="100%" stopColor="#10b981" stopOpacity="0.02" />
          </linearGradient>
        </defs>
        {ticks.map((t) => (
          <g key={t}>
            <line x1={pad.l} x2={width - pad.r} y1={y(max * t)} y2={y(max * t)} stroke="currentColor" className="text-slate-200 dark:text-slate-800" strokeDasharray="4 6" />
            <text x={pad.l - 8} y={y(max * t) + 4} textAnchor="end" className="fill-slate-400 text-[10px]">
              ${Math.round(max * t)}
            </text>
          </g>
        ))}
        <path d={area} fill={`url(#grad-${id})`} />
        <path d={line} fill="none" stroke="#10b981" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" />
        {data.map((d, i) => (
          <g key={d.date}>
            <rect x={x(i) - stepX / 2} y={pad.t} width={Math.max(stepX, 12)} height={height - pad.t - pad.b} fill="transparent" onMouseEnter={() => setHover({ ...d, x: x(i), y: y(d.revenue) })} />
          </g>
        ))}
        {hover && (
          <>
            <circle cx={hover.x} cy={hover.y} r="4.5" fill="#10b981" stroke="#fff" strokeWidth="2" />
            <line x1={hover.x} x2={hover.x} y1={pad.t} y2={height - pad.b} stroke="#10b981" strokeWidth="1" strokeDasharray="3 4" opacity="0.5" />
          </>
        )}
        {data.map((d, i) => (
          (i === 0 || i === data.length - 1 || i === Math.floor(data.length / 2)) && (
            <text key={`lbl-${d.date}`} x={x(i)} y={height - 8} textAnchor="middle" className="fill-slate-400 text-[10px]">
              {d.date.slice(5)}
            </text>
          )
        ))}
      </svg>
      {hover && (
        <div className="pointer-events-none absolute left-1/2 top-0 -translate-x-1/2 rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs shadow-lg dark:border-slate-700 dark:bg-slate-900">
          <p className="font-semibold">{hover.date}</p>
          <p className="text-brand-600">{money(hover.revenue)} · {hover.orders} orders</p>
        </div>
      )}
    </div>
  )
}

export function TopProductBars({ items = [] }) {
  const max = Math.max(1, ...items.map((i) => i.revenue))
  if (!items.length) return <p className="py-10 text-center text-sm text-slate-400">No product sales yet.</p>
  return (
    <div className="space-y-4">
      {items.map((item, idx) => (
        <div key={`${item.sku}-${idx}`}>
          <div className="mb-1 flex items-center justify-between gap-3 text-sm">
            <span className="truncate font-medium">{item.name}</span>
            <span className="shrink-0 text-slate-500">{money(item.revenue)}</span>
          </div>
          <div className="h-2 overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
            <div className="h-full rounded-full bg-brand-500" style={{ width: `${Math.max(4, (item.revenue / max) * 100)}%` }} />
          </div>
          <p className="mt-1 text-[11px] text-slate-400">{item.sku} · {item.quantity} sold</p>
        </div>
      ))}
    </div>
  )
}
