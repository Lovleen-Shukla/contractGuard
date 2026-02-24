import { useCallback, useState } from 'react'
import { usePoll } from '../hooks/usePoll'
import { api } from '../utils/api'
import { formatDistanceToNow } from 'date-fns'

const ISSUE_ICONS = {
  missing_required: '✗',
  wrong_type: '⚡',
  extra_field: '+',
  wrong_format: '~',
}

function DriftEventCard({ event }) {
  const [expanded, setExpanded] = useState(false)
  const time = (() => {
    try { return formatDistanceToNow(new Date(event.created_at), { addSuffix: true }) }
    catch { return 'recently' }
  })()

  return (
    <div className="border border-sentinel-red/20 rounded-lg overflow-hidden bg-sentinel-red/5 animate-slide-in">
      <button
        className="w-full flex items-center gap-3 px-4 py-3 text-left hover:bg-sentinel-red/10 transition-colors"
        onClick={() => setExpanded(v => !v)}
      >
        <span className="text-sentinel-red text-sm">✗</span>
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2">
            <span className="font-mono text-xs text-sentinel-dim">{event.method}</span>
            <span className="font-mono text-sm text-sentinel-accent truncate">{event.endpoint}</span>
          </div>
          <div className="font-mono text-xs text-sentinel-dim mt-0.5">
            {event.diff.length} violation{event.diff.length !== 1 ? 's' : ''} · {time}
          </div>
        </div>
        <div className="flex gap-1">
          {event.diff.slice(0, 3).map((d, i) => (
            <span key={i} className="text-xs" title={d.issue}>
              {ISSUE_ICONS[d.issue] || '?'}
            </span>
          ))}
          {event.diff.length > 3 && (
            <span className="text-xs text-sentinel-dim">+{event.diff.length - 3}</span>
          )}
        </div>
        <span className="text-sentinel-dim text-xs">{expanded ? '▲' : '▼'}</span>
      </button>

      {expanded && (
        <div className="px-4 pb-4 border-t border-sentinel-red/10">
          <div className="mt-3 space-y-2">
            {event.diff.map((item, i) => (
              <div key={i} className="font-mono text-xs flex items-start gap-2 text-sentinel-dim">
                <span className="text-sentinel-red mt-0.5">{ISSUE_ICONS[item.issue] || '?'}</span>
                <div>
                  <span className="text-sentinel-text">{item.field || 'root'}</span>
                  <span className="ml-2 text-sentinel-red/70">{item.issue.replace(/_/g, ' ')}</span>
                  <div className="mt-1 flex gap-3">
                    <span className="text-sentinel-green/70">expected: {item.expected}</span>
                    <span className="text-sentinel-red/70">got: {item.received}</span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

export default function DriftEventsPanel() {
  const fetchEvents = useCallback(() => api.getDriftEvents(30), [])
  const { data, loading, error } = usePoll(fetchEvents, 3000)

  const events = data?.events || []

  return (
    <div className="bg-sentinel-surface border border-sentinel-border rounded-xl overflow-hidden">
      <div className="flex items-center justify-between px-4 py-3 border-b border-sentinel-border bg-sentinel-bg">
        <div className="flex items-center gap-2">
          <span className="text-sentinel-red text-sm">✗</span>
          <span className="font-mono text-xs text-sentinel-dim uppercase tracking-widest">
            Drift Events
          </span>
          {events.length > 0 && (
            <span className="px-2 py-0.5 rounded-full bg-sentinel-red/20 text-sentinel-red text-xs font-mono font-bold">
              {events.length}
            </span>
          )}
        </div>
      </div>

      <div className="overflow-y-auto" style={{ height: '360px' }}>
        {loading && (
          <div className="flex items-center justify-center h-full">
            <div className="text-sentinel-dim font-mono text-xs animate-pulse">SCANNING...</div>
          </div>
        )}

        {error && (
          <div className="p-4 text-sentinel-red font-mono text-xs">✗ {error}</div>
        )}

        {!loading && events.length === 0 && (
          <div className="flex flex-col items-center justify-center h-full gap-2">
            <div className="text-4xl">✓</div>
            <div className="text-sentinel-green font-mono text-sm glow-green">ALL CONTRACTS PASSING</div>
            <div className="text-sentinel-dim font-mono text-xs">No drift detected</div>
          </div>
        )}

        <div className="p-3 space-y-2">
          {events.map(event => (
            <DriftEventCard key={event.id} event={event} />
          ))}
        </div>
      </div>
    </div>
  )
}
