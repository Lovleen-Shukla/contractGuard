import { useState, useCallback, useRef, useEffect } from 'react'
import { usePoll } from '../hooks/usePoll'
import { api } from '../utils/api'
import { formatDistanceToNow } from 'date-fns'
import DriftDiffModal from './DriftDiffModal'

const STATUS_CONFIG = {
  pass: {
    dot: 'bg-sentinel-green animate-pulse-green',
    row: 'border-sentinel-green/10 hover:border-sentinel-green/30',
    badge: 'bg-sentinel-green/10 text-sentinel-green border border-sentinel-green/30',
    icon: '✓',
  },
  fail: {
    dot: 'bg-sentinel-red animate-pulse-red',
    row: 'border-sentinel-red/20 hover:border-sentinel-red/40 bg-sentinel-red/5',
    badge: 'bg-sentinel-red/10 text-sentinel-red border border-sentinel-red/30',
    icon: '✗',
  },
  unchecked: {
    dot: 'bg-sentinel-dim',
    row: 'border-sentinel-border hover:border-sentinel-muted',
    badge: 'bg-sentinel-muted text-sentinel-dim border border-sentinel-border',
    icon: '?',
  },
}

function LogRow({ log, onClick }) {
  const cfg = STATUS_CONFIG[log.validation_status] || STATUS_CONFIG.unchecked
  const time = (() => {
    try { return formatDistanceToNow(new Date(log.created_at), { addSuffix: true }) }
    catch { return 'just now' }
  })()

  return (
    <div
      className={`flex items-center gap-3 px-4 py-2.5 border rounded-md cursor-pointer transition-all duration-200 font-mono text-xs animate-slide-in ${cfg.row}`}
      onClick={() => log.validation_status === 'fail' && log.drift_event_id && onClick(log)}
    >
      <div className={`w-2 h-2 rounded-full flex-shrink-0 ${cfg.dot}`} aria-hidden />
      <span className={`px-1.5 py-0.5 rounded text-xs font-bold ${cfg.badge}`}>
        {cfg.icon} {log.validation_status.toUpperCase()}
      </span>
      <span className="text-sentinel-dim text-xs px-1.5 py-0.5 rounded bg-sentinel-muted/50">
        {log.method}
      </span>
      <span className="text-sentinel-text flex-1 truncate">{log.endpoint}</span>
      <span className="text-sentinel-dim">{log.status_code}</span>
      <span className="text-sentinel-dim">{log.response_time_ms}ms</span>
      <span className="text-sentinel-dim/60 w-24 text-right">{time}</span>
      {log.validation_status === 'fail' && (
        <span className="text-sentinel-accent text-xs">→ diff</span>
      )}
    </div>
  )
}

export default function TrafficFeed() {
  const [filter, setFilter] = useState('all')
  const [selectedLog, setSelectedLog] = useState(null)
  const feedRef = useRef(null)
  const [autoScroll, setAutoScroll] = useState(true)

  const fetchLogs = useCallback(
    () => api.getLogs({ status: filter, limit: 80 }),
    [filter]
  )
  const { data, loading, error } = usePoll(fetchLogs, 2000)

  // Auto-scroll to top on new data
  useEffect(() => {
    if (autoScroll && feedRef.current) {
      feedRef.current.scrollTop = 0
    }
  }, [data, autoScroll])

  const logs = data?.logs || []

  return (
    <div className="bg-sentinel-surface border border-sentinel-border rounded-xl overflow-hidden">
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3 border-b border-sentinel-border bg-sentinel-bg">
        <div className="flex items-center gap-2">
          <div className="w-2 h-2 rounded-full bg-sentinel-green animate-pulse" />
          <span className="font-mono text-xs text-sentinel-dim uppercase tracking-widest">
            Live Traffic Feed
          </span>
          {data && (
            <span className="text-sentinel-dim/60 text-xs">({data.total} total)</span>
          )}
        </div>

        <div className="flex items-center gap-2">
          {/* Filter buttons */}
          {['all', 'pass', 'fail'].map(f => (
            <button
              key={f}
              onClick={() => setFilter(f)}
              className={`px-3 py-1 rounded font-mono text-xs transition-all ${
                filter === f
                  ? f === 'fail' ? 'bg-sentinel-red/20 text-sentinel-red border border-sentinel-red/40'
                  : f === 'pass' ? 'bg-sentinel-green/20 text-sentinel-green border border-sentinel-green/40'
                  : 'bg-sentinel-accent/20 text-sentinel-accent border border-sentinel-accent/40'
                  : 'text-sentinel-dim hover:text-sentinel-text border border-transparent'
              }`}
            >
              {f.toUpperCase()}
            </button>
          ))}

          <button
            onClick={() => setAutoScroll(v => !v)}
            className={`px-3 py-1 rounded font-mono text-xs border transition-all ${
              autoScroll
                ? 'border-sentinel-accent/40 text-sentinel-accent'
                : 'border-sentinel-border text-sentinel-dim'
            }`}
          >
            {autoScroll ? '⬆ AUTO' : '⏸ PAUSED'}
          </button>
        </div>
      </div>

      {/* Feed */}
      <div
        ref={feedRef}
        className="overflow-y-auto"
        style={{ height: '420px' }}
      >
        {loading && (
          <div className="flex items-center justify-center h-full">
            <div className="text-sentinel-dim font-mono text-xs animate-pulse">
              CONNECTING TO SENTINEL...
            </div>
          </div>
        )}

        {error && (
          <div className="flex items-center justify-center h-full">
            <div className="text-sentinel-red font-mono text-xs">
              ✗ FEED ERROR: {error}
            </div>
          </div>
        )}

        {!loading && !error && logs.length === 0 && (
          <div className="flex flex-col items-center justify-center h-full gap-2">
            <div className="text-sentinel-dim font-mono text-xs">NO TRAFFIC DETECTED</div>
            <div className="text-sentinel-dim/50 font-mono text-xs">Make API calls to see them here</div>
          </div>
        )}

        <div className="flex flex-col gap-1 p-2">
          {logs.map(log => (
            <LogRow key={log.id} log={log} onClick={setSelectedLog} />
          ))}
        </div>
      </div>

      {/* Drift modal */}
      {selectedLog && (
        <DriftDiffModal
          log={selectedLog}
          onClose={() => setSelectedLog(null)}
        />
      )}
    </div>
  )
}
