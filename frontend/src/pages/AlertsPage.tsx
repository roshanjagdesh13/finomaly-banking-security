import { RecordList, date, human, itemLink } from '@/components/review/Records'
interface Alert {
  id: number; alert_id: string; transaction_id: number; alert_timestamp: string; title: string
  severity: string; risk_score: number; status: string
}
export function AlertsPage() {
  return <RecordList<Alert> title="Alerts" subtitle="Recorded fraud alerts and the transactions they refer to." endpoint="/api/v1/alerts"
    filters={[
      { key: 'status', label: 'Status', options: ['new', 'under_investigation', 'escalated', 'confirmed_fraud', 'false_positive', 'resolved'] },
      { key: 'severity', label: 'Severity', options: ['low', 'medium', 'high', 'critical'] },
    ]}
    columns={[
      { label: 'Alert', show: r => <><strong>{r.title}</strong><br /><span className="text-muted-foreground">{r.alert_id}</span></> },
      { label: 'Transaction', show: r => itemLink('transactions', r.transaction_id, 'View transaction') },
      { label: 'Time', show: r => date(r.alert_timestamp) },
      { label: 'Risk', show: r => human(r.severity) + ' · ' + r.risk_score + '/100' },
      { label: 'Status', show: r => human(r.status) },
    ]} />
}
