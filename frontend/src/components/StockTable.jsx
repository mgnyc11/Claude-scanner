import React, { useState } from 'react'
import StockDetail from './StockDetail'

const styles = {
  tableWrapper: {
    overflowX: 'auto',
    borderRadius: '8px',
    border: '1px solid #1e2433',
    backgroundColor: '#0d1117',
  },
  table: {
    width: '100%',
    borderCollapse: 'collapse',
    fontSize: '13px',
  },
  th: {
    padding: '10px 14px',
    textAlign: 'left',
    fontWeight: '600',
    color: '#7a8599',
    borderBottom: '1px solid #1e2433',
    backgroundColor: '#0f1520',
    whiteSpace: 'nowrap',
    cursor: 'pointer',
    userSelect: 'none',
    fontSize: '11px',
    textTransform: 'uppercase',
    letterSpacing: '0.5px',
  },
  thSorted: {
    color: '#2563eb',
  },
  td: {
    padding: '10px 14px',
    borderBottom: '1px solid #141a27',
    whiteSpace: 'nowrap',
  },
  row: {
    cursor: 'pointer',
    transition: 'background-color 0.15s',
  },
  rowHover: {
    backgroundColor: '#141a27',
  },
  rank: {
    fontWeight: '700',
    color: '#7a8599',
    width: '40px',
    textAlign: 'center',
  },
  ticker: {
    fontWeight: '700',
    color: '#ffffff',
    fontSize: '14px',
  },
  name: {
    color: '#7a8599',
    fontSize: '12px',
    maxWidth: '180px',
    overflow: 'hidden',
    textOverflow: 'ellipsis',
  },
  price: {
    fontWeight: '600',
    color: '#e1e5eb',
    textAlign: 'right',
  },
  volume: {
    color: '#7a8599',
    textAlign: 'right',
  },
  positive: {
    color: '#22c55e',
  },
  negative: {
    color: '#ef4444',
  },
  neutral: {
    color: '#7a8599',
  },
  scoreBar: {
    display: 'flex',
    alignItems: 'center',
    gap: '6px',
  },
  scoreBarBg: {
    width: '50px',
    height: '6px',
    backgroundColor: '#1e2433',
    borderRadius: '3px',
    overflow: 'hidden',
  },
  scoreBarFill: {
    height: '100%',
    borderRadius: '3px',
  },
  pattern: {
    padding: '2px 8px',
    borderRadius: '4px',
    fontSize: '11px',
    fontWeight: '600',
    backgroundColor: 'rgba(37, 99, 235, 0.15)',
    color: '#60a5fa',
  },
  pivotDist: {
    fontSize: '12px',
    fontWeight: '600',
  },
  empty: {
    padding: '48px',
    textAlign: 'center',
    color: '#7a8599',
    fontSize: '14px',
  },
}

const COLUMNS = [
  { key: 'rank', label: '#', align: 'center' },
  { key: 'ticker', label: 'Ticker' },
  { key: 'price', label: 'Price', align: 'right' },
  { key: 'volume', label: 'Volume', align: 'right' },
  { key: 'market_cap', label: 'Mkt Cap', align: 'right' },
  { key: 'rs_rating', label: 'RS', align: 'right' },
  { key: 'roe', label: 'ROE', align: 'right' },
  { key: 'eps_growth_quarterly', label: 'EPS Q%', align: 'right' },
  { key: 'composite_score', label: 'Score', align: 'right' },
  { key: 'canslim_score', label: 'CANSLIM', align: 'right' },
  { key: 'minervini_score', label: 'Minervini', align: 'right' },
  { key: 'pivot_pattern', label: 'Pattern' },
  { key: 'distance_to_pivot_pct', label: 'Pivot Dist', align: 'right' },
  { key: 'pct_from_52wk_high', label: '52W High', align: 'right' },
]

function formatNumber(num) {
  if (num === null || num === undefined) return '---'
  if (Math.abs(num) >= 1e12) return `$${(num / 1e12).toFixed(1)}T`
  if (Math.abs(num) >= 1e9) return `$${(num / 1e9).toFixed(1)}B`
  if (Math.abs(num) >= 1e6) return `$${(num / 1e6).toFixed(1)}M`
  return num.toLocaleString()
}

function formatVolume(vol) {
  if (!vol) return '---'
  if (vol >= 1e6) return `${(vol / 1e6).toFixed(1)}M`
  if (vol >= 1e3) return `${(vol / 1e3).toFixed(0)}K`
  return vol.toString()
}

function formatPct(val) {
  if (val === null || val === undefined) return '---'
  const sign = val > 0 ? '+' : ''
  return `${sign}${val.toFixed(1)}%`
}

function getScoreColor(score) {
  if (score >= 80) return '#22c55e'
  if (score >= 60) return '#eab308'
  if (score >= 40) return '#f97316'
  return '#ef4444'
}

