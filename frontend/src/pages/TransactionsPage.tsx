import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import { 
  Search,
  Filter,
  Download,
  AlertTriangle,
  TrendingUp,
  DollarSign,
  Activity,
  Clock
} from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { Checkbox } from '@/components/ui/checkbox'
import { cn } from '@/lib/utils'
import { filterTransactions, paginateTransactions } from './transactionFilters'

interface Transaction {
  id: string
  timestamp: string
  customer_name: string
  account_number: string
  channel: string
  counterparty: string
  counterparty_location: string
  amount: number
  currency: string
  risk_score: number
  risk_level: string
  threat_tier: string
  triggered_policy: string
  execution_status: string
}

const channels = [
  { value: 'SWIFT', icon: '↔️', label: 'SWIFT Wire' },
  { value: 'FasterPay', icon: '⚡', label: 'Faster Pay' },
  { value: 'ACH', icon: '≋', label: 'ACH Debit' },
  { value: 'CommWire', icon: '🏦', label: 'Comm Wire' },
  { value: 'CNP', icon: '💳', label: 'CNP Online' },
  { value: 'FedWire', icon: '📡', label: 'FedWire' },
  { value: 'ATM', icon: '🏧', label: 'ATM Cash' },
  { value: 'B2BSEPA', icon: '€', label: 'B2B SEPA' },
  { value: 'P2P', icon: '📱', label: 'P2P Mobile' },
  { value: 'Treasury', icon: '🏛️', label: 'Treasury' },
]

