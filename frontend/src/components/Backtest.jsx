import React, { useState } from 'react'
import Panel, { PanelState } from './Panel'
import EquityChart from './EquityChart'
import { useApi } from '../hooks/useApi'
import { num, pct, tone, ago } from '../lib/format'

function Stat({ label, value, cls = '' }) {
  return (
    <div className="stat">
      <div className="label">{label}</div>
      <div className={`stat-val ${cls}`}>{value}</div>
    </div>
  )
}

function WalkForward({ wf }) {
  const a = wf.aggregate
  return (
    <>
      <div className="stats-row">
        <Stat label="Mean OOS Sharpe" value={num(a.mean_sharpe, 2)} cls={tone(a.mean_sharpe)} />
        <Stat label="Median Sharpe" value={num(a.median_sharpe, 2)} cls={tone(a.median_sharpe)} />
        <Stat label="Mean return / fold" value={pct(a.mean_return_pct)} cls={tone(a.mean_return_pct)} />
        <Stat label="Mean max DD" value={pct(a.mean_max_dd_pct)} cls="negative" />
        <Stat label="Profitable folds" value={`${a.n_folds_profitable}/${a.n_folds}`} />
        <Stat label="OOS trades" value={a.total_trades} />
      </div>
      {wf.equity_curve.length > 1 && <EquityChart curve={wf.equity_curve} height={180} />}
      <div className="table-wrap">
        <table>
          <thead>
            <tr><th>Fold</th><th>Test period</th><th className="r">Pairs</th><th className="r">Trades</th>
              <th className="r">Return</th><th className="r">Sharpe</th><th className="r">Max DD</th></tr>
          </thead>
          <tbody>
            {wf.folds.map((f) => (
              <tr key={f.fold}>
                <td>{f.fold}</td>
                <td className="dim">{f.test_start} → {f.test_end}</td>
                <td className="r">{f.n_pairs ?? '—'}</td>
                <td className="r">{f.n_trades}</td>
                <td className={`r ${tone(f.total_return_pct)}`}>{pct(f.total_return_pct)}</td>
                <td className={`r ${tone(f.sharpe)}`}>{num(f.sharpe, 2)}</td>
                <td className="r negative">{pct(f.max_dd_pct)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  )
}

function InSample({ is }) {
  const m = is.metrics
  return (
    <>
      <div className="banner inline">In-sample: pairs and parameters were chosen on this same data. Use walk-forward numbers to judge the strategy.</div>
      <div className="stats-row">
        <Stat label="Sharpe" value={num(m.sharpe_ratio, 2)} cls={tone(m.sharpe_ratio)} />
        <Stat label="Total return" value={pct(m.total_return_pct)} cls={tone(m.total_return_pct)} />
        <Stat label="Ann. vol" value={`${num(m.ann_vol_pct, 2)}%`} />
        <Stat label="Max DD" value={pct(m.max_drawdown_pct)} cls="negative" />
        <Stat label="Trades" value={is.trades.length} />
      </div>
      {is.equity_curve.length > 1 && <EquityChart curve={is.equity_curve} height={180} />}
    </>
  )
}

export default function Backtest() {
  const api = useApi('/backtest', 600000)
  const wf = api.data?.walk_forward
  const is = api.data?.in_sample
  const [tab, setTab] = useState('wf')
  const active = tab === 'wf' ? wf : is
  const src = active?.source

  return (
    <Panel title="Backtest" meta={src ? `${src.file} · ${ago(src.modified)}` : null}>
      <PanelState loading={api.loading} error={api.error} empty={!wf && !is}
        emptyText="No backtest results in the export. Run walk_forward.py in the engine, then export again.">
        <div className="tabs">
          <button className={tab === 'wf' ? 'on' : ''} onClick={() => setTab('wf')} disabled={!wf}>Walk-forward (OOS)</button>
          <button className={tab === 'is' ? 'on' : ''} onClick={() => setTab('is')} disabled={!is}>In-sample</button>
        </div>
        {active ? (tab === 'wf' ? <WalkForward wf={wf} /> : <InSample is={is} />)
          : <div className="state">Not in this export.</div>}
      </PanelState>
    </Panel>
  )
}
