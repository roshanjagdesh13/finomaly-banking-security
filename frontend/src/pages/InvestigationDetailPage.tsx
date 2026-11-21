import { useParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { 
  AlertTriangle, 
  User, 
  Clock, 
  FileText, 
  MapPin,
  Shield,
  TrendingUp,
  Download,
  CheckCircle
} from 'lucide-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'

export function InvestigationDetailPage() {
  const { id } = useParams()

  const { data: investigation } = useQuery({
    queryKey: ['investigation', id],
    queryFn: async () => {
      // Mock data based on the screenshot
      return {
        id: 'INV-2025-8842',
        case_number: 'INV-2025-8842',
        severity: 'CRITICAL',
        status: 'IN PROGRESS',
        sla_remaining: '42m',
        customer: {
          name: 'Vanguard Corp',
          account: 'ACC-88319-02',
          profile: 'Federal Wire P...',
          tier: 'COMMERCIAL TIER-1'
        },
        primary_subject: {
          name: 'Robert Sterling',
          role: '(CFO)',
          verification: 'SIM Swapped (2h ago)'
        },
        contact: {
          status: 'Alert | Mgmt on Flight',
          flight_status: 'Transit JFK>FRA'
        },
        total_at_risk: 482500.00,
        rule_match: '#A-082 Auto-Lockup 100% of Wire',
        risk_score: 87,
        ml_confidence: 99.4,
        velocity_anomaly: 0.36,
        geo_inconsistency: 0.99,
        device_mole: 1.0,
        association: 0.82,
        timeline: [
          {
            time: '13:48:12 UTC',
            event: 'Self-Service Credential Reset Initiated',
            details: 'Initiated via Self-service Residential Proxy (IP: 92.119.160.22)',
            stage: 'Stage 1: Probe'
          },
          {
            time: '13:58:33 UTC',
            event: 'MFA Fallback Requested & Phone Override Attempted',
            details: 'SIM swap: Confirmation receiver from carrier address (Verizon US)',
            stage: 'Stage 2: Takeover'
          },
          {
            time: '14:02:47 UTC',
            event: 'FedLine Outbound Wire ATN-998412 ($482,500.00) Initiated',
            details: 'Wire intercepted in egress queue. Target: beneficiary placed under operational freeze.',
            stage: 'Stage 3: Exfiltration'
          },
          {
            time: '14:12:04 (141s)',
            event: 'BankShield AI Autonomous Sentinel Hold Triggered',
            details: 'Hire intercepted in egress queue. Target: BNYS: 8810...041',
            stage: 'Auto-Halted'
          }
        ],
        forensics: [
          {
            vault: '5 Vault Artifacts',
            label: 'PCAP Payload Snapshot',
            details: 'Full TLS encrypted-header handshake capture incl TCP...',
            hash: 'SHA256: 4b01...c031',
            verified: true
          },
          {
            label: 'Carrier Telemetry Attestation',
            details: 'Direct Verizon Wireless API event response (SIM re-ICCD reassignment.',
            status: 'Compromised'
          },
          {
            label: 'Biometric Keystroke Profile',
            details: 'Flight cadence and key-hold anomalies; Browser reports (Linux kernel inside Apple WebKit signatures.',
            deviation: '70% Dev: +78.4A'
          }
        ],
        network_topology: {
          vanguard_global: {
            amount: 442500,
            status: 'SWIFT Wire',
            account: '#982612'
          },
          intermediary_clearing: {
            label: 'Intermediary Clearing',
            status: 'CH-ZDF-SWIFT'
          },
          clustered_split: {
            label: 'Clustered Split Layering Hop',
            count: 5
          },
          mule_network: {
            label: 'Mule Clas Flagsht',
            account: '#7718',
            amount: 10000
          }
        }
      }
    }
  })

  if (!investigation) {
    return <div className="flex items-center justify-center h-screen">Loading...</div>
  }

  return (
    <div className="space-y-6 pb-8">
      {/* Header */}
      <div className="flex items-start justify-between">
        <div className="space-y-2">
          <div className="flex items-center gap-3">
            <h1 className="text-3xl font-bold">Investigation Workspace</h1>
            <Badge variant="destructive">
              {investigation.severity} SEVERITY
            </Badge>
            <Badge variant="default">
              {investigation.status}
            </Badge>
            <Badge variant="outline">
              ⏱ SLA: {investigation.sla_remaining} remaining
            </Badge>
          </div>
          <div className="flex items-center gap-2 text-sm text-muted-foreground">
            <span className="font-mono font-bold">Case #{investigation.case_number}</span>
            <span>•</span>
            <span>Assigned: Dir. E. Vance</span>
          </div>
          <p className="text-muted-foreground">
            High-Velocity Account Takeover & Wire Structuring Pattern + Autonomous Sentinel Hold Triggered
          </p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline">
            <Download className="h-4 w-4 mr-2" />
            Instant Account Freeze
          </Button>
          <Button variant="outline">
            <FileText className="h-4 w-4 mr-2" />
            Escalate to FinCEN / SAR
          </Button>
          <Button>
            <CheckCircle className="h-4 w-4 mr-2" />
            Confirm Fraud
          </Button>
          <Button variant="secondary">
            Contact Cardholder
          </Button>
        </div>
      </div>

      {/* Main Grid */}
      <div className="grid grid-cols-3 gap-6">
        {/* Left Column - Subject Profile */}
        <Card>
          <CardHeader>
            <CardTitle>TARGET SUBJECT PROFILE</CardTitle>
            <CardDescription>{investigation.customer.tier}</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <p className="text-sm text-muted-foreground">Org. Name/Entity</p>
              <p className="font-bold text-lg">{investigation.customer.name}</p>
              <p className="text-sm text-muted-foreground">
                {investigation.customer.account} • {investigation.customer.profile}
              </p>
            </div>

            <div className="border-t pt-4">
              <p className="text-sm text-muted-foreground">Primary Signatory</p>
              <p className="font-bold">{investigation.primary_subject.name}</p>
              <p className="text-sm">{investigation.primary_subject.role}</p>
              <div className="mt-2">
                <Badge variant="destructive" className="text-xs">
                  {investigation.primary_subject.verification}
                </Badge>
              </div>
            </div>

            <div className="border-t pt-4">
              <p className="text-sm text-muted-foreground">Contact / Verification</p>
              <Badge variant="default">{investigation.contact.status}</Badge>
              <p className="text-xs text-muted-foreground mt-2">
                Current Flight Status: {investigation.contact.flight_status}
              </p>
            </div>

            <div className="border-t pt-4 space-y-2">
              <div>
                <p className="text-xs text-muted-foreground">TOTAL AT-RISK EXPOSURE</p>
                <p className="text-2xl font-bold">${investigation.total_at_risk.toLocaleString()}</p>
                <p className="text-xs text-muted-foreground mt-1">
                  Sentinel Rule #{investigation.rule_match}
                </p>
              </div>
            </div>

            <div className="border-t pt-4">
              <p className="text-sm font-semibold mb-2">DETECTION TIMESTAMP</p>
              <p className="text-sm">
                <Clock className="inline h-3 w-3 mr-1" />
                2025-05-18 14:12:04.182 UTC
              </p>
            </div>

            <div className="border-t pt-4 space-y-3">
              <div>
                <p className="text-xs text-muted-foreground">Normal:</p>
                <div className="flex items-center justify-between">
                  <span className="text-xs">Monthly Velocity</span>
                  <span className="font-mono">$120,000/mo</span>
                </div>
                <div className="h-1 bg-secondary rounded-full mt-1">
                  <div className="h-full bg-green-500 rounded-full" style={{ width: '30%' }} />
                </div>
              </div>

              <div>
                <p className="text-xs text-muted-foreground">Today:</p>
                <div className="flex items-center justify-between">
                  <span className="text-xs">Monthly Velocity Spike</span>
                  <Badge variant="destructive">+610% Outlier</Badge>
                </div>
                <div className="h-1 bg-secondary rounded-full mt-1">
                  <div className="h-full bg-red-500 rounded-full" style={{ width: '100%' }} />
                </div>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Center Column - Neural Risk Assessment & Timeline */}
        <Card className="col-span-2">
          <CardHeader>
            <div className="flex items-center justify-between">
              <div>
                <CardTitle>Neural Risk Ensemble v4.2</CardTitle>
                <CardDescription>
                  Combined XGBoost Gradient Classifier + Temporal Graph Network fusion Anomaly + Behavioral...
                </CardDescription>
              </div>
              <Badge variant="secondary">99.4% ML Confidence</Badge>
            </div>
          </CardHeader>
          <CardContent>
            <div className="flex items-center justify-center mb-6">
              <div className="relative">
                <svg className="transform -rotate-90 w-40 h-40">
                  <circle
                    cx="80"
                    cy="80"
                    r="70"
                    stroke="currentColor"
                    strokeWidth="12"
                    fill="transparent"
                    className="text-muted"
                  />
                  <circle
                    cx="80"
                    cy="80"
                    r="70"
                    stroke="currentColor"
                    strokeWidth="12"
                    fill="transparent"
                    strokeDasharray={`${2 * Math.PI * 70}`}
                    strokeDashoffset={`${2 * Math.PI * 70 * (1 - investigation.risk_score / 100)}`}
                    className="text-red-500"
                  />
                </svg>
                <div className="absolute inset-0 flex flex-col items-center justify-center">
                  <div className="text-4xl font-bold">{investigation.risk_score}</div>
                  <div className="text-xs text-muted-foreground">CRITICAL RISK</div>
                  <div className="text-xs text-red-500 font-bold">SALY: 8-3ed</div>
                </div>
              </div>
              <div className="ml-8 space-y-3">
                <div>
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-sm">Velocity Anomaly</span>
                    <span className="font-bold">{investigation.velocity_anomaly}</span>
                  </div>
                  <div className="h-2 bg-secondary rounded-full">
                    <div className="h-full bg-orange-500 rounded-full" style={{ width: '36%' }} />
                  </div>
                </div>
                <div>
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-sm">Geo Inconsistency Telemetry</span>
                    <span className="font-bold">{investigation.geo_inconsistency}</span>
                  </div>
                  <div className="h-2 bg-secondary rounded-full">
                    <div className="h-full bg-red-500 rounded-full" style={{ width: '99%' }} />
                  </div>
                </div>
                <div>
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-sm">Device Mole Associstion</span>
                    <span className="font-bold">{investigation.device_mole}</span>
                  </div>
                  <div className="h-2 bg-secondary rounded-full">
                    <div className="h-full bg-red-500 rounded-full" style={{ width: '100%' }} />
                  </div>
                </div>
                <div>
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-sm">Mule Node Association</span>
                    <span className="font-bold">{investigation.association}</span>
                  </div>
                  <div className="h-2 bg-secondary rounded-full">
                    <div className="h-full bg-orange-500 rounded-full" style={{ width: '82%' }} />
                  </div>
                </div>
              </div>
            </div>

            {/* Timeline */}
            <div className="border-t pt-6">
              <div className="flex items-center justify-between mb-4">
                <h3 className="font-semibold">Execution Sequence & Kill Chain Timeline</h3>
                <Badge variant="outline">Real-Time Log Stream</Badge>
              </div>
              <div className="space-y-4">
                {investigation.timeline.map((event, index) => (
                  <div key={index} className="flex gap-4">
                    <div className="flex flex-col items-center">
                      <div className={`w-3 h-3 rounded-full ${
                        event.stage.includes('Auto-Halted') ? 'bg-red-500' :
                        event.stage.includes('Exfiltration') ? 'bg-orange-500' :
                        event.stage.includes('Takeover') ? 'bg-yellow-500' :
                        'bg-blue-500'
                      }`} />
                      {index < investigation.timeline.length - 1 && (
                        <div className="w-0.5 h-full bg-border mt-1" />
                      )}
                    </div>
                    <div className="flex-1 pb-4">
                      <div className="flex items-center gap-2 mb-1">
                        <span className="text-xs font-mono text-muted-foreground">
                          {event.time}
                        </span>
                        <Badge variant={
                          event.stage.includes('Auto-Halted') ? 'destructive' : 'secondary'
                        } className="text-xs">
                          {event.stage}
                        </Badge>
                      </div>
                      <p className="font-semibold text-sm">{event.event}</p>
                      <p className="text-xs text-muted-foreground mt-1">{event.details}</p>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Forensic Chain of Custody */}
      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <div>
              <CardTitle>Forensic Chain of Custody</CardTitle>
              <CardDescription>{investigation.forensics[0].vault}</CardDescription>
            </div>
            <Button variant="outline" size="sm">
              Add forensic finding or investig ▶
            </Button>
          </div>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-3 gap-4">
            {investigation.forensics.map((item, index) => (
              <Card key={index}>
                <CardContent className="pt-6">
                  <div className="space-y-2">
                    <div className="flex items-center justify-between">
                      <Badge variant="secondary">{item.label}</Badge>
                      {item.verified && <CheckCircle className="h-4 w-4 text-green-500" />}
                    </div>
                    <p className="text-xs text-muted-foreground">{item.details}</p>
                    {item.hash && (
                      <p className="text-xs font-mono text-muted-foreground">{item.hash}</p>
                    )}
                    {item.status && (
                      <Badge variant="destructive" className="text-xs">{item.status}</Badge>
                    )}
                    {item.deviation && (
                      <p className="text-xs">
                        <span className="text-muted-foreground">{item.deviation}</span>
                      </p>
                    )}
                    <Button variant="ghost" size="sm" className="w-full mt-2">
                      ⬇
                    </Button>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Additional Sections */}
      <div className="grid grid-cols-3 gap-6">
        <Card>
          <CardHeader>
            <CardTitle>Investigator Collaboration</CardTitle>
            <CardDescription>SECURE THREAD</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-3 text-sm">
              <div className="p-3 bg-muted rounded">
                <p className="font-semibold">Dir. Elena Vance</p>
                <p className="text-xs text-muted-foreground">14:28:31</p>
                <p className="mt-1 text-xs">
                  Confirmed with customer—legitimate travel, CFO Robert Sterling is currently on flight LH411 and did NOT authorize wire transfer #998412; initiating emergency asset hod.
                </p>
              </div>
              <div className="p-3 bg-blue-50 dark:bg-blue-950 rounded">
                <p className="text-xs text-muted-foreground">
                  ℹ️ Verified landline phone call with CFO office confirmed travel timeline; Sentinel phone call from in-flight LH411 and confirmed credentials not made by CFO; emergency freeze initiated
                </p>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Registered Treasury</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-sm">
              <p className="text-muted-foreground mb-2">New York, NY</p>
              <div className="aspect-video bg-muted rounded flex items-center justify-center">
                <MapPin className="h-8 w-8 text-muted-foreground" />
              </div>
              <p className="text-xs text-muted-foreground mt-2">
                100 Wall St, New York, US
              </p>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Final Case Disposition</CardTitle>
            <Badge variant="destructive">MANDATORY</Badge>
          </CardHeader>
          <CardContent className="space-y-3">
            <div className="text-sm space-y-2">
              <div className="flex items-center gap-2">
                <input type="radio" id="adjudication1" name="adjudication" />
                <label htmlFor="adjudication1">Confirm Fraud & Retain Asse</label>
              </div>
              <div className="flex items-center gap-2">
                <input type="checkbox" id="auto1" />
                <label htmlFor="auto1" className="text-xs">
                  Automatically generate FinCEN Form 111 (Suspicious Activity Report) draft
                </label>
              </div>
              <div className="flex items-center gap-2">
                <input type="checkbox" id="auto2" />
                <label htmlFor="auto2" className="text-xs">
                  Notify Global SWIFT Interdiction Network with recipient IBAN telemetry
                </label>
              </div>
              <div className="flex items-center gap-2">
                <input type="checkbox" id="auto3" />
                <label htmlFor="auto3" className="text-xs">
                  Reset CFO enterprise credentials & blacklist for exit relay node
                </label>
              </div>
            </div>
            <Button className="w-full">
              <Shield className="h-4 w-4 mr-2" />
              Submit Final Case Disposition
            </Button>
          </CardContent>
        </Card>
      </div>

      {/* Multi-Hop Fraud Network Topology */}
      <Card>
        <CardHeader>
          <CardTitle>Multi-Hop Fraud Network Topology</CardTitle>
          <CardDescription>Node Clustered via Neo4j Graph DB</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="h-64 bg-muted rounded flex items-center justify-center">
            <p className="text-muted-foreground">[Network topology visualization]</p>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
