import React from 'react'

const styles = {
  container: {
    padding: '0',
  },
  backBtn: {
    padding: '8px 16px',
    backgroundColor: '#1e2433',
    color: '#7a8599',
    border: '1px solid #2a3045',
    borderRadius: '6px',
    cursor: 'pointer',
    fontSize: '13px',
    marginBottom: '20px',
  },
  header: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
    marginBottom: '24px',
  },
  tickerInfo: {
    display: 'flex',
    alignItems: 'center',
    gap: '16px',
  },
  ticker: {
    fontSize: '28px',
    fontWeight: '700',
    color: '#ffffff',
  },
  name: {
    fontSize: '14px',
    color: '#7a8599',
  },
  exchange: {
    padding: '3px 10px',
    backgroundColor: '#1e2433',
    borderRadius: '4px',
    fontSize: '11px',
    color: '#7a8599',
    fontWeight: '600',
  },
  priceSection: {
    textAlign: 'right',
  },
  price: {
    fontSize: '28px',
    fontWeight: '700',
    color: '#ffffff',
  },
  category: {
    padding: '4px 12px',
    borderRadius: '4px',
    fontSize: '12px',
    fontWeight: '700',
    textTransform: 'uppercase',
    letterSpacing: '0.5px',
  },
  actionableTag: {
    backgroundColor: 'rgba(34, 197, 94, 0.15)',
    color: '#22c55e',
  },
  watchlistTag: {
    backgroundColor: 'rgba(234, 179, 8, 0.15)',
    color: '#eab308',
  },
  grid: {
    display: 'grid',
    gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))',
    gap: '16px',
    marginBottom: '24px',
  },
  card: {
    backgroundColor: '#0d1117',
    border: '1px solid #1e2433',
    borderRadius: '8px',
    padding: '20px',
  },
  cardTitle: {
    fontSize: '12px',
    fontWeight: '600',
    color: '#7a8599',
    textTransform: 'uppercase',
    letterSpacing: '0.5px',
    marginBottom: '16px',
  },
  metric: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    padding: '6px 0',
    borderBottom: '1px solid #141a27',
  },
  metricLabel: {
    fontSize: '13px',
    color: '#7a8599',
  },
  metricValue: {
    fontSize: '13px',
    fontWeight: '600',
    color: '#e1e5eb',
  },
  scoreSection: {
    display: 'grid',
    gridTemplateColumns: 'repeat(4, 1fr)',
    gap: '12px',
    marginBottom: '24px',
  },
  scoreCard: {
    backgroundColor: '#0d1117',
    border: '1px solid #1e2433',
    borderRadius: '8px',
    padding: '16px',
    textAlign: 'center',
  },
  scoreLabel: {
    fontSize: '11px',
    color: '#7a8599',
    textTransform: 'uppercase',
    letterSpacing: '0.5px',
    marginBottom: '8px',
  },
  scoreValue: {
    fontSize: '32px',
    fontWeight: '700',
  },
  scoreBar: {
    height: '4px',
    backgroundColor: '#1e2433',
    borderRadius: '2px',
    marginTop: '8px',
    overflow: 'hidden',
  },
  scoreBarFill: {
    height: '100%',
    borderRadius: '2px',
  },
}

function getScoreColor(score) {
  if (score >= 80) return '#22c55e'
  if (score >= 60) return '#eab308'
  if (score >= 40) return '#f97316'
  return '#ef4444'
}

function formatPct(val) {
  if (val === null || val === undefined) return '---'
  const sign = val > 0 ? '+' : ''
  return `${sign}${val.toFixed(1)}%`
}

function formatMktCap(val) {
  if (!val) return '---'
  if (val >= 1e12) return `$${(val / 1e12).toFixed(1)}T`
  if (val >= 1e9) return `$${(val / 1e9).toFixed(1)}B`
  if (val >= 1e6) return `$${(val / 1e6).toFixed(0)}M`
  return `$${val.toLocaleString()}`
}

function formatVol(vol) {
  if (!vol) return '---'
  if (vol >= 1e6) return `${(vol / 1e6).toFixed(1)}M`
  if (vol >= 1e3) return `${(vol / 1e3).toFixed(0)}K`
  return vol.toString()
}

