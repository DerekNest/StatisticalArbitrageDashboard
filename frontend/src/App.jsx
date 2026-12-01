import React, { useEffect, useState } from 'react'
import { useApi } from './hooks/useApi'
import Header from './components/Header'
import PairsTable from './components/PairsTable'
import ZScoreChart from './components/ZScoreChart'
import Positions from './components/Positions'
import Backtest from './components/Backtest'
import LiveRecord from './components/LiveRecord'
import BrokerOrders from './components/BrokerOrders'

// Open positions first, then the strongest current dislocation.
function defaultPair(pairs) {
  const ok = pairs.filter((p) => p.latest)
  const open = ok.find((p) => p.in_position)
  if (open) return open.pair
  const ranked = [...ok].sort((a, b) => Math.abs(b.latest.zscore_smoothed ?? 0) - Math.abs(a.latest.zscore_smoothed ?? 0))
  return ranked[0]?.pair ?? null
}

export default function App() {
  const health = useApi('/health', 30000)
  const pairs = useApi('/pairs', 300000)
  const manifest = useApi('/engine/manifest', 300000)
  const [selected, setSelected] = useState(null)

  useEffect(() => {
    const list = pairs.data?.pairs
    if (!list) return
    if (!selected || !list.some((p) => p.pair === selected && p.latest)) setSelected(defaultPair(list))
  }, [pairs.data]) // eslint-disable-line react-hooks/exhaustive-deps

  const brokerOn = Boolean(health.data?.broker?.configured)

  return (
    <div className="app">
      <Header health={health} />
      <main className="grid">
        <div className="col span-2">
          <PairsTable api={pairs} selected={selected} onSelect={setSelected} />
          <ZScoreChart pair={selected} />
          <Backtest />
        </div>
        <div className="col">
          <Positions />
          <LiveRecord capital={manifest.data?.risk?.capital} />
        </div>
        <BrokerOrders enabled={brokerOn} />
      </main>
      <footer className="footer">
        <span>DEREK NEST · STATISTICAL ARBITRAGE ENGINE · {health.data?.broker?.paper === false ? 'LIVE' : 'PAPER'} TRADING</span>
        <span>
          <a href="https://github.com/DerekNest" target="_blank" rel="noreferrer">github.com/DerekNest</a>
          <a href="https://linkedin.com/in/dereknest" target="_blank" rel="noreferrer">linkedin.com/in/dereknest</a>
        </span>
      </footer>
    </div>
  )
}
