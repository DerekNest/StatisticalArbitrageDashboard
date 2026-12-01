import React, { useMemo } from 'react'
import { ComposedChart, Line, Area, XAxis, YAxis, Tooltip, ResponsiveContainer, ReferenceLine } from 'recharts'
import Panel, { PanelState } from './Panel'
import { useApi } from '../hooks/useApi'
import { num } from '../lib/format'

const axis = { fontFamily: 'var(--font-mono)', fontSize: 10, fill: 'var(--text-dim)' }

function Tip({ active, payload, label }) {
  if (!active || !payload?.length) return null
  const r = payload[0].payload
  return (
    <div className="tooltip">
      <div className="dim">{label}</div>
      <div>z (smoothed) <b>{num(r.zscore_smoothed, 3)}</b></div>
      <div className="dim">z (raw) {num(r.zscore, 3)}</div>
      <div className="dim">β {num(r.hedge_ratio, 4)} · {r.regime}</div>
      <div className="dim">model position {r.position > 0 ? 'long spread' : r.position < 0 ? 'short spread' : 'flat'}</div>
    </div>
  )
}

export default function ZScoreChart({ pair }) {
  const api = useApi(pair ? `/zscores?pair=${encodeURIComponent(pair)}` : null, 300000)
  const series = api.data?.series ?? []
  const s = api.data?.signal

  // Shade bars where the engine's model holds a position.
  const rows = useMemo(() => {
    const zs = series.map((r) => r.zscore_smoothed).filter((v) => v != null)
    const top = Math.max(s?.stop_z ?? 3, ...zs.map(Math.abs)) * 1.05
    return series.map((r) => ({ ...r, held: r.position !== 0 ? [-top, top] : null }))
  }, [series, s])

  const last = series[series.length - 1]

  return (
    <Panel
      title={pair ? `Z-Score · ${pair}` : 'Z-Score'}
      meta={s ? `${s.hedge_method.toUpperCase()} β, ${s.zscore_window}-bar window, ${s.zscore_smoothing.replace(/_/g, ' ')} · from engine` : null}
     
    >
      {!pair ? (
        <div className="state">Select a pair to see its spread history.</div>
      ) : (
        <PanelState loading={api.loading} error={api.error} empty={!series.length}>
          <div className="zs-head">
            <div>
              <div className="label">Latest ({last?.date})</div>
              <div className="big">{num(last?.zscore_smoothed, 3)}</div>
            </div>
            <div className="r dim small">
              <div>β <b>{num(last?.hedge_ratio, 4)}</b></div>
              <div>regime <b>{last?.regime}</b></div>
              <div>shaded = engine in position</div>
            </div>
          </div>
          <ResponsiveContainer width="100%" height={220}>
            <ComposedChart data={rows} margin={{ top: 4, right: 4, left: 0, bottom: 0 }}>
              <XAxis dataKey="date" tick={axis} tickLine={false} axisLine={{ stroke: 'var(--border)' }} minTickGap={40} />
              <YAxis tick={axis} tickLine={false} axisLine={false} width={32} domain={['auto', 'auto']} />
              <Tooltip content={<Tip />} />
              <Area dataKey="held" stroke="none" fill="var(--accent)" fillOpacity={0.07} isAnimationActive={false} />
              {s && [s.entry_z, -s.entry_z].map((v) => <ReferenceLine key={`e${v}`} y={v} stroke="var(--accent)" strokeDasharray="4 3" />)}
              {s && [s.exit_z, -s.exit_z].map((v) => <ReferenceLine key={`x${v}`} y={v} stroke="var(--text-dim)" strokeDasharray="2 4" />)}
              {s && [s.stop_z, -s.stop_z].map((v) => <ReferenceLine key={`s${v}`} y={v} stroke="var(--accent-red)" strokeDasharray="4 3" />)}
              <ReferenceLine y={0} stroke="var(--border-bright)" />
              <Line dataKey="zscore" stroke="var(--text-dim)" strokeWidth={1} dot={false} isAnimationActive={false} />
              <Line dataKey="zscore_smoothed" stroke="var(--accent-blue)" strokeWidth={1.6} dot={false} isAnimationActive={false} />
            </ComposedChart>
          </ResponsiveContainer>
          <div className="legend small dim">
            <span><i style={{ background: 'var(--accent-blue)' }} />smoothed z (signal)</span>
            <span><i style={{ background: 'var(--text-dim)' }} />raw z</span>
            <span><i style={{ background: 'var(--accent)' }} />entry ±{s?.entry_z}</span>
            <span><i style={{ background: 'var(--accent-red)' }} />stop ±{s?.stop_z}</span>
          </div>
        </PanelState>
      )}
    </Panel>
  )
}
