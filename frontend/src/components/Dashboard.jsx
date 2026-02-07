import React, { useState } from 'react'
import StockTable from './StockTable'

const styles = {
  dashboard: {
    padding: '24px 32px',
  },
  tabs: {
    display: 'flex',
    gap: '0',
    marginBottom: '24px',
    borderBottom: '2px solid #1e2433',
  },
  tab: {
    padding: '12px 24px',
    fontSize: '14px',
    fontWeight: '600',
    color: '#7a8599',
    cursor: 'pointer',
    border: 'none',
    background: 'none',
    borderBottom: '2px solid transparent',
    marginBottom: '-2px',
    transition: 'all 0.2s',
  },
  tabActive: {
    color: '#ffffff',
    borderBottomColor: '#2563eb',
  },
  tabBadge: {
    marginLeft: '8px',
    padding: '2px 8px',
    borderRadius: '10px',
    fontSize: '11px',
    fontWeight: '700',
  },
  actionableBadge: {
    backgroundColor: 'rgba(34, 197, 94, 0.15)',
    color: '#22c55e',
  },
  watchlistBadge: {
    backgroundColor: 'rgba(234, 179, 8, 0.15)',
    color: '#eab308',
  },
}

export default function Dashboard({ actionable, watchlist }) {
  const [activeTab, setActiveTab] = useState('actionable')

  return (
    <div style={styles.dashboard}>
      <div style={styles.tabs}>
        <button
          style={{
            ...styles.tab,
            ...(activeTab === 'actionable' ? styles.tabActive : {}),
          }}
          onClick={() => setActiveTab('actionable')}
        >
          Actionable
          <span style={{ ...styles.tabBadge, ...styles.actionableBadge }}>
            {actionable.length}
          </span>
        </button>
        <button
          style={{
            ...styles.tab,
            ...(activeTab === 'watchlist' ? styles.tabActive : {}),
          }}
          onClick={() => setActiveTab('watchlist')}
        >
          Watchlist
          <span style={{ ...styles.tabBadge, ...styles.watchlistBadge }}>
            {watchlist.length}
          </span>
        </button>
      </div>

      {activeTab === 'actionable' && (
        <StockTable
          stocks={actionable}
          category="actionable"
          emptyMessage="No actionable stocks found. Check the Watchlist tab for stocks building bases."
        />
      )}

      {activeTab === 'watchlist' && (
        <StockTable
          stocks={watchlist}
          category="watchlist"
          emptyMessage="No watchlist stocks found. Run a scan to populate results."
        />
      )}
    </div>
  )
}
