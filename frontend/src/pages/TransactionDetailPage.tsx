import { useParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { ArrowLeft, AlertTriangle, MapPin, CreditCard, User, Clock, Shield } from 'lucide-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { useNavigate } from 'react-router-dom'

export function TransactionDetailPage() {
  const { id } = useParams()
  const navigate = useNavigate()

  const { data: transaction } = useQuery({
    queryKey: ['transaction', id],
    queryFn: async () => {
      // Mock data
      return {
        id: id || 'TXN-998412',
        timestamp: '2025-05-18 14:42:19 UTC',
        amount: 482500.00,
        currency: 'USD',
        status: 'FROZEN',
        risk_score: 96,
        risk_level: 'CRITICAL',
        channel: 'SWIFT Wire',
        customer: {
          name: 'Vanguard Corp',
          account: 'ACC-88319',
          type: 'Corp Tier-1'
        },
        counterparty: {
          name: 'Apex Holdings CN',
          location: 'Zurich IBAN: CH930...',
          bank: 'Credit Suisse'
        },
        fraud_indicators: [
          { type: 'Geofence Jump', severity: 'HIGH', description: 'Transaction initiated from unusual location' },
          { type: 'Velocity Anomaly', severity: 'CRITICAL', description: 'Transaction amount 610% above normal pattern' },
          { type: 'Device Mismatch', severity: 'HIGH', description: 'New device not recognized in customer profile' },
          { type: 'Off-Hours Activity', severity: 'MODERATE', description: 'Transaction outside business hours' }
        ],
        ml_features: {
          amount_z_score: 4.8,
          velocity_score: 0.96,
          device_fingerprint_match: 0.02,
          geolocation_consistency: 0.01
        }
      }
    }
  })

  if (!transaction) {
    return <div className="flex items-center justify-center h-screen">Loading...</div>
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center gap-4">
        <Button variant="ghost" size="icon" onClick={() => navigate('/transactions')}>
          <ArrowLeft className="h-5 w-5" />
        </Button>
        <div className="flex-1">
          <div className="flex items-center gap-3">
            <h1 className="text-3xl font-bold">Transaction Details</h1>
            <Badge variant="destructive" className="text-base">
              {transaction.risk_score}/100 - {transaction.risk_level}
            </Badge>
            <Badge variant={
              transaction.status === 'FROZEN' ? 'destructive' :
              transaction.status === 'CLEARED' ? 'outline' : 'default'
            }>
              {transaction.status}
            </Badge>
          </div>
          <p className="text-muted-foreground mt-1 font-mono">{transaction.id}</p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline">
            <AlertTriangle className="h-4 w-4 mr-2" />
            Create Investigation
          </Button>
          <Button variant="outline">Mark as False Positive</Button>
          <Button>Release Hold</Button>
        </div>
      </div>

      {/* Main Grid */}
      <div className="grid grid-cols-3 gap-6">
        {/* Transaction Overview */}
        <Card>
          <CardHeader>
            <CardTitle>Transaction Overview</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <p className="text-sm text-muted-foreground">Amount</p>
              <p className="text-3xl font-bold">
                ${transaction.amount.toLocaleString()}
              </p>
              <p className="text-sm text-muted-foreground">{transaction.currency}</p>
            </div>
            <div>
              <p className="text-sm text-muted-foreground">Channel</p>
              <p className="font-semibold">{transaction.channel}</p>
            </div>
            <div>
              <p className="text-sm text-muted-foreground">Timestamp</p>
              <p className="font-semibold">
                <Clock className="inline h-3 w-3 mr-1" />
                {transaction.timestamp}
              </p>
            </div>
            <div>
              <p className="text-sm text-muted-foreground">Processing Status</p>
              <Badge variant="destructive" className="mt-1">{transaction.status}</Badge>
            </div>
          </CardContent>
        </Card>

        {/* Customer Information */}
        <Card>
          <CardHeader>
            <CardTitle>Customer Information</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <p className="text-sm text-muted-foreground">Customer Name</p>
              <p className="font-semibold text-lg">{transaction.customer.name}</p>
            </div>
            <div>
              <p className="text-sm text-muted-foreground">Account Number</p>
              <p className="font-mono font-semibold">{transaction.customer.account}</p>
            </div>
            <div>
              <p className="text-sm text-muted-foreground">Account Type</p>
              <Badge variant="outline">{transaction.customer.type}</Badge>
            </div>
            <Button variant="outline" className="w-full mt-4">
              <User className="h-4 w-4 mr-2" />
              View Customer Profile
            </Button>
          </CardContent>
        </Card>

        {/* Counterparty Information */}
        <Card>
          <CardHeader>
            <CardTitle>Counterparty Information</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <p className="text-sm text-muted-foreground">Beneficiary</p>
              <p className="font-semibold text-lg">{transaction.counterparty.name}</p>
            </div>
            <div>
              <p className="text-sm text-muted-foreground">Location</p>
              <p className="font-semibold">
                <MapPin className="inline h-3 w-3 mr-1" />
                {transaction.counterparty.location}
              </p>
            </div>
            <div>
              <p className="text-sm text-muted-foreground">Banking Institution</p>
              <p className="font-semibold">{transaction.counterparty.bank}</p>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Fraud Indicators */}
      <Card>
        <CardHeader>
          <CardTitle>Fraud Indicators</CardTitle>
          <CardDescription>
            Automated detection rules and ML models that flagged this transaction
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-2 gap-4">
            {transaction.fraud_indicators.map((indicator, index) => (
              <div key={index} className="flex items-start gap-3 p-4 border rounded-lg">
                <AlertTriangle className={`h-5 w-5 mt-0.5 ${
                  indicator.severity === 'CRITICAL' ? 'text-red-500' :
                  indicator.severity === 'HIGH' ? 'text-orange-500' :
                  'text-yellow-500'
                }`} />
                <div className="flex-1">
                  <div className="flex items-center justify-between mb-1">
                    <span className="font-semibold">{indicator.type}</span>
                    <Badge variant={
                      indicator.severity === 'CRITICAL' ? 'destructive' :
                      indicator.severity === 'HIGH' ? 'default' : 'secondary'
                    }>
                      {indicator.severity}
                    </Badge>
                  </div>
                  <p className="text-sm text-muted-foreground">{indicator.description}</p>
                </div>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* ML Risk Assessment */}
      <Card>
        <CardHeader>
          <CardTitle>ML Risk Assessment</CardTitle>
          <CardDescription>Machine learning model feature analysis</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            <div>
              <div className="flex items-center justify-between mb-2">
                <span className="text-sm">Amount Z-Score (Deviation from Normal)</span>
                <span className="font-bold">{transaction.ml_features.amount_z_score}</span>
              </div>
              <div className="h-2 bg-secondary rounded-full">
                <div className="h-full bg-red-500 rounded-full" style={{ width: '96%' }} />
              </div>
            </div>
            <div>
              <div className="flex items-center justify-between mb-2">
                <span className="text-sm">Velocity Score</span>
                <span className="font-bold">{transaction.ml_features.velocity_score}</span>
              </div>
              <div className="h-2 bg-secondary rounded-full">
                <div className="h-full bg-red-500 rounded-full" style={{ width: '96%' }} />
              </div>
            </div>
            <div>
              <div className="flex items-center justify-between mb-2">
                <span className="text-sm">Device Fingerprint Match</span>
                <span className="font-bold">{transaction.ml_features.device_fingerprint_match}</span>
              </div>
              <div className="h-2 bg-secondary rounded-full">
                <div className="h-full bg-red-500 rounded-full" style={{ width: '2%' }} />
              </div>
            </div>
            <div>
              <div className="flex items-center justify-between mb-2">
                <span className="text-sm">Geolocation Consistency</span>
                <span className="font-bold">{transaction.ml_features.geolocation_consistency}</span>
              </div>
              <div className="h-2 bg-secondary rounded-full">
                <div className="h-full bg-red-500 rounded-full" style={{ width: '1%' }} />
              </div>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Action Log */}
      <Card>
        <CardHeader>
          <CardTitle>Action Log</CardTitle>
          <CardDescription>Transaction lifecycle and investigation history</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-3">
            <div className="flex gap-3 items-start">
              <div className="w-2 h-2 rounded-full bg-red-500 mt-2" />
              <div className="flex-1">
                <div className="flex items-center justify-between">
                  <span className="font-semibold">Transaction Auto-Frozen</span>
                  <span className="text-xs text-muted-foreground">14:42:20 UTC</span>
                </div>
                <p className="text-sm text-muted-foreground">
                  Sentinel AI triggered automatic hold based on risk score 96/100
                </p>
              </div>
            </div>
            <div className="flex gap-3 items-start">
              <div className="w-2 h-2 rounded-full bg-orange-500 mt-2" />
              <div className="flex-1">
                <div className="flex items-center justify-between">
                  <span className="font-semibold">High-Risk Alert Generated</span>
                  <span className="text-xs text-muted-foreground">14:42:19 UTC</span>
                </div>
                <p className="text-sm text-muted-foreground">
                  Multiple fraud indicators detected, escalated to fraud team
                </p>
              </div>
            </div>
            <div className="flex gap-3 items-start">
              <div className="w-2 h-2 rounded-full bg-blue-500 mt-2" />
              <div className="flex-1">
                <div className="flex items-center justify-between">
                  <span className="font-semibold">Transaction Initiated</span>
                  <span className="text-xs text-muted-foreground">14:42:19 UTC</span>
                </div>
                <p className="text-sm text-muted-foreground">
                  SWIFT wire transfer request received from customer
                </p>
              </div>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
