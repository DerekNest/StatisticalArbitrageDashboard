import React from 'react'
import Panel, { PanelState } from './Panel'
import EquityChart from './EquityChart'
import { useApi } from '../hooks/useApi'
import { num, pct, signedUsd, tone } from '../lib/format'

function Row({ label, value, cls = '' }) {
  return (
    <div className="kv">
      <span>{label}</span>
      <b className={cls}>{value}</b>
    </div>
  )
}

export default function LiveRecord({ capital }) {
  const api = useApi('/live', 60000)
  const d = api.data
  const es = d?.equity_stats
  const ts = d?.trade_stats

  return (
    <Panel title="Live Track Record" meta={d ? `last rescreen ${d.last_rescreen ?? '—'}` : null}>
      <PanelState loading={api.loading} error={api.error}>
        {d?.equity?.length > 1 && <EquityChart curve={d.equity} baseline={capital} height={140} />}
        <Row label="Sharpe (daily, rf=0)" value={num(es?.sharpe, 2)} cls={tone(es?.sharpe)} />
        <Row label="Total return" value={pct(es?.total_return_pct)} cls={tone(es?.total_return_pct)} />
        <Row label="Max drawdown" value={pct(es?.max_drawdown_pct)} cls="negative" />
        <Row label="Closed trades" value={ts?.n_trades ?? 0} />
        <Row label="Win rate (per trade)" value={ts ? `${num(ts.win_rate_pct, 1)}%` : '—'} />
        <Row label="Profit factor" value={num(ts?.profit_factor, 2)} />
        <Row label="Net realised P&L" value={signedUsd(ts?.net_pnl)} cls={tone(ts?.net_pnl)} />
        <Row label="Forced exits" value={ts?.n_forced ?? 0} cls={ts?.n_forced ? 'warn' : ''} />
        {es && es.n_days < 60 && <div className="small dim note">{es.n_days} days of history: too short for Sharpe to mean much.</div>}

        {d?.trades?.length > 0 && (
          <>
            <h3 className="sub">Closed trades</h3>
            <div className="table-wrap">
              <table>
                <thead><tr><th>Pair</th><th>Entry</th><th>Exit</th><th className="r">P&L</th></tr></thead>
                <tbody>
                  {[...d.trades].reverse().map((t, i) => (
                    <tr key={`${t.pair}-${t.exit_date}-${i}`}>
                      <td><span className="strong">{t.pair}</span>{t.forced && <span className="tag negative">stop</span>}</td>
                      <td className="dim">{t.entry_date}</td>
                      <td className="dim">{t.exit_date}</td>
                      <td className={`r ${tone(t.net_pnl)}`}>{signedUsd(t.net_pnl)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
      </PanelState>
    </Panel>
  )
}
