import React from 'react'
import Panel, { PanelState } from './Panel'
import { num } from '../lib/format'

const ACTION_CLASS = {
  enter_long: 'positive', enter_short: 'negative', exit: 'accent', stop: 'negative', hold: 'accent', flat: 'dim',
}

export function ActionBadge({ action }) {
  return <span className={`tag ${ACTION_CLASS[action] || 'dim'}`}>{(action || '—').replace('_', ' ')}</span>
}

// Colour the z-score by how close it is to the engine's own thresholds.
function zClass(z, signal) {
  if (z == null || !signal) return ''
  const a = Math.abs(z)
  if (a >= signal.stop_z) return 'negative'
  if (a >= signal.entry_z) return 'accent'
  return ''
}

export default function PairsTable({ api, selected, onSelect }) {
  const pairs = api.data?.pairs ?? []
  const signal = api.data?.signal
  const live = pairs.filter((p) => p.status === 'ok').length

  return (
    <Panel
      title="Active Pairs"
      meta={signal ? `${live}/${pairs.length} with data · entry ±${signal.entry_z}σ · exit ±${signal.exit_z}σ · stop ±${signal.stop_z}σ` : null}
      flush
    >
      <PanelState loading={api.loading} error={api.error} empty={!pairs.length} emptyText="The engine has no ranked pairs yet.">
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Pair</th><th>Sector</th><th className="r">z</th><th>Signal</th><th>Regime</th>
                <th className="r">Hedge ratio</th><th className="r">Half-life</th><th className="r">Coint p</th><th className="r">Score</th>
              </tr>
            </thead>
            <tbody>
              {pairs.map((p) => {
                const l = p.latest
                return (
                  <tr
                    key={p.pair}
                    className={`clickable ${selected === p.pair ? 'selected' : ''}`}
                    onClick={() => l && onSelect(p.pair)}
                    title={l ? 'Show z-score history' : p.status.replace(/_/g, ' ')}
                  >
                    <td>
                      <span className="strong">{p.pair}</span>
                      {p.in_position && <span className="tag accent">open</span>}
                      {p.blacklisted && <span className="tag negative">blacklisted</span>}
                    </td>
                    <td className="dim">{p.sector ?? '—'}</td>
                    <td className={`r ${zClass(l?.zscore_smoothed, signal)}`}>{l ? num(l.zscore_smoothed, 2) : '—'}</td>
                    <td>{l ? <ActionBadge action={l.action} /> : <span className="tag dim">{p.status.replace(/_/g, ' ')}</span>}</td>
                    <td className={l?.regime === 'breakdown' ? 'negative' : 'dim'}>{l?.regime ?? '—'}</td>
                    <td className="r">{l ? num(l.hedge_ratio, 3) : '—'}</td>
                    <td className="r">{p.half_life != null ? `${num(p.half_life, 1)}d` : '—'}</td>
                    <td className="r">{num(p.coint_pvalue, 3)}</td>
                    <td className="r">{num(p.score, 3)}</td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      </PanelState>
    </Panel>
  )
}
