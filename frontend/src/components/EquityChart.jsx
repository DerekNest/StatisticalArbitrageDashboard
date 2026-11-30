import React, { useId } from 'react'
import { AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer, ReferenceLine } from 'recharts'
import { usd } from '../lib/format'

const axis = { fontFamily: 'var(--font-mono)', fontSize: 10, fill: 'var(--text-dim)' }

function Tip({ active, payload, label }) {
  if (!active || !payload?.length) return null
  return (
    <div className="tooltip">
      <div className="dim">{label}</div>
      <b>{usd(payload[0].value)}</b>
    </div>
  )
}

export default function EquityChart({ curve, baseline, height = 200 }) {
  const id = useId().replace(/:/g, '')
  const vals = curve.map((d) => d.equity)
  const lo = Math.min(...vals, baseline ?? Infinity)
  const hi = Math.max(...vals, baseline ?? -Infinity)
  const pad = (hi - lo) * 0.08 || hi * 0.005
  return (
    <ResponsiveContainer width="100%" height={height}>
      <AreaChart data={curve} margin={{ top: 4, right: 4, left: 0, bottom: 0 }}>
        <defs>
          <linearGradient id={id} x1="0" y1="0" x2="0" y2="1">
            <stop offset="5%" stopColor="var(--accent)" stopOpacity={0.22} />
            <stop offset="95%" stopColor="var(--accent)" stopOpacity={0} />
          </linearGradient>
        </defs>
        <XAxis dataKey="date" tick={axis} tickLine={false} axisLine={{ stroke: 'var(--border)' }} minTickGap={48} />
        <YAxis domain={[lo - pad, hi + pad]} tick={axis} tickLine={false} axisLine={false} width={52}
          tickFormatter={(v) => `$${(v / 1000).toFixed(1)}k`} />
        <Tooltip content={<Tip />} />
        {baseline && <ReferenceLine y={baseline} stroke="var(--border-bright)" strokeDasharray="3 3" />}
        <Area dataKey="equity" stroke="var(--accent)" strokeWidth={1.5} fill={`url(#${id})`} dot={false} isAnimationActive={false} />
      </AreaChart>
    </ResponsiveContainer>
  )
}
