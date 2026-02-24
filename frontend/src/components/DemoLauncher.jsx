import { useState } from 'react'
import { api } from '../utils/api'

const DEMO_CALLS = [
  {
    id: 'users_ok',
    label: 'GET /api/users',
    desc: 'Correct response ✓',
    fn: () => api.callUsers(),
    type: 'pass',
  },
  {
    id: 'users_drift',
    label: 'GET /api/users/drifted',
    desc: 'user_name ≠ username, missing role, extra field',
    fn: () => api.callDriftedUsers(),
    type: 'fail',
  },
  {
    id: 'products_ok',
    label: 'GET /api/products',
    desc: 'Correct response ✓',
    fn: () => api.callProducts(),
    type: 'pass',
  },
  {
    id: 'products_drift',
    label: 'GET /api/products/drifted',
    desc: 'price_cents: "999" ≠ integer',
    fn: () => api.callDriftedProducts(),
    type: 'fail',
  },
  {
    id: 'burst',
    label: '× 10 Drift Burst',
    desc: 'Fire 10 drifted calls to trigger alert rules',
    fn: async () => {
      for (let i = 0; i < 10; i++) {
        await api.callDriftedUsers()
        await new Promise(r => setTimeout(r, 100))
      }
      return { burst: true }
    },
    type: 'burst',
  },
]

export default function DemoLauncher() {
  const [results, setResults] = useState({})
  const [loading, setLoading] = useState({})

  const fire = async (call) => {
    setLoading(l => ({ ...l, [call.id]: true }))
    setResults(r => ({ ...r, [call.id]: null }))
    try {
      await call.fn()
      setResults(r => ({ ...r, [call.id]: 'fired' }))
    } catch (e) {
      setResults(r => ({ ...r, [call.id]: `error: ${e.message}` }))
    } finally {
      setLoading(l => ({ ...l, [call.id]: false }))
    }
  }

  return (
    <div className="bg-sentinel-surface border border-sentinel-border rounded-xl overflow-hidden">
      <div className="flex items-center gap-2 px-4 py-3 border-b border-sentinel-border bg-sentinel-bg">
        <span className="text-sentinel-accent">▶</span>
        <span className="font-mono text-xs text-sentinel-dim uppercase tracking-widest">Demo Launcher</span>
        <span className="text-sentinel-dim/50 font-mono text-xs">— fire API calls to see ContractGuard react</span>
      </div>
      <div className="p-4 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
        {DEMO_CALLS.map(call => (
          <button
            key={call.id}
            onClick={() => fire(call)}
            disabled={loading[call.id]}
            className={`text-left p-3 rounded-lg border transition-all font-mono text-xs group ${
              call.type === 'fail'
                ? 'border-sentinel-red/30 hover:border-sentinel-red/60 hover:bg-sentinel-red/10'
                : call.type === 'burst'
                ? 'border-sentinel-amber/30 hover:border-sentinel-amber/60 hover:bg-sentinel-amber/10'
                : 'border-sentinel-green/30 hover:border-sentinel-green/60 hover:bg-sentinel-green/10'
            } disabled:opacity-50`}
          >
            <div className={`font-semibold mb-1 ${
              call.type === 'fail' ? 'text-sentinel-red'
              : call.type === 'burst' ? 'text-sentinel-amber'
              : 'text-sentinel-green'
            }`}>
              {loading[call.id] ? '⟳ firing...' : call.label}
            </div>
            <div className="text-sentinel-dim">{call.desc}</div>
            {results[call.id] === 'fired' && (
              <div className="text-sentinel-accent mt-1">→ check dashboard ↑</div>
            )}
          </button>
        ))}
      </div>
    </div>
  )
}
