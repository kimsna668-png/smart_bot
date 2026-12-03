import { useEffect, useState } from 'react'
import { KeyRound, Save, ShieldCheck, Store, Truck } from 'lucide-react'
import { api } from '../lib/api'
import { useToast } from '../lib/toast'
import { Spinner } from '../components/ui'

const GROUPS = [
  {
    title: 'Store profile', icon: Store,
    hint: 'Shown in the bot, receipts and admin console.',
    fields: [
      { key: 'store_name', label: 'Store name' },
      { key: 'store_logo', label: 'Logo URL' },
      { key: 'store_phone', label: 'Phone' },
      { key: 'store_email', label: 'Email' },
      { key: 'store_address', label: 'Address' },
      { key: 'support_telegram', label: 'Support Telegram (@username)' },
    ],
  },
  {
    title: 'Commerce & delivery', icon: Truck,
    hint: 'Currency conversion, shipping fees and default language.',
    fields: [
      { key: 'default_currency', label: 'Default currency', type: 'select', options: ['USD', 'KHR'] },
      { key: 'default_language', label: 'Default language', type: 'select', options: ['en', 'km'] },
      { key: 'khr_exchange_rate', label: 'KHR exchange rate (per USD)', type: 'number' },
      { key: 'delivery_fee_usd', label: 'Delivery fee (USD)', type: 'number' },
      { key: 'free_delivery_threshold', label: 'Free delivery over (USD)', type: 'number' },
    ],
  },
]

export default function Settings() {
  const toast = useToast()
  const [data, setData] = useState(null)
  const [form, setForm] = useState({})
  const [saving, setSaving] = useState(false)

  useEffect(() => {
    api.get('/api/admin/settings')
      .then((res) => { setData(res); setForm(res.values || {}) })
      .catch((e) => toast.error(e.message))
  }, [])

  const save = async () => {
    setSaving(true)
    const values = {}
    const editable = new Set(data?.editable || [])
    for (const [k, v] of Object.entries(form)) {
      if (editable.has(k) && v !== data.values?.[k]) values[k] = v === '' ? null : String(v)
    }
    if (Object.keys(values).length === 0) {
      toast.success('No changes to save')
      setSaving(false)
      return
    }
    try {
      const res = await api.put('/api/admin/settings', { values })
      setData({ ...data, values: res.values })
      setForm(res.values)
      toast.success(`Saved ${res.updated.length} setting(s)`)
    } catch (e) { toast.error(e.message) } finally { setSaving(false) }
  }

  if (!data) return <div className="flex justify-center py-24 text-brand-600"><Spinner className="h-8 w-8" /></div>

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 gap-6 xl:grid-cols-3">
        <div className="space-y-6 xl:col-span-2">
          {GROUPS.map((group) => (
            <section key={group.title} className="card p-5">
              <div className="mb-4 flex items-center gap-3">
                <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-50 text-brand-600 dark:bg-brand-500/10 dark:text-brand-300">
                  <group.icon className="h-5 w-5" />
                </span>
                <div>
                  <h2 className="font-bold">{group.title}</h2>
                  <p className="text-xs text-slate-500">{group.hint}</p>
                </div>
              </div>
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                {group.fields.map((f) => (
                  <div key={f.key} className={f.key === 'store_address' ? 'sm:col-span-2' : ''}>
                    <label className="label">{f.label}</label>
                    {f.type === 'select' ? (
                      <select className="input" value={form[f.key] ?? ''} onChange={(e) => setForm({ ...form, [f.key]: e.target.value })}>
                        {f.options.map((o) => <option key={o} value={o}>{o}</option>)}
                      </select>
                    ) : (
                      <input className="input" type={f.type || 'text'} value={form[f.key] ?? ''}
                        onChange={(e) => setForm({ ...form, [f.key]: e.target.value })} />
                    )}
                  </div>
                ))}
              </div>
            </section>
          ))}

          <div className="flex justify-end">
            <button className="btn-primary" disabled={saving} onClick={save}>
              {saving ? <Spinner className="h-4 w-4" /> : <><Save className="h-4 w-4" /> Save settings</>}
            </button>
          </div>
        </div>

        <div className="space-y-6">
          <section className="card p-5">
            <div className="mb-3 flex items-center gap-2">
              <ShieldCheck className="h-5 w-5 text-brand-600" />
              <h2 className="font-bold">ABA PayWay</h2>
            </div>
            <div className="space-y-2 text-sm">
              <StatusRow label="Payment mode" ok={data.payment_env.aba_enabled}
                value={data.payment_env.aba_enabled ? 'Live' : 'Test mode (QR not connected)'} />
              <StatusRow label="Merchant ID" ok={data.payment_env.merchant_id_configured}
                value={data.payment_env.merchant_id_configured ? 'Configured' : 'Not set'} />
              <StatusRow label="API key" ok={data.payment_env.api_key_configured}
                value={data.payment_env.api_key_configured ? 'Configured' : 'Not set'} />
              <div className="flex items-center justify-between rounded-lg bg-slate-50 px-3 py-2 dark:bg-slate-800/60">
                <span className="text-xs font-semibold text-slate-500">Environment</span>
                <span className="text-xs font-bold uppercase">{data.payment_env.environment}</span>
              </div>
            </div>
            <p className="mt-3 rounded-lg bg-amber-50 px-3 py-2 text-[11px] leading-relaxed text-amber-700 dark:bg-amber-500/10 dark:text-amber-300">
              Credentials are read from environment variables only (<code>ABA_MERCHANT_ID</code>, <code>ABA_API_KEY</code>) and are never stored in the database or returned by the API.
            </p>
          </section>

          <section className="card p-5">
            <div className="mb-3 flex items-center gap-2">
              <KeyRound className="h-5 w-5 text-slate-500" />
              <h2 className="font-bold">Admin security</h2>
            </div>
            <ul className="space-y-2 text-xs text-slate-500">
              <li>• JWT sessions expire after {import.meta.env.VITE_TOKEN_TTL || '8 hours'}.</li>
              <li>• Login is rate-limited against brute force.</li>
              <li>• Every change is written to the audit log with the admin email.</li>
              <li>• Change your password from the API: <code>POST /api/auth/change-password</code>.</li>
            </ul>
          </section>

          <section className="card p-5">
            <h2 className="mb-2 font-bold">Other editable keys</h2>
            <p className="text-xs text-slate-500">
              {data.editable.filter((k) => !GROUPS.flatMap((g) => g.fields.map((f) => f.key)).includes(k)).join(', ') || 'None'}
            </p>
          </section>
        </div>
      </div>
    </div>
  )
}

function StatusRow({ label, ok, value }) {
  return (
    <div className="flex items-center justify-between rounded-lg bg-slate-50 px-3 py-2 dark:bg-slate-800/60">
      <span className="text-xs font-semibold text-slate-500">{label}</span>
      <span className={`badge ${ok ? 'bg-brand-100 text-brand-700 dark:bg-brand-500/10 dark:text-brand-300' : 'bg-amber-100 text-amber-700 dark:bg-amber-500/10 dark:text-amber-300'}`}>
        {value}
      </span>
    </div>
  )
}
