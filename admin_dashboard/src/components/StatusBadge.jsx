import clsx from 'clsx'

const MAP = {
  pending: 'bg-amber-100 text-amber-700 dark:bg-amber-500/10 dark:text-amber-300',
  waiting_for_payment: 'bg-orange-100 text-orange-700 dark:bg-orange-500/10 dark:text-orange-300',
  paid: 'bg-sky-100 text-sky-700 dark:bg-sky-500/10 dark:text-sky-300',
  confirmed: 'bg-brand-100 text-brand-700 dark:bg-brand-500/10 dark:text-brand-300',
  processing: 'bg-indigo-100 text-indigo-700 dark:bg-indigo-500/10 dark:text-indigo-300',
  packing: 'bg-violet-100 text-violet-700 dark:bg-violet-500/10 dark:text-violet-300',
  shipping: 'bg-cyan-100 text-cyan-700 dark:bg-cyan-500/10 dark:text-cyan-300',
  completed: 'bg-emerald-100 text-emerald-700 dark:bg-emerald-500/10 dark:text-emerald-300',
  cancelled: 'bg-slate-200 text-slate-600 dark:bg-slate-700/40 dark:text-slate-300',
  refunded: 'bg-fuchsia-100 text-fuchsia-700 dark:bg-fuchsia-500/10 dark:text-fuchsia-300',
  partially_refunded: 'bg-violet-100 text-violet-700 dark:bg-violet-500/10 dark:text-violet-300',
  payment_failed: 'bg-rose-100 text-rose-700 dark:bg-rose-500/10 dark:text-rose-300',
  failed: 'bg-rose-100 text-rose-700 dark:bg-rose-500/10 dark:text-rose-300',
  expired: 'bg-slate-200 text-slate-600 dark:bg-slate-700/40 dark:text-slate-300',
  active: 'bg-brand-100 text-brand-700 dark:bg-brand-500/10 dark:text-brand-300',
  inactive: 'bg-slate-100 text-slate-500 dark:bg-slate-800 dark:text-slate-400',
  draft: 'bg-amber-100 text-amber-700 dark:bg-amber-500/10 dark:text-amber-300',
  archived: 'bg-slate-200 text-slate-500 dark:bg-slate-700/40 dark:text-slate-400',
  physical: 'bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300',
  digital: 'bg-sky-100 text-sky-700 dark:bg-sky-500/10 dark:text-sky-300',
}

export function StatusBadge({ status }) {
  const label = String(status || '—').replaceAll('_', ' ')
  return <span className={clsx('badge capitalize', MAP[status] || MAP.inactive)}>{label}</span>
}
