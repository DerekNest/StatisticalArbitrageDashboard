import React from 'react'
import Panel, { PanelState } from './Panel'
import { useApi } from '../hooks/useApi'
import { num, usd, signedUsd, tone } from '../lib/format'

const RECON = {
  match: ['positive', 'matches broker'],
  mismatch: ['negative', 'qty differs'],
  missing_at_broker: ['negative', 'not at broker'],
  untracked_at_broker: ['warn', 'not in engine book'],
}

function Leg({ sym, shares, entry, last }) {
  return (
    <div className="leg">
      <span className="strong">{sym}</span>
      <span className={shares >= 0 ? 'positive' : 'negative'}>{shares >= 0 ? 'LONG' : 'SHORT'} {num(Math.abs(shares), 0)}</span>
      <span className="dim">{usd(entry)} → {usd(last)}</span>
    </div>
  )
}

export default function Positions() {
  const api = useApi('/positions', 30000)
  const d = api.data
  const book = d?.engine ?? []
  const recon = d?.reconciliation
  const issues = recon?.filter((r) => r.status !== 'match') ?? []

  return (
    <Panel title="Positions" meta={d ? `${book.length} pairs · engine MTM ${signedUsd(d.engine_mtm_total)}` : null}>
      <PanelState loading={api.loading} error={api.error}>
        {book.length === 0 && <div className="state">The engine holds no positions.</div>}
        {book.map((p) => (
          <div className="pos" key={p.pair}>
            <div className="pos-head">
              <span className="accent strong">{p.pair}</span>
              <span className={`strong ${tone(p.mtm_pnl)}`}>{signedUsd(p.mtm_pnl)}</span>
            </div>
            <div className="dim small">
              {p.direction > 0 ? 'long' : 'short'} spread since {p.entry_date} · entry z {num(p.entry_zscore, 2)} · β {num(p.hedge_ratio, 3)}
            </div>
            <Leg sym={p.ticker_y} shares={p.shares_y} entry={p.entry_price_y} last={p.last_price_y} />
            <Leg sym={p.ticker_x} shares={p.shares_x} entry={p.entry_price_x} last={p.last_price_x} />
          </div>
        ))}

        <h3 className="sub">Broker check</h3>
        {d?.broker_error && <div className="state negative">{d.broker_error}</div>}
        {!recon && !d?.broker_error && <div className="state">Connect Alpaca to compare the engine book with real holdings.</div>}
        {recon && issues.length === 0 && <div className="state positive">All {recon.length} legs match the broker.</div>}
        {issues.map((r) => (
          <div className="leg" key={r.symbol}>
            <span className="strong">{r.symbol}</span>
            <span className={RECON[r.status][0]}>{RECON[r.status][1]}</span>
            <span className="dim">engine {num(r.engine_qty, 0)} · broker {num(r.broker_qty, 0)}</span>
          </div>
        ))}
      </PanelState>
    </Panel>
  )
}
