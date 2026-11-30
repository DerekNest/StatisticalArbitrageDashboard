import React, { useState } from 'react'
import Panel, { PanelState } from './Panel'
import { useApi } from '../hooks/useApi'
import { num, usd, shortDateTime } from '../lib/format'

const STATUS = { filled: 'positive', canceled: 'negative', rejected: 'negative', expired: 'dim', new: 'accent', accepted: 'accent', partially_filled: 'accent' }
const FILTERS = ['all', 'filled', 'open', 'canceled']
const OPEN = new Set(['new', 'accepted', 'partially_filled', 'pending_new'])

export default function BrokerOrders({ enabled }) {
  const api = useApi(enabled ? '/broker/orders' : null, 60000)
  const [filter, setFilter] = useState('all')
  const orders = api.data?.orders ?? []
  const shown = orders.filter((o) =>
    filter === 'all' ? true : filter === 'open' ? OPEN.has(o.status) : o.status === filter)

  return (
    <Panel title="Broker Orders" meta={enabled ? `${orders.length} most recent · Alpaca` : 'not connected'} className="span-3" flush>
      {!enabled ? (
        <div className="state">Set ALPACA_API_KEY and ALPACA_API_SECRET for the API process to see fills.</div>
      ) : (
        <>
          <div className="tabs pad">
            {FILTERS.map((f) => <button key={f} className={filter === f ? 'on' : ''} onClick={() => setFilter(f)}>{f}</button>)}
          </div>
          <PanelState loading={api.loading} error={api.error} empty={!shown.length} emptyText="No orders match.">
            <div className="table-wrap">
              <table>
                <thead>
                  <tr><th>Symbol</th><th>Side</th><th>Type</th><th className="r">Qty</th><th className="r">Filled</th>
                    <th className="r">Avg price</th><th>Status</th><th>Submitted</th></tr>
                </thead>
                <tbody>
                  {shown.map((o) => (
                    <tr key={o.id}>
                      <td className="strong">{o.symbol}</td>
                      <td className={o.side === 'buy' ? 'positive' : 'negative'}>{o.side?.toUpperCase()}</td>
                      <td className="dim">{o.type}{o.time_in_force === 'cls' ? ' (MOC)' : ''}</td>
                      <td className="r">{num(o.qty, 0)}</td>
                      <td className="r">{num(o.filled_qty, 0)}</td>
                      <td className="r">{usd(o.filled_avg_price)}</td>
                      <td><span className={`tag ${STATUS[o.status] || 'dim'}`}>{o.status}</span></td>
                      <td className="dim">{shortDateTime(o.submitted_at)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </PanelState>
        </>
      )}
    </Panel>
  )
}
