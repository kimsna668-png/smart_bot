import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Eye, EyeOff, Lock, Mail, ShieldCheck, Store } from 'lucide-react'
import { useAuth } from '../lib/auth'
import { Spinner } from '../components/ui'

export default function Login() {
  const { admin, login } = useAuth()
  const navigate = useNavigate()
  const [email, setEmail] = useState('admin@smartshop.local')
  const [password, setPassword] = useState('')
  const [show, setShow] = useState(false)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    if (admin) navigate('/', { replace: true })
  }, [admin, navigate])

  const submit = async (e) => {
    e.preventDefault()
    setBusy(true)
    setError('')
    try {
      await login(email, password)
      navigate('/', { replace: true })
    } catch (err) {
      setError(err.message || 'Login failed')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="flex min-h-screen bg-slate-950">
      <div className="relative hidden flex-1 flex-col justify-between overflow-hidden p-12 lg:flex">
        <div className="absolute inset-0 bg-[radial-gradient(circle_at_20%_20%,rgba(16,185,129,.25),transparent_45%),radial-gradient(circle_at_80%_80%,rgba(14,116,144,.22),transparent_45%)]" />
        <div className="relative flex items-center gap-3 text-white">
          <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-brand-500 text-slate-950"><Store className="h-6 w-6" /></span>
          <span className="text-xl font-extrabold tracking-tight">SmartShop</span>
        </div>
        <div className="relative max-w-lg">
          <p className="mb-4 inline-flex items-center gap-2 rounded-full border border-white/10 bg-white/5 px-3 py-1 text-xs font-semibold text-brand-300">
            <ShieldCheck className="h-3.5 w-3.5" /> ABA PayWay verified payments
          </p>
          <h1 className="text-4xl font-extrabold leading-tight tracking-tight text-white">
            Run your Telegram store with confidence.
          </h1>
          <p className="mt-4 text-slate-400">
            Catalogue, orders, KHQR payments and fulfilment — one clean console for your whole shop.
          </p>
          <div className="mt-10 grid grid-cols-3 gap-4">
            {[['KHQR', 'Instant ABA payments'], ['2 languages', 'English & Khmer'], ['Live', 'Stock & order sync']].map(([t, d]) => (
              <div key={t} className="rounded-2xl border border-white/10 bg-white/5 p-4">
                <p className="text-sm font-bold text-white">{t}</p>
                <p className="mt-1 text-xs text-slate-400">{d}</p>
              </div>
            ))}
          </div>
        </div>
        <p className="relative text-xs text-slate-600">© {new Date().getFullYear()} SmartShop. All rights reserved.</p>
      </div>

      <div className="flex w-full items-center justify-center bg-white p-6 dark:bg-slate-900 lg:max-w-xl">
        <form onSubmit={submit} className="w-full max-w-md">
          <div className="mb-8 flex items-center gap-3 lg:hidden">
            <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-600 text-white"><Store className="h-5 w-5" /></span>
            <span className="text-lg font-extrabold">SmartShop</span>
          </div>
          <h2 className="text-2xl font-extrabold tracking-tight">Welcome back</h2>
          <p className="mt-1 text-sm text-slate-500">Sign in to manage your store.</p>

          {error && <div className="mt-5 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700 dark:border-rose-500/20 dark:bg-rose-500/10 dark:text-rose-300">{error}</div>}

          <div className="mt-6 space-y-4">
            <div>
              <label className="label">Email address</label>
              <div className="relative">
                <Mail className="absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
                <input className="input pl-10" type="email" value={email} onChange={(e) => setEmail(e.target.value)} required autoComplete="email" />
              </div>
            </div>
            <div>
              <label className="label">Password</label>
              <div className="relative">
                <Lock className="absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
                <input className="input px-10" type={show ? 'text' : 'password'} value={password} onChange={(e) => setPassword(e.target.value)} required autoComplete="current-password" placeholder="••••••••" />
                <button type="button" onClick={() => setShow(!show)} className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600">
                  {show ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </div>
            </div>
          </div>

          <button className="btn-primary mt-6 w-full !py-3" disabled={busy}>
            {busy ? <Spinner className="h-4 w-4" /> : 'Sign in'}
          </button>

          <p className="mt-5 rounded-xl bg-slate-50 px-4 py-3 text-xs text-slate-500 dark:bg-slate-800/60">
            First run credentials come from <code className="font-semibold">ADMIN_EMAIL</code> and <code className="font-semibold">ADMIN_PASSWORD</code> in your <code>.env</code>.
          </p>
        </form>
      </div>
    </div>
  )
}
