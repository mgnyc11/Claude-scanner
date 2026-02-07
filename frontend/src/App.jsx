import React, { useState, useEffect, useCallback } from 'react'
import Dashboard from './components/Dashboard'
import { fetchScanResults, triggerScan } from './services/api'

const styles = {
  app: {
    fontFamily: '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif',
    backgroundColor: '#0a0e17',
    color: '#e1e5eb',
    minHeight: '100vh',
  },
  header: {
    background: 'linear-gradient(135deg, #0d1321 0%, #1a1f35 100%)',
    borderBottom: '1px solid #2a3045',
    padding: '16px 32px',
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  titleGroup: {
    display: 'flex',
    alignItems: 'center',
    gap: '16px',
  },
  title: {
    fontSize: '22px',
    fontWeight: '700',
    color: '#ffffff',
    margin: 0,
  },
  subtitle: {
    fontSize: '12px',
    color: '#7a8599',
    margin: 0,
    letterSpacing: '0.5px',
  },
  headerRight: {
    display: 'flex',
    alignItems: 'center',
    gap: '20px',
  },
  scanInfo: {
    fontSize: '13px',
    color: '#7a8599',
  },
  scanBtn: {
    padding: '8px 20px',
    backgroundColor: '#2563eb',
    color: '#ffffff',
    border: 'none',
    borderRadius: '6px',
    fontSize: '13px',
    fontWeight: '600',
    cursor: 'pointer',
    transition: 'background-color 0.2s',
  },
  scanBtnDisabled: {
    backgroundColor: '#374151',
    cursor: 'not-allowed',
  },
  statsBar: {
    display: 'flex',
    gap: '24px',
    padding: '12px 32px',
    backgroundColor: '#0d1117',
    borderBottom: '1px solid #1e2433',
  },
  stat: {
    display: 'flex',
    alignItems: 'center',
    gap: '6px',
    fontSize: '13px',
  },
  statLabel: {
    color: '#7a8599',
  },
  statValue: {
    fontWeight: '600',
    color: '#e1e5eb',
  },
  loading: {
    display: 'flex',
    justifyContent: 'center',
    alignItems: 'center',
    height: '400px',
    fontSize: '16px',
    color: '#7a8599',
  },
  error: {
    display: 'flex',
    flexDirection: 'column',
    justifyContent: 'center',
    alignItems: 'center',
    height: '400px',
    gap: '16px',
  },
  errorText: {
    color: '#ef4444',
    fontSize: '14px',
  },
  emptyState: {
    display: 'flex',
    flexDirection: 'column',
    justifyContent: 'center',
    alignItems: 'center',
    height: '400px',
    gap: '16px',
  },
  emptyTitle: {
    fontSize: '18px',
    fontWeight: '600',
    color: '#e1e5eb',
  },
  emptyDesc: {
    fontSize: '14px',
    color: '#7a8599',
    textAlign: 'center',
    maxWidth: '400px',
  },
}

export default function App() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [scanning, setScanning] = useState(false)

  const loadData = useCallback(async () => {
    try {
      setLoading(true)
      setError(null)
      const results = await fetchScanResults()
      setData(results)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    loadData()
    const interval = setInterval(loadData, 60000)
    return () => clearInterval(interval)
  }, [loadData])

  const handleScan = async () => {
    try {
      setScanning(true)
      await triggerScan()
      setTimeout(loadData, 5000)
    } catch (err) {
      setError(err.message)
    } finally {
      setScanning(false)
    }
  }

  const formatDate = (iso) => {
    if (!iso) return 'Never'
    const d = new Date(iso)
    return d.toLocaleString('en-US', {
      month: 'short',
      day: 'numeric',
      hour: 'numeric',
      minute: '2-digit',
      hour12: true,
    })
  }

  return (
    <div style={styles.app}>
      <header style={styles.header}>
        <div style={styles.titleGroup}>
          <div>
            <h1 style={styles.title}>Stock Market Scanner</h1>
            <p style={styles.subtitle}>CANSLIM + MINERVINI METHODOLOGY</p>
          </div>
        </div>
        <div style={styles.headerRight}>
          <span style={styles.scanInfo}>
            Last scan: {data ? formatDate(data.last_scan) : '---'}
          </span>
          <button
            style={{
              ...styles.scanBtn,
              ...(scanning ? styles.scanBtnDisabled : {}),
            }}
            onClick={handleScan}
            disabled={scanning}
          >
            {scanning ? 'Scanning...' : 'Run Scan'}
          </button>
          <button
            style={{ ...styles.scanBtn, backgroundColor: '#374151' }}
            onClick={loadData}
          >
            Refresh
          </button>
        </div>
      </header>

      {data && (
        <div style={styles.statsBar}>
          <div style={styles.stat}>
            <span style={styles.statLabel}>Total:</span>
            <span style={styles.statValue}>{data.total_stocks}</span>
          </div>
          <div style={styles.stat}>
            <span style={styles.statLabel}>Actionable:</span>
            <span style={{ ...styles.statValue, color: '#22c55e' }}>
              {data.actionable_count}
            </span>
          </div>
          <div style={styles.stat}>
            <span style={styles.statLabel}>Watchlist:</span>
            <span style={{ ...styles.statValue, color: '#eab308' }}>
              {data.watchlist_count}
            </span>
          </div>
        </div>
      )}

      <main>
        {loading && !data && <div style={styles.loading}>Loading scan results...</div>}

        {error && !data && (
          <div style={styles.error}>
            <span style={styles.errorText}>{error}</span>
            <button style={styles.scanBtn} onClick={loadData}>
              Retry
            </button>
          </div>
        )}

        {!loading && !error && data && data.total_stocks === 0 && (
          <div style={styles.emptyState}>
            <span style={styles.emptyTitle}>No Scan Results Yet</span>
            <span style={styles.emptyDesc}>
              Click "Run Scan" to execute the scanner. The scan runs automatically
              every morning at 8:00 AM Eastern.
            </span>
            <button style={styles.scanBtn} onClick={handleScan}>
              Run First Scan
            </button>
          </div>
        )}

        {data && data.total_stocks > 0 && (
          <Dashboard
            actionable={data.actionable}
            watchlist={data.watchlist}
          />
        )}
      </main>
    </div>
  )
}
