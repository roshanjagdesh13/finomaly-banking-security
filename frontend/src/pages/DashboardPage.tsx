import { useQuery } from '@tanstack/react-query'
import { 
  AlertTriangle, 
  Shield, 
  DollarSign, 
  Activity,
  ArrowUp,
  ArrowDown,
  Clock,
  CheckCircle2
} from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { cn } from '@/lib/utils'

interface DashboardStats {
  total_transactions_24h: number
  processed_volume: number
  suspicious_transactions: number
  confirmed_fraud: number
  value_at_stake: number
  alerts_open: number
  detection_accuracy: number
  avg_response_time: number
}

interface RecentAlert {
  id: string
  amount: number
  risk_score: number
  customer_name: string
  description: string
  timestamp: string
  status: string
}

export function DashboardPage() {
  const { data: stats } = useQuery<DashboardStats>({
    queryKey: ['dashboard-stats'],
    queryFn: async () => {
      return {
        total_transactions_24h: 3842910,
        processed_volume: 1248584000,
        suspicious_transactions: 4192,
        confirmed_fraud: 184,
        value_at_stake: 3819450,
        alerts_open: 47,
        detection_accuracy: 99.4,
        avg_response_time: 12.3
      }
    },
    refetchInterval: 30000
  })

  const { data: recentAlerts } = useQuery<RecentAlert[]>({
    queryKey: ['recent-alerts'],
    queryFn: async () => {
      return [
        {
          id: 'TXN-89216',
          amount: 184200.00,
          risk_score: 94,
          customer_name: 'Vanguard Corp',
          description: 'Cross-border wire - velocity anomaly detected',
          timestamp: new Date().toISOString(),
          status: 'under_review'
        },
        {
          id: 'TXN-89211',
          amount: 14850.00,
          risk_score: 88,
          customer_name: 'Marcus Chen',
          description: 'Device fingerprint mismatch',
          timestamp: new Date(Date.now() - 3600000).toISOString(),
          status: 'investigating'
        },
        {
          id: 'TXN-89209',
          amount: 4999.00,
          risk_score: 76,
          customer_name: 'Sarah Jenkins',
          description: 'Unusual merchant category - structuring pattern',
          timestamp: new Date(Date.now() - 7200000).toISOString(),
          status: 'open'
        }
      ]
    },
    refetchInterval: 15000
  })

  const getRiskColor = (score: number) => {
    if (score >= 85) return 'text-red-400'
    if (score >= 70) return 'text-orange-400'
    if (score >= 40) return 'text-yellow-400'
    return 'text-green-400'
  }

  const getStatusBadge = (status: string) => {
    const variants: Record<string, string> = {
      under_review: 'bg-orange-500/10 text-orange-400 border-orange-500/20',
      investigating: 'bg-blue-500/10 text-blue-400 border-blue-500/20',
      open: 'bg-red-500/10 text-red-400 border-red-500/20',
      resolved: 'bg-green-500/10 text-green-400 border-green-500/20'
    }
    return variants[status] || variants.open
  }

  return (
    <div className="space-y-6 pb-16">
      {/* Page Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Fraud Monitoring</h1>
          <p className="text-sm text-muted-foreground mt-1">
            Real-time transaction surveillance and risk assessment
          </p>
        </div>
        <div className="flex items-center gap-2 text-sm text-muted-foreground">
          <Clock className="h-4 w-4" />
          <span>Last 24 hours</span>
        </div>
      </div>

      {/* Key Metrics */}
      <div className="grid gap-4 grid-cols-1 sm:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardContent className="p-5">
            <div className="flex items-start justify-between">
              <div>
                <p className="text-xs text-muted-foreground uppercase tracking-wide mb-1">
                  Transactions
                </p>
                <p className="text-2xl font-semibold tracking-tight">
                  {stats?.total_transactions_24h.toLocaleString()}
                </p>
                <div className="flex items-center gap-1 mt-2 text-xs">
                  <ArrowUp className="h-3 w-3 text-green-500" />
                  <span className="text-green-500 font-medium">13.2%</span>
                  <span className="text-muted-foreground">vs. yesterday</span>
                </div>
              </div>
              <div className="p-2 bg-blue-500/10 rounded-lg">
                <Activity className="h-4 w-4 text-blue-500" />
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-5">
            <div className="flex items-start justify-between">
              <div>
                <p className="text-xs text-muted-foreground uppercase tracking-wide mb-1">
                  Suspicious
                </p>
                <p className="text-2xl font-semibold tracking-tight">
                  {stats?.suspicious_transactions.toLocaleString()}
                </p>
                <div className="flex items-center gap-1 mt-2 text-xs">
                  <span className="text-orange-500 font-medium">0.11%</span>
                  <span className="text-muted-foreground">detection rate</span>
                </div>
              </div>
              <div className="p-2 bg-orange-500/10 rounded-lg">
                <AlertTriangle className="h-4 w-4 text-orange-500" />
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-5">
            <div className="flex items-start justify-between">
              <div>
                <p className="text-xs text-muted-foreground uppercase tracking-wide mb-1">
                  Confirmed Fraud
                </p>
                <p className="text-2xl font-semibold tracking-tight">
                  {stats?.confirmed_fraud}
                </p>
                <div className="flex items-center gap-1 mt-2 text-xs">
                  <ArrowDown className="h-3 w-3 text-green-500" />
                  <span className="text-green-500 font-medium">8.2%</span>
                  <span className="text-muted-foreground">reduction</span>
                </div>
              </div>
              <div className="p-2 bg-red-500/10 rounded-lg">
                <Shield className="h-4 w-4 text-red-500" />
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-5">
            <div className="flex items-start justify-between">
              <div>
                <p className="text-xs text-muted-foreground uppercase tracking-wide mb-1">
                  Value Protected
                </p>
                <p className="text-2xl font-semibold tracking-tight">
                  ${(stats?.value_at_stake || 0 / 1000).toFixed(1)}M
                </p>
                <div className="flex items-center gap-1 mt-2 text-xs">
                  <CheckCircle2 className="h-3 w-3 text-green-500" />
                  <span className="text-muted-foreground">92 holds active</span>
                </div>
              </div>
              <div className="p-2 bg-green-500/10 rounded-lg">
                <DollarSign className="h-4 w-4 text-green-500" />
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* System Performance Metrics */}
      <div className="grid gap-4 grid-cols-1 lg:grid-cols-3">
        <Card>
          <CardContent className="p-5">
            <div className="flex items-center justify-between mb-3">
              <p className="text-sm font-medium">Detection Accuracy</p>
              <Badge variant="outline" className="badge-info">
                Active ML
              </Badge>
            </div>
            <div className="flex items-baseline gap-2">
              <p className="text-3xl font-semibold tracking-tight">{stats?.detection_accuracy}%</p>
              <p className="text-xs text-muted-foreground">precision</p>
            </div>
            <div className="mt-3 h-1 bg-secondary rounded-full overflow-hidden">
              <div 
                className="h-full bg-green-500" 
                style={{ width: `${stats?.detection_accuracy}%` }}
              />
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-5">
            <div className="flex items-center justify-between mb-3">
              <p className="text-sm font-medium">Avg Response Time</p>
              <Badge variant="outline" className="badge-info">
                Real-time
              </Badge>
            </div>
            <div className="flex items-baseline gap-2">
              <p className="text-3xl font-semibold tracking-tight">{stats?.avg_response_time}ms</p>
              <p className="text-xs text-green-500 font-medium">-15%</p>
            </div>
            <p className="text-xs text-muted-foreground mt-2">
              ML inference + rule evaluation
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-5">
            <div className="flex items-center justify-between mb-3">
              <p className="text-sm font-medium">Open Alerts</p>
              <Badge variant="outline" className="badge-high">
                Action Required
              </Badge>
            </div>
            <div className="flex items-baseline gap-2">
              <p className="text-3xl font-semibold tracking-tight">{stats?.alerts_open}</p>
              <p className="text-xs text-muted-foreground">cases</p>
            </div>
            <p className="text-xs text-muted-foreground mt-2">
              18 critical • 29 high priority
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Recent High-Risk Alerts */}
      <Card>
        <CardHeader className="border-b border-border">
          <div className="flex items-center justify-between">
            <div>
              <CardTitle className="text-base font-semibold">High-Risk Alerts</CardTitle>
              <p className="text-xs text-muted-foreground mt-1">
                Recent suspicious transactions requiring review
              </p>
            </div>
            <button className="text-xs text-primary hover:underline font-medium">
              View all alerts →
            </button>
          </div>
        </CardHeader>
        <CardContent className="p-0">
          <div className="divide-y divide-border">
            {recentAlerts?.map((alert) => (
              <div 
                key={alert.id} 
                className="p-5 hover:bg-accent/50 transition-colors cursor-pointer"
              >
                <div className="flex items-start justify-between">
                  <div className="flex-1">
                    <div className="flex items-center gap-3 mb-2">
                      <span className="mono text-sm font-medium">{alert.id}</span>
                      <Badge className={cn('text-xs', getStatusBadge(alert.status))}>
                        {alert.status.replace('_', ' ')}
                      </Badge>
                      <span className={cn('text-sm font-semibold', getRiskColor(alert.risk_score))}>
                        {alert.risk_score}/100
                      </span>
                    </div>
                    <p className="text-sm font-medium text-foreground/90 mb-1">
                      {alert.customer_name}
                    </p>
                    <p className="text-xs text-muted-foreground">
                      {alert.description}
                    </p>
                  </div>
                  <div className="text-right ml-4">
                    <p className="text-sm font-semibold">
                      ${alert.amount.toLocaleString()}
                    </p>
                    <p className="text-xs text-muted-foreground mt-1">
                      {new Date(alert.timestamp).toLocaleTimeString()}
                    </p>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Risk Distribution */}
      <Card>
        <CardHeader className="border-b border-border">
          <CardTitle className="text-base font-semibold">Risk Distribution</CardTitle>
          <p className="text-xs text-muted-foreground mt-1">
            Transaction classification by risk level
          </p>
        </CardHeader>
        <CardContent className="p-5">
          <div className="space-y-4">
            {[
              { level: 'Critical', count: 184, percentage: 4.4, color: 'bg-red-500' },
              { level: 'High', count: 512, percentage: 12.2, color: 'bg-orange-500' },
              { level: 'Medium', count: 1128, percentage: 26.9, color: 'bg-yellow-500' },
              { level: 'Low', count: 2368, percentage: 56.5, color: 'bg-green-500' }
            ].map((item) => (
              <div key={item.level}>
                <div className="flex items-center justify-between mb-2">
                  <div className="flex items-center gap-2">
                    <div className={cn('h-2 w-2 rounded-full', item.color)} />
                    <span className="text-sm font-medium">{item.level}</span>
                  </div>
                  <div className="flex items-center gap-3">
                    <span className="text-sm text-muted-foreground">
                      {item.count.toLocaleString()}
                    </span>
                    <span className="text-sm font-medium w-12 text-right">
                      {item.percentage}%
                    </span>
                  </div>
                </div>
                <div className="h-1.5 bg-secondary rounded-full overflow-hidden">
                  <div 
                    className={cn('h-full', item.color)}
                    style={{ width: `${item.percentage}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
