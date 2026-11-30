import React from 'react'

export default function Panel({ title, meta, children, className = '', flush = false }) {
  return (
    <section className={`panel ${className}`}>
      {title && (
        <header className="panel-head">
          <h2>{title}</h2>
          {meta && <span className="panel-meta">{meta}</span>}
        </header>
      )}
      <div className={flush ? 'panel-body flush' : 'panel-body'}>{children}</div>
    </section>
  )
}

// Loading / error / empty states shared by every panel.
export function PanelState({ loading, error, empty, emptyText = 'Nothing to show yet', children }) {
  if (loading) return <div className="state">Loading…</div>
  if (error) {
    const unconfigured = error.status === 503
    return <div className={`state ${unconfigured ? '' : 'negative'}`}>{error.message}</div>
  }
  if (empty) return <div className="state">{emptyText}</div>
  return children
}
