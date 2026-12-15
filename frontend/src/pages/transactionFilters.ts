interface FilterableTransaction {
  id: string
  customer_name: string
  account_number: string
  currency: string
  channel: string
  amount: number
  risk_level: string
  execution_status: string
}

interface TransactionFilters {
  search: string
  channel: string
  currency: string
  risk: string
  status: string
  amount: string
  highRiskOnly: boolean
}

const amountRanges: Record<string, readonly [number, number]> = {
  '1k-10k': [1_000, 10_000],
  '10k-100k': [10_000, 100_000],
  '100k+': [100_000, Infinity],
}

export function filterTransactions<T extends FilterableTransaction>(
  transactions: T[],
  filters: TransactionFilters,
): T[] {
  const search = filters.search.trim().toLowerCase()
  const range = amountRanges[filters.amount]
  return transactions.filter((transaction) => {
    if (filters.highRiskOnly && !['CRITICAL', 'HIGH'].includes(transaction.risk_level)) return false
    if (filters.channel !== 'All' && transaction.channel !== filters.channel) return false
    if (filters.currency !== 'All' && transaction.currency !== filters.currency) return false
    if (filters.risk !== 'All' && transaction.risk_level !== filters.risk) return false
    if (filters.status !== 'All' && transaction.execution_status !== filters.status) return false
    if (range && (transaction.amount < range[0] || transaction.amount >= range[1])) return false

    return !search || [transaction.id, transaction.customer_name, transaction.account_number]
      .some((field) => field.toLowerCase().includes(search))
  })
}

export function paginateTransactions<T>(transactions: T[], page: number, pageSize: number) {
  const totalPages = Math.max(1, Math.ceil(transactions.length / pageSize))
  const currentPage = Math.max(1, Math.min(page, totalPages))
  const start = (currentPage - 1) * pageSize
  const rows = transactions.slice(start, start + pageSize)
  return { rows, currentPage, totalPages, from: rows.length ? start + 1 : 0, to: start + rows.length }
}
