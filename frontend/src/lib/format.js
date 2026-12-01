const nf = (d) => new Intl.NumberFormat('en-US', { minimumFractionDigits: d, maximumFractionDigits: d })

export const isNum = (n) => typeof n === 'number' && Number.isFinite(n)
export const num = (n, d = 2) => (isNum(n) ? nf(d).format(n) : '—')
export const usd = (n, d = 2) => (isNum(n) ? `${n < 0 ? '-' : ''}$${nf(d).format(Math.abs(n))}` : '—')
export const signedUsd = (n, d = 2) => (isNum(n) ? `${n >= 0 ? '+' : '-'}$${nf(d).format(Math.abs(n))}` : '—')
export const pct = (n, d = 2) => (isNum(n) ? `${n >= 0 ? '+' : ''}${nf(d).format(n)}%` : '—')
export const tone = (n) => (!isNum(n) || n === 0 ? 'neutral' : n > 0 ? 'positive' : 'negative')

export function ago(iso) {
  if (!iso) return '—'
  const h = (Date.now() - new Date(iso).getTime()) / 36e5
  if (h < 1) return `${Math.max(1, Math.round(h * 60))}m ago`
  if (h < 48) return `${Math.round(h)}h ago`
  return `${Math.round(h / 24)}d ago`
}

export const shortDateTime = (iso) =>
  iso ? new Date(iso).toLocaleString('en-US', { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' }) : '—'
