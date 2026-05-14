import { clsx } from 'clsx'
import { Loader2, TrendingDown, TrendingUp } from 'lucide-react'

export function Card({ children, className = '' }) {
  return (
    <div className={clsx('rounded-[28px] border border-slate-200/80 bg-white/90 p-5 text-slate-950 shadow-soft backdrop-blur-xl', className)}>
      {children}
    </div>
  )
}

export function Badge({ children, tone = 'neutral' }) {
  const tones = {
    neutral: 'bg-slate-100 text-slate-700',
    accent: 'bg-rose-50 text-rose-600',
    success: 'bg-emerald-50 text-emerald-700',
    warning: 'bg-amber-50 text-amber-700',
    danger: 'bg-rose-100 text-rose-700',
  }
  return <span className={clsx('inline-flex rounded-full px-2.5 py-1 text-xs font-semibold', tones[tone])}>{children}</span>
}

export function SectionTitle({ eyebrow, title, description, actions }) {
  return (
    <div className="flex flex-col gap-3 md:flex-row md:items-end md:justify-between">
      <div>
        {eyebrow && <p className="text-xs font-semibold uppercase tracking-[0.3em] text-rose-600">{eyebrow}</p>}
        <h2 className="mt-2 font-display text-3xl text-slate-950">{title}</h2>
        {description && <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-600">{description}</p>}
      </div>
      {actions}
    </div>
  )
}

export function KpiCard({ item }) {
  const positive = item.trend === 'up'
  const TrendIcon = positive ? TrendingUp : TrendingDown
  return (
    <Card className="surface-grid">
      <div className="flex items-start justify-between gap-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.25em] text-slate-500">{item.label}</p>
          <p className="mt-3 text-3xl font-semibold text-slate-950">{item.format === 'percent' ? `${item.value}%` : item.value}</p>
          <p className="mt-2 text-sm text-slate-500">{item.helper}</p>
        </div>
        <Badge tone={positive ? 'success' : 'warning'}>
          <TrendIcon className="mr-1 inline h-3.5 w-3.5" />
          {Math.abs(item.delta)}%
        </Badge>
      </div>
    </Card>
  )
}

export function LoadingState({ label = 'Loading workspace...' }) {
  return (
    <div className="flex min-h-[240px] flex-col items-center justify-center gap-3">
      <Loader2 className="h-7 w-7 animate-spin text-rose-600" />
      <p className="text-sm text-slate-500">{label}</p>
    </div>
  )
}

export function EmptyState({ title, description, action }) {
  return (
    <Card className="border-dashed">
      <h3 className="text-lg font-semibold text-slate-950">{title}</h3>
      <p className="mt-2 text-sm text-slate-500">{description}</p>
      {action && <div className="mt-4">{action}</div>}
    </Card>
  )
}

export function Input({ label, className = '', ...props }) {
  return (
    <label className={clsx('flex flex-col gap-2 text-sm text-slate-600', className)}>
      {label && <span className="font-medium text-slate-700">{label}</span>}
      <input
        {...props}
        className="rounded-2xl border border-slate-200 bg-white px-4 py-3 text-sm text-slate-900 outline-none transition placeholder:text-slate-400 focus:border-rose-600 focus:ring-4 focus:ring-rose-600/10"
      />
    </label>
  )
}

export function Select({ label, children, className = '', ...props }) {
  return (
    <label className={clsx('flex flex-col gap-2 text-sm text-slate-600', className)}>
      {label && <span className="font-medium text-slate-700">{label}</span>}
      <select
        {...props}
        className="rounded-2xl border border-slate-200 bg-white px-4 py-3 text-sm text-slate-900 outline-none transition focus:border-rose-600 focus:ring-4 focus:ring-rose-600/10"
      >
        {children}
      </select>
    </label>
  )
}

export function Textarea({ label, className = '', ...props }) {
  return (
    <label className={clsx('flex flex-col gap-2 text-sm text-slate-600', className)}>
      {label && <span className="font-medium text-slate-700">{label}</span>}
      <textarea
        {...props}
        className="min-h-[120px] rounded-2xl border border-slate-200 bg-white px-4 py-3 text-sm text-slate-900 outline-none transition placeholder:text-slate-400 focus:border-rose-600 focus:ring-4 focus:ring-rose-600/10"
      />
    </label>
  )
}

export function Button({ children, tone = 'primary', className = '', ...props }) {
  const tones = {
    primary: 'bg-slate-950 text-white hover:bg-slate-800',
    secondary: 'border border-slate-200 bg-white text-slate-900 hover:border-slate-300 hover:bg-slate-50',
    accent: 'bg-rose-600 text-white hover:bg-rose-700',
  }
  return (
    <button
      {...props}
      className={clsx('rounded-2xl px-4 py-3 text-sm font-semibold transition disabled:cursor-not-allowed disabled:opacity-50', tones[tone], className)}
    >
      {children}
    </button>
  )
}

export function formatCurrency(value, currency = 'USD') {
  return new Intl.NumberFormat('en-US', { style: 'currency', currency, maximumFractionDigits: 0 }).format(value || 0)
}
