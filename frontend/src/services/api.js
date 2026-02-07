const API_BASE = '/api'

export async function fetchScanResults() {
  const res = await fetch(`${API_BASE}/scan/results`)
  if (!res.ok) throw new Error('Failed to fetch scan results')
  return res.json()
}

export async function fetchActionable() {
  const res = await fetch(`${API_BASE}/scan/actionable`)
  if (!res.ok) throw new Error('Failed to fetch actionable stocks')
  return res.json()
}

export async function fetchWatchlist() {
  const res = await fetch(`${API_BASE}/scan/watchlist`)
  if (!res.ok) throw new Error('Failed to fetch watchlist')
  return res.json()
}

export async function fetchStockDetail(ticker) {
  const res = await fetch(`${API_BASE}/scan/stock/${ticker}`)
  if (!res.ok) throw new Error(`Failed to fetch ${ticker}`)
  return res.json()
}

export async function triggerScan() {
  const res = await fetch(`${API_BASE}/scan/run`, { method: 'POST' })
  if (!res.ok) throw new Error('Failed to trigger scan')
  return res.json()
}

export async function fetchHealth() {
  const res = await fetch(`${API_BASE}/health`)
  if (!res.ok) throw new Error('Health check failed')
  return res.json()
}
