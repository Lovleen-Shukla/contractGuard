import { useCallback } from 'react'
import { usePoll } from '../hooks/usePoll'
import { api } from '../utils/api'

function StatCard({ label, value, sub, color = 'accent' }) {
  const colors = {
    accent: 'text-sentinel-accent border-sentinel-accent/20',
    green: 'text-sentinel-green border-sentinel-green/20',
    red: 'text-sentinel-red border-sentinel-red/20',
    amber: 'text-sentinel-amber border-sentinel-amber/20',
  }

  return (
    <div className={`bg-sentinel-surface border ${colors[color]} rounded-lg p-4 border-glow-accent`}>
      <div className="text-sentinel-dim text-xs font-mono uppercase tracking-widest mb-2">{label}</div>
      <div className={`text-3xl font-mono font-bold ${colors[color].split(' ')[0]}`}>{value}</div>
      {sub && <div className="text-sentinel-dim text-xs mt-1 font-mono">{sub}</div>}
    </div>
  )
}

export default function StatsOverview() {
  const fetchStats = useCallback(() => api.getStats(), [])
  const { data: stats, loading } = usePoll(fetchStats, 3000)

  if (loading || !stats) {
    return (
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3">
        {Array.from({ length: 6 }).map((_, i) => (
          <div key={i} className="bg-sentinel-surface border border-sentinel-border rounded-lg p-4 animate-pulse h-24" />
        ))}
      </div>
    )
  }

  const passRateColor = stats.pass_rate >= 90 ? 'green' : stats.pass_rate >= 70 ? 'amber' : 'red'

  return (
    <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3">
      <StatCard label="Total Requests" value={stats.total_requests.toLocaleString()} color="accent" />
      <StatCard
        label="Drift Events"
        value={stats.drift_count}
        color={stats.drift_count > 0 ? 'red' : 'green'}
        sub={stats.drift_count > 0 ? '⚠ contract violations' : '✓ all clear'}
      />
      <StatCard
        label="Pass Rate"
        value={`${stats.pass_rate}%`}
        color={passRateColor}
      />
      <StatCard label="Endpoints" value={stats.endpoints_monitored} color="accent" sub="monitored" />
      <StatCard
        label="Alert Rules"
        value={stats.active_alert_rules}
        color="green"
        sub="active"
      />
      <StatCard
        label="Triggered"
        value={stats.triggered_alert_rules}
        color={stats.triggered_alert_rules > 0 ? 'red' : 'green'}
        sub="alerts"
      />
    </div>
  )
}
