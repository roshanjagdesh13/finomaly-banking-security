import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import { Search, Filter, FileText, Clock, User, CheckCircle } from 'lucide-react'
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

interface Investigation {
  id: string
  case_number: string
  title: string
  customer_name: string
  severity: string
  status: string
  assigned_to: string
  created_at: string
  updated_at: string
  amount_at_risk: number
  transactions_count: number
}

export function InvestigationsPage() {
  const navigate = useNavigate()
  const [searchTerm, setSearchTerm] = useState('')
  const [filterStatus, setFilterStatus] = useState('all')
  const [filterSeverity, setFilterSeverity] = useState('all')

  const { data: investigations, isLoading } = useQuery<Investigation[]>({
    queryKey: ['investigations', filterStatus, filterSeverity],
    queryFn: async () => {
      // Mock data
      return [
        {
          id: 'INV-2025-8842',
          case_number: 'INV-2025-8842',
          title: 'High-Velocity Account Takeover & Wire Structuring Pattern',
          customer_name: 'Vanguard Corp - Robert Sterling (CFO)',
          severity: 'CRITICAL',
          status: 'IN PROGRESS',
          assigned_to: 'Dir. E. Vance',
          created_at: '2025-05-18 14:12:04.182',
          updated_at: '2025-05-18 14:12:04.182',
          amount_at_risk: 482500.00,
          transactions_count: 4
        },
        {
          id: 'INV-2025-8841',
          case_number: 'INV-2025-8841',
          title: 'Cryptocurrency Off-Ramp Structuring',
          customer_name: 'Elena Rostova',
          severity: 'HIGH',
          status: 'OPEN',
          assigned_to: 'Unassigned',
          created_at: '2025-05-18 13:45:22.456',
          updated_at: '2025-05-18 13:45:22.456',
          amount_at_risk: 64200.00,
          transactions_count: 1
        },
        {
          id: 'INV-2025-8840',
          case_number: 'INV-2025-8840',
          title: 'Card Clone Investigation - Impossible Travel',
          customer_name: 'David K. Miller',
          severity: 'CRITICAL',
          status: 'RESOLVED',
          assigned_to: 'Jane Smith',
          created_at: '2025-05-17 10:20:15.789',
          updated_at: '2025-05-18 09:30:45.123',
          amount_at_risk: 800.00,
          transactions_count: 2
        }
      ]
    }
  })

  const filteredInvestigations = investigations?.filter(inv => {
    if (filterStatus !== 'all' && inv.status.toLowerCase().replace(' ', '_') !== filterStatus) return false
    if (filterSeverity !== 'all' && inv.severity.toLowerCase() !== filterSeverity) return false
    if (searchTerm && !inv.case_number.toLowerCase().includes(searchTerm.toLowerCase()) &&
        !inv.title.toLowerCase().includes(searchTerm.toLowerCase()) &&
        !inv.customer_name.toLowerCase().includes(searchTerm.toLowerCase())) return false
    return true
  }) || []

  const stats = {
    total: investigations?.length || 0,
    open: investigations?.filter(i => i.status === 'OPEN').length || 0,
    in_progress: investigations?.filter(i => i.status === 'IN PROGRESS').length || 0,
    resolved: investigations?.filter(i => i.status === 'RESOLVED').length || 0
  }

  const getSeverityBadge = (severity: string) => {
    switch (severity) {
      case 'CRITICAL': return 'destructive'
      case 'HIGH': return 'default'
      case 'MODERATE': return 'secondary'
      default: return 'outline'
    }
  }

  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'OPEN': return 'destructive'
      case 'IN PROGRESS': return 'default'
      case 'RESOLVED': return 'outline'
      default: return 'secondary'
    }
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Investigations</h1>
          <p className="text-muted-foreground mt-2">
            Manage and track fraud investigation cases
          </p>
        </div>
        <Button>
          <FileText className="h-4 w-4 mr-2" />
          New Investigation
        </Button>
      </div>

      {/* Stats Cards */}
      <div className="grid gap-4 md:grid-cols-4">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium">Total Cases</CardTitle>
            <FileText className="h-4 w-4 text-muted-foreground" />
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
            <CardTitle className="text-sm font-medium">In Progress</CardTitle>
            <User className="h-4 w-4 text-orange-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-orange-500">{stats.in_progress}</div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium">Resolved</CardTitle>
            <CheckCircle className="h-4 w-4 text-green-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-green-500">{stats.resolved}</div>
          </CardContent>
        </Card>
      </div>

      {/* Filters */}
      <Card>
        <CardContent className="pt-6">
          <div className="flex items-center gap-4">
            <div className="relative flex-1">
              <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-muted-foreground" />
              <Input
                placeholder="Search by case number, title, or customer..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="pl-10"
              />
            </div>
            <Select value={filterStatus} onValueChange={setFilterStatus}>
              <SelectTrigger className="w-[180px]">
                <SelectValue placeholder="Status" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Status</SelectItem>
                <SelectItem value="open">Open</SelectItem>
                <SelectItem value="in_progress">In Progress</SelectItem>
                <SelectItem value="resolved">Resolved</SelectItem>
              </SelectContent>
            </Select>
            <Select value={filterSeverity} onValueChange={setFilterSeverity}>
              <SelectTrigger className="w-[180px]">
                <SelectValue placeholder="Severity" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Severity</SelectItem>
                <SelectItem value="critical">Critical</SelectItem>
                <SelectItem value="high">High</SelectItem>
                <SelectItem value="moderate">Moderate</SelectItem>
              </SelectContent>
            </Select>
          </div>
        </CardContent>
      </Card>

      {/* Investigations List */}
      <div className="space-y-4">
        {filteredInvestigations.map((inv) => (
          <Card
            key={inv.id}
            className="hover:bg-accent/50 transition-colors cursor-pointer"
            onClick={() => navigate(`/investigations/${inv.id}`)}
          >
            <CardContent className="pt-6">
              <div className="flex items-start justify-between">
                <div className="flex-1 space-y-3">
                  <div className="flex items-center gap-3">
                    <span className="font-mono font-bold text-lg">{inv.case_number}</span>
                    <Badge variant={getSeverityBadge(inv.severity)}>
                      {inv.severity}
                    </Badge>
                    <Badge variant={getStatusBadge(inv.status)}>
                      {inv.status}
                    </Badge>
                  </div>
                  <div>
                    <h3 className="font-semibold text-lg">{inv.title}</h3>
                    <p className="text-sm text-muted-foreground mt-1">{inv.customer_name}</p>
                  </div>
                  <div className="grid grid-cols-4 gap-4 text-sm">
                    <div>
                      <p className="text-muted-foreground">Amount at Risk</p>
                      <p className="font-bold">${inv.amount_at_risk.toLocaleString()}</p>
                    </div>
                    <div>
                      <p className="text-muted-foreground">Transactions</p>
                      <p className="font-bold">{inv.transactions_count}</p>
                    </div>
                    <div>
                      <p className="text-muted-foreground">Assigned To</p>
                      <p className="font-bold">{inv.assigned_to}</p>
                    </div>
                    <div>
                      <p className="text-muted-foreground">Last Updated</p>
                      <p className="font-bold">
                        {new Date(inv.updated_at).toLocaleDateString()}
                      </p>
                    </div>
                  </div>
                </div>
                <div className="flex gap-2">
                  <Button variant="outline" size="sm">
                    View Details
                  </Button>
                </div>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      {filteredInvestigations.length === 0 && !isLoading && (
        <Card>
          <CardContent className="pt-6">
            <div className="text-center py-12">
              <FileText className="h-12 w-12 mx-auto text-muted-foreground mb-4" />
              <h3 className="text-lg font-semibold mb-2">No investigations found</h3>
              <p className="text-muted-foreground">
                {searchTerm || filterStatus !== 'all' || filterSeverity !== 'all'
                  ? 'Try adjusting your filters'
                  : 'No active investigations at this time.'}
              </p>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  )
}