export default function StockDetail({ stock, onBack }) {
  const s = stock

  return (
    <div style={styles.container}>
      <button style={styles.backBtn} onClick={onBack}>
        &larr; Back to list
      </button>

      <div style={styles.header}>
        <div>
          <div style={styles.tickerInfo}>
            <span style={styles.ticker}>{s.ticker}</span>
            <span style={styles.exchange}>{s.exchange}</span>
            <span
              style={{
                ...styles.category,
                ...(s.category === 'actionable' ? styles.actionableTag : styles.watchlistTag),
              }}
            >
              {s.category}
            </span>
          </div>
          <div style={styles.name}>{s.name}</div>
        </div>
        <div style={styles.priceSection}>
          <div style={styles.price}>${s.price?.toFixed(2)}</div>
          <div style={{ color: '#7a8599', fontSize: '13px' }}>Rank #{s.rank}</div>
        </div>
      </div>

      {/* Score Cards */}
      <div style={styles.scoreSection}>
        {[
          { label: 'Composite', value: s.composite_score },
          { label: 'CANSLIM', value: s.canslim_score },
          { label: 'Minervini', value: s.minervini_score },
          { label: 'Pivot', value: s.pivot_score },
        ].map(({ label, value }) => {
          const color = getScoreColor(value || 0)
          return (
            <div key={label} style={styles.scoreCard}>
              <div style={styles.scoreLabel}>{label}</div>
              <div style={{ ...styles.scoreValue, color }}>{value?.toFixed(0) ?? '---'}</div>
              <div style={styles.scoreBar}>
                <div
                  style={{
                    ...styles.scoreBarFill,
                    width: `${Math.min(100, value || 0)}%`,
                    backgroundColor: color,
                  }}
                />
              </div>
            </div>
          )
        })}
      </div>

      <div style={styles.grid}>
        {/* Fundamentals Card */}
        <div style={styles.card}>
          <div style={styles.cardTitle}>Fundamentals</div>
          {[
            ['Market Cap', formatMktCap(s.market_cap)],
            ['P/E Ratio', s.pe_ratio?.toFixed(1) ?? '---'],
            ['ROE', s.roe !== null ? formatPct(s.roe) : '---'],
            ['EPS Growth (Q)', formatPct(s.eps_growth_quarterly)],
            ['EPS Growth (Annual)', formatPct(s.eps_growth_annual)],
            ['Revenue Growth', formatPct(s.revenue_growth)],
            ['Profit Margin', s.profit_margin !== null ? formatPct(s.profit_margin) : '---'],
            ['Debt/Equity', s.debt_to_equity?.toFixed(2) ?? '---'],
          ].map(([label, value]) => (
            <div key={label} style={styles.metric}>
              <span style={styles.metricLabel}>{label}</span>
              <span style={styles.metricValue}>{value}</span>
            </div>
          ))}
        </div>

        {/* Technicals Card */}
        <div style={styles.card}>
          <div style={styles.cardTitle}>Technicals</div>
          {[
            ['RS Rating', s.rs_rating?.toFixed(0) ?? '---'],
            ['50 SMA', `$${s.sma_50?.toFixed(2) ?? '---'}`],
            ['150 SMA', `$${s.sma_150?.toFixed(2) ?? '---'}`],
            ['200 SMA', `$${s.sma_200?.toFixed(2) ?? '---'}`],
            ['From 52W High', formatPct(s.pct_from_52wk_high)],
            ['From 52W Low', formatPct(s.pct_from_52wk_low)],
            ['Volume', formatVol(s.volume)],
            ['Avg Volume (50d)', formatVol(s.avg_volume_50d)],
          ].map(([label, value]) => (
            <div key={label} style={styles.metric}>
              <span style={styles.metricLabel}>{label}</span>
              <span style={styles.metricValue}>{value}</span>
            </div>
          ))}
        </div>

        {/* Pivot / Pattern Card */}
        <div style={styles.card}>
          <div style={styles.cardTitle}>Chart Pattern</div>
          {[
            ['Pattern', s.pivot_pattern || 'None detected'],
            ['Pivot Price', s.pivot_price ? `$${s.pivot_price.toFixed(2)}` : '---'],
            ['Distance to Pivot', formatPct(s.distance_to_pivot_pct)],
            ['Category', s.category === 'actionable' ? 'BUY ZONE' : 'Building base / Extended'],
          ].map(([label, value]) => (
            <div key={label} style={styles.metric}>
              <span style={styles.metricLabel}>{label}</span>
              <span style={{
                ...styles.metricValue,
                color: label === 'Category' && s.category === 'actionable' ? '#22c55e' : '#e1e5eb',
              }}>
                {value}
              </span>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
