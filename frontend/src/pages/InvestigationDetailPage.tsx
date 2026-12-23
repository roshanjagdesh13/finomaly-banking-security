import { RecordDetail, date, human } from '@/components/review/Records'
import type { Investigation } from './InvestigationsPage'
export function InvestigationDetailPage() {
  return <RecordDetail<Investigation> title="Investigation details" endpoint="/api/v1/investigations" back="/investigations" display={r => [
    ['Case', r.case_number], ['Title', r.title], ['Type', human(r.investigation_type)],
    ['Status', human(r.status)], ['Priority', human(r.priority)], ['Opened', date(r.opened_at)],
    ['Closed', date(r.closed_at)], ['Outcome', human(r.outcome)], ['Description', r.description],
    ['Outcome details', r.outcome_details],
  ]} />
}
