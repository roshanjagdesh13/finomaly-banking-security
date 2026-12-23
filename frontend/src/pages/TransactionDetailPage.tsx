import { RecordDetail, currency, date, human } from '@/components/review/Records'
import { risk, type Transaction } from './TransactionsPage'
export function TransactionDetailPage() {
  return <RecordDetail<Transaction> title="Transaction details" endpoint="/api/v1/transactions" back="/transactions" display={r => [
    ['Reference', r.transaction_id], ['Time', date(r.transaction_timestamp)],
    ['Amount', currency(r.amount, r.currency)], ['Type', human(r.transaction_type)],
    ['Status', human(r.status)], ['Risk', risk(r)], ['Channel', human(r.channel)],
    ['Merchant', r.merchant_name], ['Location', [r.transaction_city, r.transaction_country].filter(Boolean).join(', ') || '—'],
    ['Description', r.description],
  ]} />
}
