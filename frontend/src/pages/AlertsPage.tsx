import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import { AlertTriangle, Shield, Clock, User, TrendingUp } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'

interface Alert {
  id: string
  transaction_id: string
  customer_name: string
  amount: number
  currency: string
  risk_score: number
  risk_level: string
  alert_type: string
  description: string
  status: string
  created_at: string
  assigned_to: string | null
}

export function AlertsPage() {
  const navigate = useNavigate()
  const [filterStatus, setFilterStatus] = useState('all')
  const [filterRisk, setFilterRisk] = useState('all')
  const [searchTerm, setSearchTerm] = useState('')

  const { data: alerts, isLoading } = useQuery<Alert[]>({
    queryKey: ['fraud-alerts', filterStatus, filterRisk],
    queryFn: async () => {
      // Mock data
      return [
        {
          id: 'ALERT-001',
          transaction_id: 'TXN-998412',
          customer_name: 'Vanguard Corp',
          amount: 482500.00,
          currency: 'USD',
          risk_score: 96,
          risk_level: 'CRITICAL',
          alert_type: 'Geofence Velocity',
          description: 'Cross-border wire with unusual velocity pattern detected',
          status: 'Open',
          created_at: new Date().toISOString(),
          assigned_to: null
        },
        {
          id: 'ALERT-002',
          transaction_id: 'TXN-998469',
          customer_name: 'Elena Rostova',
          amount: 64200.00,
          currency: 'EUR',
          risk_score: 89,
          risk_level: 'CRITICAL',
          alert_type: 'Rapid Liquidation',
          description: 'High-risk merchant with suspicious payment pattern',
          status: 'Under Investigation',
          created_at: new Date(Date.now() - 3600000).toISOString(),
          assigned_to: 'John Doe'
        },
        {
          id: 'ALERT-003',
          transaction_id: 'TXN-998404',
          customer_name: 'Marcus Chen',
          amount: 9800.00,
          currency: 'USD',
          risk_score: 74,
          risk_level: 'HIGH',
          alert_type: 'High Velocity Debit',
          description: 'Multiple rapid transactions detected in short time window',
          status: 'Open',
          created_at: new Date(Date.now() - 7200000).toISOString(),
          assigned_to: null
        }
      ]
    },
    refetchInterval: 30000
  })

  const getRiskBadgeVariant = (level: string) => {
    switch (level) {
      case 'CRITICAL': return 'destructive'
      case 'HIGH': return 'default'
      case 'MODERATE': return 'secondary'
      default: return 'outline'
    }
  }

  const getStatusBadgeVariant = (status: string) => {
    if (status === 'Open') return 'destructive'
    if (status === 'Under Investigation') return 'default'
    if (status === 'Resolved') return 'outline'
    return 'secondary'
  }

  const filteredAlerts = alerts?.filter(alert => {
    if (filterStatus !== 'all' && alert.status.toLowerCase() !== filterStatus) return false
    if (filterRisk !== 'all' && alert.risk_level.toLowerCase() !== filterRisk) return false
    if (searchTerm && !alert.id.toLowerCase().includes(searchTerm.toLowerCase()) &&
        !alert.customer_name.toLowerCase().includes(searchTerm.toLowerCase())) return false
    return true
  }) || []

  const stats = {
    total: alerts?.length || 0,
    open: alerts?.filter(a => a.status === 'Open').length || 0,
    investigating: alerts?.filter(a => a.status === 'Under Investigation').length || 0,
    critical: alerts?.filter(a => a.risk_level === 'CRITICAL').length || 0
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Fraud Alerts</h1>
          <p className="text-muted-foreground mt-2">
            Real-time fraud detection alerts requiring investigation
          </p>
        </div>
        <div className="flex items-center gap-2">
          <div className="h-2 w-2 rounded-full bg-red-500 animate-pulse" />
          <span className="text-sm text-muted-foreground">{stats.open} Active Alerts</span>
        </div>
      </div>

      {/* Stats Cards */}
      <div className="grid gap-4 md:grid-cols-4">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium">Total Alerts</CardTitle>
            <AlertTriangle className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{stats.total}</div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium">Open</CardTitle>
            <Clock className="h-4 w-4 text-red-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-red-500">{stats.open}</div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium">Investigating</CardTitle>
            <User className="h-4 w-4 text-orange-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-orange-500">{stats.investigating}</div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium">Critical</CardTitle>
            <Shield className="h-4 w-4 text-red-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-red-500">{stats.critical}</div>
          </CardContent>
        </Card>
      </div>

      {/* Filters */}
      <Card>
        <CardContent className="pt-6">
          <div className="flex items-center gap-4">
            <Input
              placeholder="Search alerts..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="max-w-sm"
            />
            <Select value={filterStatus} onValueChange={setFilterStatus}>
              <SelectTrigger className="w-[180px]">
                <SelectValue placeholder="Status" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Status</SelectItem>
                <SelectItem value="open">Open</SelectItem>
                <SelectItem value="under investigation">Investigating</SelectItem>
                <SelectItem value="resolved">Resolved</SelectItem>
              </SelectContent>
            </Select>
            <Select value={filterRisk} onValueChange={setFilterRisk}>
              <SelectTrigger className="w-[180px]">
                <SelectValue placeholder="Risk Level" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Risks</SelectItem>
                <SelectItem value="critical">Critical</SelectItem>
                <SelectItem value="high">High</SelectItem>
                <SelectItem value="moderate">Moderate</SelectItem>
              </SelectContent>
            </Select>
          </div>
        </CardContent>
      </Card>

      {/* Alerts List */}
      <div className="space-y-4">
        {filteredAlerts.map((alert) => (
          <Card 
            key={alert.id}
            className="hover:bg-accent/50 transition-colors cursor-pointer"
            onClick={() => navigate(`/investigations/${alert.id}`)}
          >
            <CardContent className="pt-6">
              <div className="flex items-start justify-between">
                <div className="flex items-start gap-4 flex-1">
                  <div className="mt-1">
                    <AlertTriangle className={`h-6 w-6 ${
                      alert.risk_level === 'CRITICAL' ? 'text-red-500' : 'text-orange-500'
                    }`} />
                  </div>
                  <div className="flex-1 space-y-2">
                    <div className="flex items-center gap-3">
                      <span className="font-mono font-bold">{alert.id}</span>
                      <Badge variant={getRiskBadgeVariant(alert.risk_level)}>
                        {alert.risk_score} - {alert.risk_level}
                      </Badge>
                      <Badge variant={getStatusBadgeVariant(alert.status)}>
                        {alert.status}
                      </Badge>
                      <span className="text-sm text-muted-foreground">
                        {alert.alert_type}
                      </span>
                    </div>
                    <div>
                      <h3 className="font-semibold">{alert.customer_name}</h3>
                      <p className="text-sm text-muted-foreground">{alert.description}</p>
                    </div>
                    <div className="flex items-center gap-4 text-sm text-muted-foreground">
                      <span>Transaction: {alert.transaction_id}</span>
                      <span>Amount: ${alert.amount.toLocaleString()} {alert.currency}</span>
                      <span>
                        <Clock className="inline h-3 w-3 mr-1" />
                        {new Date(alert.created_at).toLocaleString()}
                      </span>
                      {alert.assigned_to && (
                        <span>
                          <User className="inline h-3 w-3 mr-1" />
                          {alert.assigned_to}
                        </span>
                      )}
                    </div>
                  </div>
                </div>
                <div className="flex gap-2">
                  <Button 
                    variant="outline" 
                    size="sm"
                    onClick={(e) => {
                      e.stopPropagation()
                      navigate(`/transactions/${alert.transaction_id}`)
                    }}
                  >
                    View Transaction
                  </Button>
                  <Button 
                    size="sm"
                    onClick={(e) => {
                      e.stopPropagation()
                      navigate(`/investigations/${alert.id}`)
                    }}
                  >
                    Investigate
                  </Button>
                </div>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      {filteredAlerts.length === 0 && !isLoading && (
        <Card>
          <CardContent className="pt-6">
            <div className="text-center py-12">
              <Shield className="h-12 w-12 mx-auto text-muted-foreground mb-4" />
              <h3 className="text-lg font-semibold mb-2">No alerts found</h3>
              <p className="text-muted-foreground">
                {searchTerm || filterStatus !== 'all' || filterRisk !== 'all'
                  ? 'Try adjusting your filters'
                  : 'All clear! No fraud alerts at this time.'}
              </p>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  )
}
