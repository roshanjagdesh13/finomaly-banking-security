import { useQuery } from '@tanstack/react-query'
import { Activity, AlertTriangle, Clock, Shield, Inbox } from 'lucide-react'
import { Link } from 'react-router-dom'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { cn } from '@/lib/utils'
import { analyticsAPI, type MonitoringDashboard } from '@/services/api'

const levels = [
  { key: 'critical', label: 'Critical', color: 'bg-red-500' },
  { key: 'high', label: 'High', color: 'bg-orange-500' },
  { key: 'moderate', label: 'Moderate', color: 'bg-yellow-500' },
  { key: 'low', label: 'Low', color: 'bg-green-500' },
] as const

export function DashboardPage() {
  const summary = useQuery<MonitoringDashboard>({
    queryKey: ['dashboard-stats'],
    queryFn: analyticsAPI.getDashboardStats,
    refetchInterval: 15_000,
    retry: false,
  })
  const data = summary.data
  const metrics = data ? [
    { label: 'Transactions', value: data.transactions, detail: `${data.assessed.toLocaleString()} assessed`, Icon: Activity, color: 'bg-blue-500/10 text-blue-500' },
    { label: 'Flagged', value: data.flagged, detail: 'Marked suspicious', Icon: AlertTriangle, color: 'bg-orange-500/10 text-orange-500' },
    { label: 'Confirmed fraud', value: data.confirmed_fraud, detail: 'Recorded outcomes', Icon: Shield, color: 'bg-red-500/10 text-red-500' },
    { label: 'Open alerts', value: data.open_alerts, detail: 'New, investigating or escalated', Icon: Inbox, color: 'bg-violet-500/10 text-violet-500' },
  ] : []

  return (
    <div className="space-y-6 pb-12">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <div className="mb-2 flex items-center gap-2">
            <span className="text-xs font-medium uppercase tracking-widest text-primary">Analyst workspace</span>
            {import.meta.env.VITE_FINOMALY_DEMO === 'true' && <Badge variant="outline">Synthetic demo</Badge>}
          </div>
          <h1 className="text-2xl font-semibold tracking-tight sm:text-3xl">Fraud Monitoring</h1>
          <p className="mt-1 text-sm text-muted-foreground">Transaction activity and analyst alerts over the last 24 hours.</p>
        </div>
        <div className="flex items-center gap-2 text-xs text-muted-foreground">
          <Clock className="h-4 w-4" />
          {data ? `Updated ${new Date(data.generated_at).toLocaleTimeString()} · refreshes every 15s` : 'Last 24 hours'}
        </div>
      </div>

      {summary.isPending && <p role="status" className="text-sm text-muted-foreground">Loading dashboard…</p>}
      {summary.isError && (
        <div role="alert" className="rounded-lg border border-destructive/40 p-4 text-sm">
          {data ? 'Refresh failed. The last successful results are shown.' : 'Dashboard data is unavailable.'}
          <button type="button" onClick={() => summary.refetch()} className="ml-3 font-medium text-primary hover:underline">Try again</button>
        </div>
      )}
      {data && (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            {metrics.map(({ label, value, detail, Icon, color }) => (
              <Card key={label}>
                <CardContent className="flex items-start justify-between gap-2 p-5">
                  <div>
                    <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">{label}</p>
                    <p className="mt-1 text-3xl font-semibold tracking-tight">{value.toLocaleString()}</p>
                    <p className="mt-2 text-xs text-muted-foreground">{detail}</p>
                  </div>
                  <div className={cn('rounded-lg p-2', color)}><Icon className="h-4 w-4" /></div>
                </CardContent>
              </Card>
            ))}
          </div>

          <Card>
            <CardHeader className="flex flex-row items-start justify-between gap-3 space-y-0 border-b border-border">
              <div>
                <CardTitle className="text-base">Recent High-Risk Alerts</CardTitle>
                <p className="mt-1 text-xs text-muted-foreground">High and critical alerts recorded in the last 24 hours.</p>
              </div>
              <Link to="/alerts" className="text-sm font-medium text-primary hover:underline">View all alerts →</Link>
            </CardHeader>
            <CardContent className="divide-y divide-border p-0">
              {data.recent_alerts.length === 0 && <p className="p-5 text-sm text-muted-foreground">No high-risk alerts in this window.</p>}
              {data.recent_alerts.map(alert => (
                <div key={alert.id} className="flex flex-wrap items-start justify-between gap-3 px-5 py-4">
                  <div>
                    <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
                      <span className="font-mono">{alert.transaction_reference}</span>
                      <Badge variant="outline" className={alert.severity === 'critical' ? 'text-red-400' : 'text-orange-400'}>{alert.severity} · {alert.risk_score}/100</Badge>
                    </div>
                    <p className="mt-2 text-sm font-medium">{alert.title}</p>
                  </div>
                  <div className="text-right">
                    <p className="text-sm font-semibold">{new Intl.NumberFormat(undefined, { style: 'currency', currency: alert.currency }).format(Number(alert.amount))}</p>
                    <p className="mt-1 text-xs text-muted-foreground">{alert.status.replace(/_/g, ' ')} · {new Date(alert.timestamp).toLocaleTimeString()}</p>
                  </div>
                </div>
              ))}
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="border-b border-border">
              <CardTitle className="text-base">Risk Distribution</CardTitle>
              <p className="mt-1 text-xs text-muted-foreground">Transactions with a recorded assessment.</p>
            </CardHeader>
            <CardContent className="grid gap-4 p-5 sm:grid-cols-2">
              {levels.map(({ key, label, color }) => {
                const count = data.risk_distribution[key] ?? 0
                const percentage = data.assessed ? count / data.assessed * 100 : 0
                return (
                  <div key={key}>
                    <div className="mb-2 flex items-center justify-between text-sm">
                      <span>{label}</span>
                      <span className="text-muted-foreground">{count.toLocaleString()} · {percentage.toFixed(1)}%</span>
                    </div>
                    <div className="h-2 overflow-hidden rounded-full bg-secondary">
                      <div className={cn('h-full', color)} style={{ width: `${percentage}%` }} />
                    </div>
                  </div>
                )
              })}
            </CardContent>
          </Card>
        </>
      )}
    </div>
  )
}
