import { useEffect, useState, useCallback } from 'react'
import { api } from '../utils/api'

const ISSUE_CONFIG = {
  missing_required: { icon: '✗', label: 'MISSING', color: 'text-sentinel-red', bg: 'bg-sentinel-red/10' },
  wrong_type: { icon: '⚡', label: 'WRONG TYPE', color: 'text-sentinel-amber', bg: 'bg-sentinel-amber/10' },
  extra_field: { icon: '+', label: 'EXTRA FIELD', color: 'text-sentinel-accent', bg: 'bg-sentinel-accent/10' },
  wrong_format: { icon: '~', label: 'BAD FORMAT', color: 'text-sentinel-amber', bg: 'bg-sentinel-amber/10' },
}

function DiffRow({ item }) {
  const cfg = ISSUE_CONFIG[item.issue] || { icon: '?', label: item.issue, color: 'text-sentinel-dim', bg: 'bg-sentinel-muted' }

  return (
    <div className={`${cfg.bg} border border-sentinel-border/50 rounded-lg p-3 font-mono text-xs`}>
      <div className="flex items-center gap-2 mb-2">
        <span className={`${cfg.color} font-bold`}>{cfg.icon}</span>
        <span className={`${cfg.color} font-bold tracking-wider`}>{cfg.label}</span>
        <span className="text-sentinel-text font-semibold">{item.field || 'root'}</span>
      </div>
      <div className="grid grid-cols-2 gap-2">
        <div className="bg-sentinel-green/10 border border-sentinel-green/20 rounded p-2">
          <div className="text-sentinel-green/60 text-xs mb-1">EXPECTED</div>
          <div className="text-sentinel-green">{item.expected}</div>
        </div>
        <div className="bg-sentinel-red/10 border border-sentinel-red/20 rounded p-2">
          <div className="text-sentinel-red/60 text-xs mb-1">RECEIVED</div>
          <div className="text-sentinel-red">{item.received}</div>
        </div>
      </div>
    </div>
  )
}

export default function DriftDiffModal({ log, onClose }) {
  const [event, setEvent] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    if (!log.drift_event_id) return
    api.getDriftEvents(50)
      .then(data => {
        const found = data.events.find(e => e.id === log.drift_event_id)
        setEvent(found || null)
      })
      .catch(() => setEvent(null))
      .finally(() => setLoading(false))
  }, [log.drift_event_id])

  // Close on Escape
  useEffect(() => {
    const handler = (e) => { if (e.key === 'Escape') onClose() }
    window.addEventListener('keydown', handler)
    return () => window.removeEventListener('keydown', handler)
  }, [onClose])

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm animate-fade-in"
      onClick={e => e.target === e.currentTarget && onClose()}
    >
      <div className="bg-sentinel-surface border border-sentinel-red/40 border-glow-red rounded-xl w-full max-w-2xl max-h-[80vh] flex flex-col">
        {/* Header */}
        <div className="flex items-center justify-between px-5 py-4 border-b border-sentinel-border">
          <div>
            <div className="flex items-center gap-2 mb-1">
              <span className="text-sentinel-red font-mono text-xs font-bold tracking-widest">
                ✗ CONTRACT DRIFT DETECTED
              </span>
            </div>
            <div className="font-mono text-sm text-sentinel-text">
              <span className="text-sentinel-dim">{log.method}</span>{' '}
              <span className="text-sentinel-accent">{log.endpoint}</span>
              <span className="text-sentinel-dim ml-2">→ {log.status_code}</span>
            </div>
          </div>
          <button
            onClick={onClose}
            className="text-sentinel-dim hover:text-sentinel-text transition-colors text-xl w-8 h-8 flex items-center justify-center rounded hover:bg-sentinel-muted"
          >
            ✕
          </button>
        </div>

        {/* Body */}
        <div className="flex-1 overflow-y-auto p-5">
          {loading && (
            <div className="text-sentinel-dim font-mono text-xs animate-pulse text-center py-8">
              LOADING DIFF...
            </div>
          )}

          {!loading && !event && (
            <div className="text-sentinel-dim font-mono text-xs text-center py-8">
              Drift event details not found
            </div>
          )}

          {!loading && event && (
            <div>
              <div className="text-sentinel-dim font-mono text-xs mb-4 uppercase tracking-widest">
                {event.diff.length} violation{event.diff.length !== 1 ? 's' : ''} found
              </div>
              <div className="flex flex-col gap-3">
                {event.diff.map((item, i) => (
                  <DiffRow key={i} item={item} />
                ))}
              </div>

              <div className="mt-4 p-3 bg-sentinel-muted/30 rounded-lg border border-sentinel-border">
                <div className="text-sentinel-dim font-mono text-xs">
                  💡 This response did not match the OpenAPI spec. Check your Flask route
                  and update either the response or the spec in <code className="text-sentinel-accent">openapi.yaml</code>.
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
