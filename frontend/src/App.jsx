import StatsOverview from './components/StatsOverview'
import TrafficFeed from './components/TrafficFeed'
import DriftEventsPanel from './components/DriftEventsPanel'
import AlertRulesPanel from './components/AlertRulesPanel'
import DemoLauncher from './components/DemoLauncher'

function Header() {
  return (
    <header className="border-b border-sentinel-border bg-sentinel-bg/90 backdrop-blur sticky top-0 z-40">
      <div className="max-w-screen-2xl mx-auto px-6 py-3 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="relative">
            <div className="w-8 h-8 rounded-lg bg-sentinel-accent/20 border border-sentinel-accent/40 flex items-center justify-center text-lg">
              🛡️
            </div>
            <div className="absolute -top-0.5 -right-0.5 w-2.5 h-2.5 rounded-full bg-sentinel-green border-2 border-sentinel-bg animate-pulse" />
          </div>
          <div>
            <div className="font-mono font-bold text-sentinel-accent tracking-wider glow-accent">
              CONTRACTGUARD
            </div>
            <div className="font-mono text-xs text-sentinel-dim tracking-widest">
              API DRIFT SENTINEL
            </div>
          </div>
        </div>

        <div className="flex items-center gap-4">
          <div className="flex items-center gap-2 font-mono text-xs text-sentinel-dim">
            <div className="w-1.5 h-1.5 rounded-full bg-sentinel-green animate-pulse" />
            SENTINEL ONLINE
          </div>
          <div className="text-sentinel-dim/30 font-mono text-xs hidden md:block">
            Monitoring · {new Date().toLocaleDateString()}
          </div>
        </div>
      </div>
    </header>
  )
}

export default function App() {
  return (
    <div className="min-h-screen bg-sentinel-bg">
      {/* Ambient background glow */}
      <div className="fixed top-0 left-1/4 w-96 h-96 bg-sentinel-accent/3 rounded-full blur-3xl pointer-events-none" />
      <div className="fixed bottom-0 right-1/4 w-96 h-96 bg-sentinel-red/3 rounded-full blur-3xl pointer-events-none" />

      <Header />

      <main className="max-w-screen-2xl mx-auto px-6 py-6 space-y-6">
        {/* Stats Row */}
        <StatsOverview />

        {/* Demo Launcher */}
        <DemoLauncher />

        {/* Main Grid */}
        <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
          <TrafficFeed />
          <DriftEventsPanel />
        </div>

        {/* Alert Rules */}
        <AlertRulesPanel />

        {/* Footer */}
        <footer className="text-center text-sentinel-dim/40 font-mono text-xs py-4">
          ContractGuard · API Contract Enforcement · Built with Flask + React
        </footer>
      </main>
    </div>
  )
}
