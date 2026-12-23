import { RecordList, date, human, itemLink } from '@/components/review/Records'
export interface Investigation {
  id: number; case_number: string; alert_id: number; title: string; description: string | null
  investigation_type: string; status: string; priority: string; opened_at: string; closed_at: string | null
  outcome: string | null; outcome_details: string | null
}
export function InvestigationsPage() {
  return <RecordList<Investigation> title="Investigations" subtitle="Persisted analyst cases and recorded outcomes." endpoint="/api/v1/investigations"
    filters={[
      { key: 'status', label: 'Status', options: ['open', 'in_progress', 'pending_info', 'escalated', 'closed'] },
      { key: 'priority', label: 'Priority', options: ['low', 'medium', 'high', 'urgent'] },
    ]}
    columns={[
      { label: 'Case', show: r => itemLink('investigations', r.id, r.case_number) },
      { label: 'Title', show: r => r.title },
      { label: 'Opened', show: r => date(r.opened_at) },
      { label: 'Priority', show: r => human(r.priority) },
      { label: 'Status', show: r => human(r.status) },
    ]} />
}