export default function StockTable({ stocks, category, emptyMessage }) {
  const [sortKey, setSortKey] = useState('composite_score')
  const [sortDir, setSortDir] = useState('desc')
  const [hoveredRow, setHoveredRow] = useState(null)
  const [selectedTicker, setSelectedTicker] = useState(null)

  if (!stocks || stocks.length === 0) {
    return (
      <div style={styles.tableWrapper}>
        <div style={styles.empty}>{emptyMessage}</div>
      </div>
    )
  }

  const handleSort = (key) => {
    if (sortKey === key) {
      setSortDir(sortDir === 'asc' ? 'desc' : 'asc')
    } else {
      setSortKey(key)
      setSortDir('desc')
    }
  }

  const sorted = [...stocks].sort((a, b) => {
    let aVal = a[sortKey]
    let bVal = b[sortKey]
    if (aVal === null || aVal === undefined) aVal = -Infinity
    if (bVal === null || bVal === undefined) bVal = -Infinity
    if (typeof aVal === 'string') {
      return sortDir === 'asc'
        ? aVal.localeCompare(bVal)
        : bVal.localeCompare(aVal)
    }
    return sortDir === 'asc' ? aVal - bVal : bVal - aVal
  })

  const renderCell = (stock, col) => {
    const val = stock[col.key]

    switch (col.key) {
      case 'rank':
        return <span style={styles.rank}>{stock.rank}</span>

      case 'ticker':
        return (
          <div>
            <div style={styles.ticker}>{stock.ticker}</div>
            <div style={styles.name}>{stock.name}</div>
          </div>
        )

      case 'price':
        return <span style={styles.price}>${val?.toFixed(2) ?? '---'}</span>

      case 'volume':
        return <span style={styles.volume}>{formatVolume(val)}</span>

      case 'market_cap':
        return <span>{formatNumber(val)}</span>

      case 'rs_rating':
        return (
          <span style={{ fontWeight: '700', color: val >= 80 ? '#22c55e' : val >= 70 ? '#eab308' : '#ef4444' }}>
            {val?.toFixed(0) ?? '---'}
          </span>
        )

      case 'roe':
      case 'eps_growth_quarterly':
        return (
          <span style={val > 0 ? styles.positive : val < 0 ? styles.negative : styles.neutral}>
            {val !== null && val !== undefined ? formatPct(val) : '---'}
          </span>
        )

      case 'composite_score':
      case 'canslim_score':
      case 'minervini_score': {
        const color = getScoreColor(val || 0)
        return (
          <div style={styles.scoreBar}>
            <span style={{ fontWeight: '700', color, minWidth: '28px', textAlign: 'right' }}>
              {val?.toFixed(0) ?? '---'}
            </span>
            <div style={styles.scoreBarBg}>
              <div
                style={{
                  ...styles.scoreBarFill,
                  width: `${Math.min(100, val || 0)}%`,
                  backgroundColor: color,
                }}
              />
            </div>
          </div>
        )
      }

      case 'pivot_pattern':
        return val ? <span style={styles.pattern}>{val}</span> : <span style={styles.neutral}>---</span>

      case 'distance_to_pivot_pct':
        if (val === null || val === undefined || val === 0) return <span style={styles.neutral}>---</span>
        return (
          <span style={{
            ...styles.pivotDist,
            color: val >= -2 && val <= 5 ? '#22c55e' : val > 5 ? '#eab308' : '#7a8599',
          }}>
            {formatPct(val)}
          </span>
        )

      case 'pct_from_52wk_high':
        return (
          <span style={val >= -5 ? styles.positive : val >= -15 ? styles.neutral : styles.negative}>
            {formatPct(val)}
          </span>
        )

      default:
        return <span>{val ?? '---'}</span>
    }
  }

  if (selectedTicker) {
    const stock = stocks.find(s => s.ticker === selectedTicker)
    if (stock) {
      return (
        <StockDetail
          stock={stock}
          onBack={() => setSelectedTicker(null)}
        />
      )
    }
  }

  return (
    <div style={styles.tableWrapper}>
      <table style={styles.table}>
        <thead>
          <tr>
            {COLUMNS.map((col) => (
              <th
                key={col.key}
                style={{
                  ...styles.th,
                  textAlign: col.align || 'left',
                  ...(sortKey === col.key ? styles.thSorted : {}),
                }}
                onClick={() => handleSort(col.key)}
              >
                {col.label}
                {sortKey === col.key && (sortDir === 'asc' ? ' \u25B2' : ' \u25BC')}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {sorted.map((stock, i) => (
            <tr
              key={stock.ticker}
              style={{
                ...styles.row,
                ...(hoveredRow === i ? styles.rowHover : {}),
              }}
              onMouseEnter={() => setHoveredRow(i)}
              onMouseLeave={() => setHoveredRow(null)}
              onClick={() => setSelectedTicker(stock.ticker)}
            >
              {COLUMNS.map((col) => (
                <td
                  key={col.key}
                  style={{
                    ...styles.td,
                    textAlign: col.align || 'left',
                  }}
                >
                  {renderCell(stock, col)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
