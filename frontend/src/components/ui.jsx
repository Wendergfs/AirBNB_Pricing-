import { clsx } from 'clsx'
import { Loader2, TrendingUp, TrendingDown, Minus } from 'lucide-react'

/* ── Card ─────────────────────────────────────────────────────────────────── */
export function Card({ children, className = '', ...props }) {
  return (
    <div
      className={clsx(
        'bg-white rounded-xl2 border border-slate-100 shadow-card p-5',
        className
      )}
      {...props}
    >
      {children}
    </div>
  )
}

/* ── Section heading ──────────────────────────────────────────────────────── */
export function SectionTitle({ children, sub }) {
  return (
    <div className="mb-5">
      <h2 className="font-display text-2xl font-semibold text-slate">{children}</h2>
      {sub && <p className="text-sm text-muted mt-0.5">{sub}</p>}
    </div>
  )
}

/* ── KPI Card ─────────────────────────────────────────────────────────────── */
export function KpiCard({ label, value, sub, trend, icon: Icon, delay = '' }) {
  const TrendIcon =
    trend > 0 ? TrendingUp : trend < 0 ? TrendingDown : Minus
  const trendColor =
    trend > 0 ? 'text-emerald-500' : trend < 0 ? 'text-rose-500' : 'text-muted'

  return (
    <Card className={clsx('animate-fade-up', delay)}>
      <div className="flex items-start justify-between">
        <div>
          <p className="text-xs font-medium text-muted uppercase tracking-wider mb-1">
            {label}
          </p>
          <p className="font-display text-3xl font-bold text-slate">{value}</p>
          {sub && <p className="text-xs text-muted mt-1">{sub}</p>}
        </div>
        {Icon && (
          <div className="w-10 h-10 rounded-xl bg-coral/10 flex items-center justify-center flex-shrink-0">
            <Icon size={18} className="text-coral" />
          </div>
        )}
      </div>
      {trend !== undefined && (
        <div className={clsx('flex items-center gap-1 mt-3 text-xs font-medium', trendColor)}>
          <TrendIcon size={13} />
          <span>{Math.abs(trend)}% vs last month</span>
        </div>
      )}
    </Card>
  )
}

/* ── Spinner ──────────────────────────────────────────────────────────────── */
export function Spinner({ size = 24, className = '' }) {
  return (
    <Loader2
      size={size}
      className={clsx('animate-spin text-coral', className)}
    />
  )
}

/* ── Loading overlay ─────────────────────────────────────────────────────── */
export function LoadingState({ text = 'Loading…' }) {
  return (
    <div className="flex flex-col items-center justify-center gap-3 py-16 text-muted">
      <Spinner size={32} />
      <p className="text-sm">{text}</p>
    </div>
  )
}

/* ── Error box ────────────────────────────────────────────────────────────── */
export function ErrorState({ message }) {
  return (
    <div className="rounded-xl bg-rose-50 border border-rose-200 p-4 text-rose-700 text-sm">
      ⚠️ {message}
    </div>
  )
}

/* ── Badge ────────────────────────────────────────────────────────────────── */
export function Badge({ children, variant = 'default' }) {
  const styles = {
    default: 'bg-slate/10 text-slate',
    coral:   'bg-coral/10 text-coral',
    green:   'bg-emerald-100 text-emerald-700',
    red:     'bg-rose-100 text-rose-700',
    amber:   'bg-amber-100 text-amber-700',
  }
  return (
    <span
      className={clsx(
        'inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium',
        styles[variant]
      )}
    >
      {children}
    </span>
  )
}

/* ── Select ───────────────────────────────────────────────────────────────── */
export function Select({ label, value, onChange, options, className = '' }) {
  return (
    <div className={clsx('flex flex-col gap-1', className)}>
      {label && (
        <label className="text-xs font-medium text-muted uppercase tracking-wide">
          {label}
        </label>
      )}
      <select
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="border border-slate-200 rounded-lg px-3 py-2 text-sm text-slate bg-white
                   focus:outline-none focus:ring-2 focus:ring-coral/30 focus:border-coral
                   transition-colors cursor-pointer"
      >
        {options.map((opt) => (
          <option key={opt.value ?? opt} value={opt.value ?? opt}>
            {opt.label ?? opt}
          </option>
        ))}
      </select>
    </div>
  )
}

/* ── Range slider ─────────────────────────────────────────────────────────── */
export function RangeSlider({ label, value, onChange, min, max, step = 0.01, format }) {
  return (
    <div className="flex flex-col gap-2">
      <div className="flex justify-between text-xs">
        <span className="font-medium text-muted uppercase tracking-wide">{label}</span>
        <span className="font-mono font-medium text-coral">
          {format ? format(value) : value}
        </span>
      </div>
      <input
        type="range"
        min={min}
        max={max}
        step={step}
        value={value}
        onChange={(e) => onChange(parseFloat(e.target.value))}
        className="w-full accent-coral"
      />
    </div>
  )
}
