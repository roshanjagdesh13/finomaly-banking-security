import { RecordList, currency, date, human, itemLink } from '@/components/review/Records'
export interface Transaction {
  id: number; transaction_id: string; transaction_timestamp: string; amount: string; currency: string
  transaction_type: string; status: string; fraud_checked: boolean; risk_level: string; risk_score: number
  description: string | null; merchant_name: string | null; channel: string | null
  transaction_country: string | null; transaction_city: string | null
}
export const risk = (r: Transaction) => r.fraud_checked ? human(r.risk_level) + ' · ' + r.risk_score + '/100' : 'Not assessed'
export function TransactionsPage() {
  return <RecordList<Transaction> title="Transactions" subtitle="Persisted records. Unassessed is not the same as low risk." endpoint="/api/v1/transactions"
    filters={[{ key: 'transaction_type', label: 'Type', options: ['deposit', 'payment', 'transfer', 'withdrawal', 'card_payment', 'international_transfer'] },{key:'status',label:'Status',options:['pending','completed','failed','reversed']}]}
    columns={[
      { label: 'Reference', show: r => itemLink('transactions', r.id, r.transaction_id) },
      { label: 'Time', show: r => date(r.transaction_timestamp) },
      { label: 'Type', show: r => human(r.transaction_type) },
      { label: 'Amount', show: r => currency(r.amount, r.currency) },
      { label: 'Risk', show: risk },
      { label: 'Status', show: r => human(r.status) },
    ]} />
}
