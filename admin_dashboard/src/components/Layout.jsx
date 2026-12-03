import { useEffect, useState } from 'react'
import { Link, NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import {
  CreditCard, LayoutDashboard, LogOut, Menu, Moon, Package, Settings, ShoppingCart,
  Store, Sun, TicketPercent, Users, X,
} from 'lucide-react'
import clsx from 'clsx'
import { useAuth } from '../lib/auth'

const NAV = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/products', label: 'Products', icon: Package },
  { to: '/orders', label: 'Orders', icon: ShoppingCart },
  { to: '/customers', label: 'Customers', icon: Users },
  { to: '/payments', label: 'Payments', icon: CreditCard },
  { to: '/promotions', label: 'Promotions', icon: TicketPercent },
  { to: '/settings', label: 'Settings', icon: Settings },
]

const TITLES = {
  '/': ['Dashboard', 'Store performance at a glance'],
  '/products': ['Products', 'Manage catalogue, stock and pricing'],
  '/orders': ['Orders', 'Fulfil orders and track deliveries'],
  '/customers': ['Customers', 'Profiles and purchase history'],
  '/payments': ['Payments', 'ABA PayWay transactions and refunds'],
  '/promotions': ['Promotions', 'Coupons and discount campaigns'],
  '/settings': ['Settings', 'Store, delivery and security'],
}

export default function Layout() {
  const { admin, logout } = useAuth()
  const location = useLocation()
  const navigate = useNavigate()
  const [open, setOpen] = useState(false)
  const [dark, setDark] = useState(() => localStorage.getItem('smartshop_theme') === 'dark')

  useEffect(() => {
    document.documentElement.classList.toggle('dark', dark)
    localStorage.setItem('smartshop_theme', dark ? 'dark' : 'light')
  }, [dark])

  useEffect(() => setOpen(false), [location.pathname])

  const [title, subtitle] = TITLES[location.pathname] || ['SmartShop', 'Admin console']

  const doLogout = () => {
    logout()
    navigate('/login')
  }

  return (
    <div className="flex min-h-full">
      {open && <div className="fixed inset-0 z-30 bg-slate-950/50 backdrop-blur-sm lg:hidden" onClick={() => setOpen(false)} />}

      <aside className={clsx(
        'fixed inset-y-0 left-0 z-40 flex w-72 flex-col bg-slate-950 text-slate-300 transition-transform duration-200 lg:translate-x-0',
        open ? 'translate-x-0' : '-translate-x-full',
      )}>
        <div className="flex h-20 items-center justify-between px-6">
          <Link to="/" className="flex items-center gap-3">
            <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-500 text-slate-950">
              <Store className="h-5 w-5" />
            </span>
            <div>
              <p className="text-base font-extrabold tracking-tight text-white">SmartShop</p>
              <p className="text-[10px] uppercase tracking-[0.2em] text-slate-500">Admin console</p>
            </div>
          </Link>
          <button className="text-slate-500 lg:hidden" onClick={() => setOpen(false)}><X className="h-5 w-5" /></button>
        </div>

        <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-4">
          <p className="px-3 pb-2 text-[10px] font-bold uppercase tracking-[0.18em] text-slate-600">Menu</p>
          {NAV.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              className={({ isActive }) => clsx(
                'flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition',
                isActive ? 'bg-brand-500/15 text-brand-300' : 'text-slate-400 hover:bg-white/5 hover:text-white',
              )}
            >
              <Icon className="h-[18px] w-[18px]" />
              {label}
            </NavLink>
          ))}
        </nav>

        <div className="border-t border-white/5 p-4">
          <div className="mb-3 flex items-center gap-3 rounded-xl bg-white/5 p-3">
            <span className="flex h-9 w-9 items-center justify-center rounded-full bg-brand-500/20 text-sm font-bold text-brand-300">
              {(admin?.full_name || 'A').slice(0, 1)}
            </span>
            <div className="min-w-0">
              <p className="truncate text-sm font-semibold text-white">{admin?.full_name}</p>
              <p className="truncate text-[11px] capitalize text-slate-500">{admin?.role}</p>
            </div>
          </div>
          <button onClick={doLogout} className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-sm text-slate-400 hover:bg-white/5 hover:text-white">
            <LogOut className="h-4 w-4" /> Sign out
          </button>
        </div>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col lg:pl-72">
        <header className="sticky top-0 z-20 flex h-20 items-center justify-between gap-4 border-b border-slate-200 bg-white/80 px-4 backdrop-blur-xl dark:border-slate-800 dark:bg-slate-950/80 sm:px-6">
          <div className="flex items-center gap-3">
            <button className="btn-ghost !px-2 lg:hidden" onClick={() => setOpen(true)}><Menu className="h-5 w-5" /></button>
            <div>
              <h1 className="text-lg font-bold tracking-tight sm:text-xl">{title}</h1>
              <p className="hidden text-xs text-slate-500 sm:block">{subtitle}</p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <span className="hidden items-center gap-2 rounded-full border border-brand-200 bg-brand-50 px-3 py-1.5 text-xs font-semibold text-brand-700 dark:border-brand-500/20 dark:bg-brand-500/10 dark:text-brand-300 sm:flex">
              <span className="h-1.5 w-1.5 rounded-full bg-brand-500" /> Live
            </span>
            <button className="btn-ghost !p-2.5" onClick={() => setDark(!dark)} title="Toggle theme">
              {dark ? <Sun className="h-5 w-5" /> : <Moon className="h-5 w-5" />}
            </button>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8">
          <Outlet />
        </main>
        <footer className="px-6 pb-6 text-center text-xs text-slate-400">
          SmartShop · Telegram Commerce with ABA PayWay · v1.0
        </footer>
      </div>
    </div>
  )
}
