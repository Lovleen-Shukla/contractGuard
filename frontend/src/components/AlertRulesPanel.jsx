import { useCallback, useState } from 'react'
import { usePoll } from '../hooks/usePoll'
import { api } from '../utils/api'

const STATE_CONFIG = {
  active: { color: 'text-sentinel-green', bg: 'bg-sentinel-green/10 border-sentinel-green/30', label: '● ACTIVE' },
  triggered: { color: 'text-sentinel-red', bg: 'bg-sentinel-red/10 border-sentinel-red/30', label: '⚠ TRIGGERED' },
  resolved: { color: 'text-sentinel-dim', bg: 'bg-sentinel-muted border-sentinel-border', label: '✓ RESOLVED' },
}

function AlertRuleRow({ rule, onResolve }) {
  const cfg = STATE_CONFIG[rule.state] || STATE_CONFIG.active
  const [resolving, setResolving] = useState(false)

  const handleResolve = async () => {
    setResolving(true)
    try { await onResolve(rule.id) }
    finally { setResolving(false) }
  }

  return (
    <div className={`border rounded-lg px-4 py-3 flex items-center gap-3 font-mono text-xs ${
      rule.state === 'triggered' ? 'border-sentinel-red/30 bg-sentinel-red/5 animate-pulse-red' : 'border-sentinel-border'
    }`}>
      <div className="flex-1 min-w-0">
        <div className="text-sentinel-text font-semibold text-sm truncate">{rule.name}</div>
        <div className="text-sentinel-dim mt-0.5">
          <span className="text-sentinel-accent">{rule.endpoint}</span>
          <span className="ml-2">· {rule.threshold} drifts in {rule.window_minutes}m</span>
        </div>
      </div>
      <span className={`px-2 py-0.5 rounded border text-xs ${cfg.bg} ${cfg.color} font-bold`}>
        {cfg.label}
      </span>
      {rule.state === 'triggered' && (
        <button
          onClick={handleResolve}
          disabled={resolving}
          className="px-3 py-1 rounded border border-sentinel-accent/40 text-sentinel-accent hover:bg-sentinel-accent/10 transition-colors disabled:opacity-50"
        >
          {resolving ? '...' : 'RESOLVE'}
        </button>
      )}
    </div>
  )
}

function CreateRuleForm({ onCreated, onCancel }) {
  const [form, setForm] = useState({
    name: '',
    endpoint: '/api/',
    threshold: 3,
    window_minutes: 10,
  })
  const [error, setError] = useState(null)
  const [loading, setLoading] = useState(false)

  const handleSubmit = async () => {
    setLoading(true)
    setError(null)
    try {
      await api.createAlertRule({
        ...form,
        threshold: Number(form.threshold),
        window_minutes: Number(form.window_minutes),
      })
      onCreated()
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  const field = (key, label, type = 'text') => (
    <div>
      <label className="text-sentinel-dim text-xs font-mono uppercase tracking-wider block mb-1">{label}</label>
      <input
        type={type}
        value={form[key]}
        onChange={e => setForm(f => ({ ...f, [key]: e.target.value }))}
        className="w-full bg-sentinel-bg border border-sentinel-border rounded px-3 py-2 text-sentinel-text font-mono text-xs focus:border-sentinel-accent/50 outline-none"
      />
    </div>
  )

  return (
    <div className="border border-sentinel-accent/30 rounded-lg p-4 bg-sentinel-accent/5">
      <div className="text-sentinel-accent font-mono text-xs uppercase tracking-widest mb-4">New Alert Rule</div>
      <div className="grid grid-cols-2 gap-3 mb-3">
        {field('name', 'Rule Name')}
        {field('endpoint', 'Endpoint')}
        {field('threshold', 'Drift Threshold', 'number')}
        {field('window_minutes', 'Window (minutes)', 'number')}
      </div>
      {error && <div className="text-sentinel-red text-xs font-mono mb-3">✗ {error}</div>}
      <div className="flex gap-2">
        <button
          onClick={handleSubmit}
          disabled={loading}
          className="px-4 py-1.5 rounded bg-sentinel-accent/20 border border-sentinel-accent/40 text-sentinel-accent font-mono text-xs hover:bg-sentinel-accent/30 transition-colors disabled:opacity-50"
        >
          {loading ? 'CREATING...' : 'CREATE RULE'}
        </button>
        <button
          onClick={onCancel}
          className="px-4 py-1.5 rounded border border-sentinel-border text-sentinel-dim font-mono text-xs hover:text-sentinel-text transition-colors"
        >
          CANCEL
        </button>
      </div>
    </div>
  )
}

export default function AlertRulesPanel() {
  const [showCreate, setShowCreate] = useState(false)
  const [error, setError] = useState(null)

  const fetchRules = useCallback(() => api.getAlertRules(), [])
  const { data, loading, refresh } = usePoll(fetchRules, 4000)

  const handleResolve = async (id) => {
    try {
      await api.resolveAlertRule(id)
      refresh()
    } catch (e) {
      setError(e.message)
    }
  }

  const rules = data?.rules || []
  const triggered = rules.filter(r => r.state === 'triggered')

  return (
    <div className="bg-sentinel-surface border border-sentinel-border rounded-xl overflow-hidden">
      <div className="flex items-center justify-between px-4 py-3 border-b border-sentinel-border bg-sentinel-bg">
        <div className="flex items-center gap-2">
          <span className="text-sentinel-amber">⚑</span>
          <span className="font-mono text-xs text-sentinel-dim uppercase tracking-widest">Alert Rules</span>
          {triggered.length > 0 && (
            <span className="px-2 py-0.5 rounded-full bg-sentinel-red/20 text-sentinel-red text-xs font-mono font-bold animate-pulse">
              {triggered.length} TRIGGERED
            </span>
          )}
        </div>
        <button
          onClick={() => setShowCreate(v => !v)}
          className="px-3 py-1 rounded border border-sentinel-accent/40 text-sentinel-accent font-mono text-xs hover:bg-sentinel-accent/10 transition-colors"
        >
          + NEW RULE
        </button>
      </div>

      <div className="p-4 space-y-3 overflow-y-auto" style={{ maxHeight: '360px' }}>
        {showCreate && (
          <CreateRuleForm
            onCreated={() => { setShowCreate(false); refresh() }}
            onCancel={() => setShowCreate(false)}
          />
        )}

        {error && (
          <div className="text-sentinel-red text-xs font-mono px-2">✗ {error}</div>
        )}

        {loading && !data && (
          <div className="text-sentinel-dim font-mono text-xs text-center py-6 animate-pulse">LOADING...</div>
        )}

        {!loading && rules.length === 0 && (
          <div className="text-center py-6">
            <div className="text-sentinel-dim font-mono text-xs">No alert rules configured.</div>
            <div className="text-sentinel-dim/50 font-mono text-xs mt-1">Create one to monitor drift thresholds.</div>
          </div>
        )}

        {rules.map(rule => (
          <AlertRuleRow key={rule.id} rule={rule} onResolve={handleResolve} />
        ))}
      </div>
    </div>
  )
}
