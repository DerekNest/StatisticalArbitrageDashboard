import React from 'react'
import { useApi } from '../hooks/useApi'
import { ago, usd, signedUsd, pct, tone } from '../lib/format'

function EngineBadge({ engine }) {
  if (!engine) return null
  if (!engine.available) return <span className="badge negative" title={engine.error}>ENGINE EXPORT MISSING</span>
  const cls = engine.stale ? 'warn' : 'positive'
  return (
    <span className={`badge ${cls}`} title={`Export written ${engine.generated_at}${engine.engine_commit ? ` from engine @ ${engine.engine_commit}` : ''}`}>
      <span className={`dot ${cls}`} />
      ENGINE {engine.stale ? 'STALE' : 'OK'} · prices through {engine.prices_through ?? '—'} · exported {ago(engine.generated_at)}
    </span>
  )
}

export default function Header({ health }) {
  const brokerOn = health.data?.broker?.configured
  const account = useApi(brokerOn ? '/broker/account' : null, 30000)
  const a = account.data
  const engine = health.data?.engine

  return (
    <>
      {engine?.sample && (
        <div className="banner">
          SAMPLE DATA — this dashboard is reading the bundled synthetic export. Point ENGINE_EXPORT_DIR at the engine's
          dashboard_export/ folder to see real results.
        </div>
      )}
      <header className="topbar">
        <div className="brand">
          <h1>StatArb Dashboard</h1>
          <div className="badges">
            <EngineBadge engine={engine} />
            {health.data && (
              <span className={`badge ${brokerOn ? '' : 'dim'}`}>
                {brokerOn ? `ALPACA ${health.data.broker.paper ? 'PAPER' : 'LIVE'}` : 'BROKER NOT CONNECTED'}
              </span>
            )}
            {health.error && <span className="badge negative">API UNREACHABLE</span>}
          </div>
        </div>

        {a && (
          <div className="account">
            <div className="equity">{usd(a.equity)}</div>
            <div className="account-stats">
              <span>Day <b className={tone(a.day_pnl)}>{signedUsd(a.day_pnl)}</b></span>
              {a.initial_capital && (
                <span>Total <b className={tone(a.total_pnl)}>{signedUsd(a.total_pnl)} ({pct(a.total_pnl / a.initial_capital * 100)})</b></span>
              )}
              <span>Cash <b>{usd(a.cash, 0)}</b></span>
              <span>Buying power <b>{usd(a.buying_power, 0)}</b></span>
            </div>
          </div>
        )}
        {account.error && <div className="state negative">{account.error.message}</div>}
      </header>
    </>
  )
}
