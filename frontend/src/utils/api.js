/**
 * API client utilities.
 * All fetch calls go through here for consistent error handling.
 */

const BASE = '/api/cg'

async function fetchJSON(url) {
  const res = await fetch(url)
  if (!res.ok) {
    const err = await res.json().catch(() => ({ message: res.statusText }))
    throw new Error(err.message || `HTTP ${res.status}`)
  }
  return res.json()
}

async function postJSON(url, body) {
  const res = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ message: res.statusText }))
    throw new Error(err.message || `HTTP ${res.status}`)
  }
  return res.json()
}

export const api = {
  getLogs: (params = {}) => {
    const q = new URLSearchParams()
    if (params.since) q.set('since', params.since)
    if (params.status && params.status !== 'all') q.set('status', params.status)
    if (params.endpoint) q.set('endpoint', params.endpoint)
    if (params.limit) q.set('limit', params.limit)
    return fetchJSON(`${BASE}/logs?${q}`)
  },

  getStats: () => fetchJSON(`${BASE}/stats`),

  getDriftEvents: (limit = 20) =>
    fetchJSON(`${BASE}/drift-events?limit=${limit}`),

  getAlertRules: () => fetchJSON(`${BASE}/alert-rules`),

  createAlertRule: (data) => postJSON(`${BASE}/alert-rules`, data),

  resolveAlertRule: (id) => postJSON(`${BASE}/alert-rules/${id}/resolve`, {}),

  triggerDemoDrift: () => postJSON(`${BASE}/demo/trigger-drift`, {}),

  // Sample API endpoints (for the demo panel)
  callUsers: () => fetch('/api/users').then(r => r.json()),
  callDriftedUsers: () => fetch('/api/users/drifted').then(r => r.json()),
  callProducts: () => fetch('/api/products').then(r => r.json()),
  callDriftedProducts: () => fetch('/api/products/drifted').then(r => r.json()),
}