export function TransactionsPage() {
  const navigate = useNavigate()
  const [searchTerm, setSearchTerm] = useState('')
  const [selectedChannel, setSelectedChannel] = useState('All')
  const [selectedCurrency, setSelectedCurrency] = useState('All')
  const [selectedRisk, setSelectedRisk] = useState('All')
  const [selectedStatus, setSelectedStatus] = useState('All')
  const [amountRange, setAmountRange] = useState('All')
  const [showHighRiskOnly, setShowHighRiskOnly] = useState(false)
  const [flaggedByAI, setFlaggedByAI] = useState(false)
  const [muteAccounts, setMuteAccounts] = useState(false)
  const [crossBorderOnly, setCrossBorderOnly] = useState(false)
  const [requestedPage, setCurrentPage] = useState(1)
  const [itemsPerPage, setItemsPerPage] = useState(10)

  const { data: transactions, isLoading } = useQuery<Transaction[]>({
    queryKey: ['transactions', searchTerm, selectedChannel, selectedRisk],
    queryFn: async () => {
      // Mock data
      return [
        {
          id: 'TXN-998412',
          timestamp: '2025-05-18 14:42:19',
          customer_name: 'Vanguard Corp',
          account_number: 'ACC-88319',
          channel: 'SWIFT',
          counterparty: 'Apex Holdings CN',
          counterparty_location: 'Zurich IBAN: CH930...',
          amount: 482500.00,
          currency: 'USD',
          risk_score: 96,
          risk_level: 'CRITICAL',
          threat_tier: 'Geofence Velocity & Sa...',
          triggered_policy: 'Geofence Velocity & Sa...',
          execution_status: 'FROZEN'
        },
        {
          id: 'TXN-998469',
          timestamp: '2025-05-18 14:41:05',
          customer_name: 'Elena Rostova',
          account_number: 'ACC-12502',
          channel: 'FasterPay',
          counterparty: 'CryptoVault Global EE',
          counterparty_location: 'VAS-HighRisk • Wallt...',
          amount: 64200.00,
          currency: 'EUR',
          risk_score: 89,
          risk_level: 'CRITICAL',
          threat_tier: 'Rapid Liquidation & Prox...',
          triggered_policy: 'Rapid Liquidation & Prox...',
          execution_status: 'BLOCKED'
        },
        {
          id: 'TXN-998404',
          timestamp: '2025-05-18 14:39:52',
          customer_name: 'Marcus Chen',
          account_number: 'ACC-49120',
          channel: 'ACH',
          counterparty: 'Pacific Coast Retail LLC',
          counterparty_location: 'Routing: 121000358',
          amount: 9800.00,
          currency: 'USD',
          risk_score: 74,
          risk_level: 'HIGH',
          threat_tier: 'High Velocity Debit Patt...',
          triggered_policy: 'High Velocity Debit Patt...',
          execution_status: 'UNDER REVIEW'
        },
        {
          id: 'TXN-998399',
          timestamp: '2025-05-18 14:38:21',
          customer_name: 'Apex Logistics Int',
          account_number: 'ACC-92100',
          channel: 'CommWire',
          counterparty: 'TradePort Ltd UK',
          counterparty_location: 'HSBC UK • Wire Batte...',
          amount: 1250000.00,
          currency: 'USD',
          risk_score: 82,
          risk_level: 'HIGH',
          threat_tier: 'Unusual Beneficiary Co...',
          triggered_policy: 'Unusual Beneficiary Co...',
          execution_status: 'STEP-UP SENT'
        },
        {
          id: 'TXN-998405',
          timestamp: '2025-05-18 14:36:10',
          customer_name: 'Sarah Jenkins',
          account_number: 'ACC-33184',
          channel: 'CNP',
          counterparty: 'LuxuryGoods Onli... UK',
          counterparty_location: 'MCC: 5944 • London',
          amount: 4950.00,
          currency: 'GBP',
          risk_score: 68,
          risk_level: 'MODERATE',
          threat_tier: 'High-Value Merchant De...',
          triggered_policy: 'High-Value Merchant De...',
          execution_status: 'PASSED'
        },
        {
          id: 'TXN-998389',
          timestamp: '2025-05-18 14:35:44',
          customer_name: 'Horizon Energy SA',
          account_number: 'ACC-77412',
          channel: 'FedWire',
          counterparty: 'Turbine Parts Mfg US',
          counterparty_location: 'ABA: 021600021',
          amount: 312000.00,
          currency: 'USD',
          risk_score: 18,
          risk_level: 'LOW',
          threat_tier: 'Standard Payroll Cycle',
          triggered_policy: 'Standard Payroll Cycle',
          execution_status: 'CLEARED'
        },
        {
          id: 'TXN-998312',
          timestamp: '2025-05-18 14:33:12',
          customer_name: 'David K. Miller',
          account_number: 'ACC-58912',
          channel: 'ATM',
          counterparty: 'ATM #4402 Mia... FL',
          counterparty_location: 'Prev POS: London, U...',
          amount: 800.00,
          currency: 'USD',
          risk_score: 87,
          risk_level: 'CRITICAL',
          threat_tier: 'Impossible Travel (Card ...',
          triggered_policy: 'Impossible Travel (Card ...',
          execution_status: 'CARD DISABLED'
        },
        {
          id: 'TXN-998323',
          timestamp: '2025-05-18 14:31:08',
          customer_name: 'Omnicom Tech LLC',
          account_number: 'ACC-60923',
          channel: 'B2BSEPA',
          counterparty: 'Cloud Infra Services DE',
          counterparty_location: 'IBAN: DE893978...901',
          amount: 45000.00,
          currency: 'EUR',
          risk_score: 22,
          risk_level: 'LOW',
          threat_tier: 'Recurring Invoice Match',
          triggered_policy: 'Recurring Invoice Match',
          execution_status: 'CLEARED'
        },
        {
          id: 'TXN-998369',
          timestamp: '2025-05-18 14:28:47',
          customer_name: 'Bradley Cooper',
          account_number: 'ACC-11928',
          channel: 'P2P',
          counterparty: 'Unknown Handle',
          counterparty_location: 'Equickpay99 • P2P Ring',
          amount: 2500.00,
          currency: 'USD',
          risk_score: 79,
          risk_level: 'HIGH',
          threat_tier: 'Mule Account Node Iden...',
          triggered_policy: 'Mule Account Node Iden...',
          execution_status: 'PENDING'
        },
        {
          id: 'TXN-998360',
          timestamp: '2025-05-18 14:25:36',
          customer_name: 'Global Freight Inc',
          account_number: 'ACC-38210',
          channel: 'Treasury',
          counterparty: 'Escrow Corp NY US',
          counterparty_location: 'FedWire Escrow Trus...',
          amount: 2800000.00,
          currency: 'USD',
          risk_score: 35,
          risk_level: 'LOW',
          threat_tier: 'Dual-Signatory Authorized',
          triggered_policy: 'Dual-Signatory Authorized',
          execution_status: 'CLEARED'
        },
      ]
    }
  })

  const stats = {
    intercepted_threats: 248,
    high_velocity_alerts: 1104,
    gross_quarantine: 18.42,
    false_positive_index: 0.038
  }

  const getRiskBadgeVariant = (level: string) => {
    switch (level) {
      case 'CRITICAL':
        return 'destructive'
      case 'HIGH':
        return 'default'
      case 'MODERATE':
        return 'secondary'
      default:
        return 'outline'
    }
  }

  const getStatusBadgeVariant = (status: string) => {
    if (status.includes('FROZEN') || status.includes('BLOCKED') || status.includes('DISABLED')) {
      return 'destructive'
    }
    if (status.includes('REVIEW') || status.includes('PENDING')) {
      return 'default'
    }
    if (status.includes('CLEARED') || status.includes('PASSED')) {
      return 'outline'
    }
    return 'secondary'
  }

  const getChannelIcon = (channel: string) => {
    const channelData = channels.find(c => c.value === channel)
    return channelData?.icon || '•'
  }

  const filteredTransactions = filterTransactions(transactions ?? [], {
    search: searchTerm,
    channel: selectedChannel,
    currency: selectedCurrency,
    risk: selectedRisk,
    status: selectedStatus,
    amount: amountRange,
    highRiskOnly: showHighRiskOnly,
  })

  const { rows: paginatedTransactions, currentPage, totalPages, from, to } =
    paginateTransactions(filteredTransactions, requestedPage, itemsPerPage)

  const applyFilter = <T,>(setter: (value: T) => void, value: T) => {
    setter(value)
    setCurrentPage(1)
  }

  const resetFilters = () => {
    setSearchTerm('')
    setSelectedChannel('All')
    setSelectedCurrency('All')
    setSelectedRisk('All')
    setSelectedStatus('All')
    setAmountRange('All')
    setShowHighRiskOnly(false)
    setFlaggedByAI(false)
    setMuteAccounts(false)
    setCrossBorderOnly(false)
    setCurrentPage(1)
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Transaction Monitoring</h1>
          <div className="flex items-center gap-2 mt-2 text-sm text-muted-foreground">
            <div className="h-2 w-2 rounded-full bg-green-500 animate-pulse" />
            <span className="font-bold text-green-500">INGESTION ACTIVE</span>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline">
            <Download className="h-4 w-4 mr-2" />
            Export CSV
          </Button>
          <Button variant="outline">
            <Download className="h-4 w-4 mr-2" />
            Export Regulatory SAR
          </Button>
        </div>
      </div>

      {/* Summary Stats */}
      <div className="grid gap-4 grid-cols-4">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">
              INTERCEPTED THREATS
            </CardTitle>
            <AlertTriangle className="h-4 w-4 text-red-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{stats.intercepted_threats} TXNs</div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">
              HIGH VELOCITY ALERTS
            </CardTitle>
            <TrendingUp className="h-4 w-4 text-orange-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{stats.high_velocity_alerts} TXNs</div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">
              GROSS QUARANTINE
            </CardTitle>
            <DollarSign className="h-4 w-4 text-blue-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">${stats.gross_quarantine}M</div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">
              FALSE POSITIVE INDEX
            </CardTitle>
            <Activity className="h-4 w-4 text-green-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{stats.false_positive_index}%</div>
          </CardContent>
        </Card>
      </div>

      {/* Filters and Search */}
      <Card>
        <CardContent className="pt-6">
          <div className="space-y-4">
            {/* Search Bar */}
            <div className="flex items-center gap-4">
              <div className="relative flex-1">
                <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-muted-foreground" />
                <Input
                  placeholder="Search by transaction ID, account number, or customer"
                  value={searchTerm}
                  onChange={(e) => applyFilter(setSearchTerm, e.target.value)}
                  className="pl-10"
                />
              </div>
              <div className="flex items-center gap-2">
                <span className="text-sm text-muted-foreground">⌘K</span>
              </div>
            </div>

            {/* Filter Row */}
            <div className="flex items-center gap-4 flex-wrap">
              <Select value={selectedChannel} onValueChange={(value) => applyFilter(setSelectedChannel, value)}>
                <SelectTrigger className="w-[180px]">
                  <SelectValue placeholder="Channel: All" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="All">Channel: All</SelectItem>
                  {channels.map(ch => (
                    <SelectItem key={ch.value} value={ch.value}>
                      {ch.icon} {ch.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>

              <Select value={selectedCurrency} onValueChange={(value) => applyFilter(setSelectedCurrency, value)}>
                <SelectTrigger className="w-[150px]">
                  <SelectValue placeholder="CCY: All" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="All">CCY: All</SelectItem>
                  <SelectItem value="USD">USD</SelectItem>
                  <SelectItem value="EUR">EUR</SelectItem>
                  <SelectItem value="GBP">GBP</SelectItem>
                </SelectContent>
              </Select>

              <Select value={amountRange} onValueChange={(value) => applyFilter(setAmountRange, value)}>
                <SelectTrigger className="w-[150px]">
                  <SelectValue placeholder="Amount: All" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="All">All Amounts</SelectItem>
                  <SelectItem value="1k-10k">1,000 to under 10,000</SelectItem>
                  <SelectItem value="10k-100k">10,000 to under 100,000</SelectItem>
                  <SelectItem value="100k+">100,000 and above</SelectItem>
                </SelectContent>
              </Select>

              <Select value={selectedRisk} onValueChange={(value) => applyFilter(setSelectedRisk, value)}>
                <SelectTrigger className="w-[180px]">
                  <SelectValue placeholder="Risk: Critical ↓" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="All">Risk: All</SelectItem>
                  <SelectItem value="CRITICAL">Critical</SelectItem>
                  <SelectItem value="HIGH">High</SelectItem>
                  <SelectItem value="MODERATE">Moderate</SelectItem>
                  <SelectItem value="LOW">Low</SelectItem>
                </SelectContent>
              </Select>

              <Select value={selectedStatus} onValueChange={(value) => applyFilter(setSelectedStatus, value)}>
                <SelectTrigger className="w-[150px]">
                  <SelectValue placeholder="Status: All" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="All">Status: All</SelectItem>
                  <SelectItem value="FROZEN">Frozen</SelectItem>
                  <SelectItem value="BLOCKED">Blocked</SelectItem>
                  <SelectItem value="UNDER REVIEW">Under Review</SelectItem>
                  <SelectItem value="CLEARED">Cleared</SelectItem>
                </SelectContent>
              </Select>
            </div>

            {/* Toggle Filters */}
            <div className="flex items-center gap-6 text-sm">
              <div className="flex items-center gap-2">
                <Checkbox
                  id="high-risk"
                  checked={showHighRiskOnly}
                  onCheckedChange={(checked) => applyFilter(setShowHighRiskOnly, checked === true)}
                />
                <label htmlFor="high-risk" className="cursor-pointer">
                  Show High Risk Only
                </label>
              </div>
              <div className="flex items-center gap-2">
                <Checkbox
                  id="flagged-ai"
                  checked={flaggedByAI}
                  onCheckedChange={(checked) => setFlaggedByAI(checked as boolean)}
                />
                <label htmlFor="flagged-ai" className="cursor-pointer">
                  Flagged by AI Models
                </label>
              </div>
              <div className="flex items-center gap-2">
                <Checkbox
                  id="mute-accounts"
                  checked={muteAccounts}
                  onCheckedChange={(checked) => setMuteAccounts(checked as boolean)}
                />
                <label htmlFor="mute-accounts" className="cursor-pointer">
                  Mute Accounts
                </label>
              </div>
              <div className="flex items-center gap-2">
                <Checkbox
                  id="cross-border"
                  checked={crossBorderOnly}
                  onCheckedChange={(checked) => setCrossBorderOnly(checked as boolean)}
                />
                <label htmlFor="cross-border" className="cursor-pointer">
                  Cross-Border Only
                </label>
              </div>
              <button type="button" onClick={resetFilters} className="text-sm text-primary hover:underline ml-auto">
                Reset Filters
              </button>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Transactions Table */}
      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <CardTitle>
              {filteredTransactions.length.toLocaleString()} matching transactions
            </CardTitle>
            <Button variant="ghost" size="sm">
              <Filter className="h-4 w-4 mr-2" />
              Custom Columns
            </Button>
          </div>
        </CardHeader>
        <CardContent>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead className="border-b">
                <tr className="text-xs text-muted-foreground">
                  <th className="text-left p-3 font-medium">
                    <Checkbox />
                  </th>
                  <th className="text-left p-3 font-medium">TXN ID ↕</th>
                  <th className="text-left p-3 font-medium">TIMESTAMP ↓</th>
                  <th className="text-left p-3 font-medium">CUSTOMER / ACCOUNT</th>
                  <th className="text-left p-3 font-medium">CHANNEL</th>
                  <th className="text-left p-3 font-medium">COUNTERPARTY / MERCHANT</th>
                  <th className="text-right p-3 font-medium">AMOUNT</th>
                  <th className="text-center p-3 font-medium">RISK SCORE</th>
                  <th className="text-left p-3 font-medium">THREAT TIER</th>
                  <th className="text-left p-3 font-medium">TRIGGERED POLICY</th>
                  <th className="text-center p-3 font-medium">EXEC STATUS</th>
                </tr>
              </thead>
              <tbody>
                {!isLoading && paginatedTransactions.length === 0 && (
                  <tr><td colSpan={11} className="p-6 text-center">No transactions match these filters.</td></tr>
                )}
                {paginatedTransactions.map((txn, index) => (
                  <tr
                    key={txn.id}
                    className={cn(
                      'border-b hover:bg-accent/50 cursor-pointer transition-colors',
                      index % 2 === 0 ? 'bg-background' : 'bg-muted/20'
                    )}
                    onClick={() => navigate(`/transactions/${txn.id}`)}
                  >
                    <td className="p-3">
                      <Checkbox onClick={(e) => e.stopPropagation()} />
                    </td>
                    <td className="p-3">
                      <span className="font-mono font-bold text-sm text-primary">
                        {txn.id}
                      </span>
                    </td>
                    <td className="p-3">
                      <div className="flex items-center gap-1 text-sm">
                        <Clock className="h-3 w-3 text-muted-foreground" />
                        <span className="text-xs text-muted-foreground">{txn.timestamp}</span>
                      </div>
                    </td>
                    <td className="p-3">
                      <div className="text-sm">
                        <p className="font-medium">{txn.customer_name}</p>
                        <p className="text-xs text-muted-foreground">
                          {txn.account_number} • {txn.account_number.includes('Corp') ? 'Corp Tier-1' : 'Retail'}
                        </p>
                      </div>
                    </td>
                    <td className="p-3">
                      <div className="flex items-center gap-1">
                        <span>{getChannelIcon(txn.channel)}</span>
                        <span className="text-sm">{txn.channel}</span>
                      </div>
                    </td>
                    <td className="p-3">
                      <div className="text-sm max-w-[200px]">
                        <p className="font-medium truncate">{txn.counterparty}</p>
                        <p className="text-xs text-muted-foreground truncate">
                          {txn.counterparty_location}
                        </p>
                      </div>
                    </td>
                    <td className="p-3 text-right">
                      <div className="text-sm">
                        <p className="font-bold">${txn.amount.toLocaleString()}</p>
                        <p className="text-xs text-muted-foreground">{txn.currency}</p>
                      </div>
                    </td>
                    <td className="p-3 text-center">
                      <Badge variant={getRiskBadgeVariant(txn.risk_level)}>
                        {txn.risk_score}/100
                      </Badge>
                    </td>
                    <td className="p-3">
                      <Badge
                        variant={
                          txn.risk_level === 'CRITICAL' ? 'destructive' :
                          txn.risk_level === 'HIGH' ? 'default' : 'outline'
                        }
                      >
                        {txn.risk_level === 'CRITICAL' ? '●' : txn.risk_level === 'HIGH' ? '▲' : '○'}
                      </Badge>
                    </td>
                    <td className="p-3">
                      <span className="text-xs text-muted-foreground">{txn.triggered_policy}</span>
                    </td>
                    <td className="p-3 text-center">
                      <Badge variant={getStatusBadgeVariant(txn.execution_status)} className="font-mono text-xs">
                        {txn.execution_status}
                      </Badge>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Pagination */}
          <div className="flex items-center justify-between mt-4 pt-4 border-t">
            <div className="text-sm text-muted-foreground">
              Showing {from}-{to} of {filteredTransactions.length} filtered transactions
            </div>
            <div className="flex items-center gap-2">
              <span className="text-sm text-muted-foreground">Rows per page:</span>
              <Select value={itemsPerPage.toString()} onValueChange={(value) => applyFilter(setItemsPerPage, Number(value))}>
                <SelectTrigger className="w-[70px]">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="10">10</SelectItem>
                  <SelectItem value="20">20</SelectItem>
                  <SelectItem value="50">50</SelectItem>
                </SelectContent>
              </Select>
              <div className="flex items-center gap-1">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setCurrentPage(Math.max(1, currentPage - 1))}
                  disabled={currentPage === 1}
                >
                  &lt;
                </Button>
                {[...Array(Math.min(5, totalPages))].map((_, i) => (
                  <Button
                    key={i + 1}
                    variant={currentPage === i + 1 ? 'default' : 'outline'}
                    size="sm"
                    onClick={() => setCurrentPage(i + 1)}
                  >
                    {i + 1}
                  </Button>
                ))}
                {totalPages > 5 && <span className="px-2">...</span>}
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setCurrentPage(Math.min(totalPages, currentPage + 1))}
                  disabled={currentPage === totalPages}
                >
                  &gt;
                </Button>
              </div>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
