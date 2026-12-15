import assert from 'node:assert/strict'
import { test } from 'node:test'
import { filterTransactions, paginateTransactions } from '../src/pages/transactionFilters.ts'

const defaults = {
  search: '', channel: 'All', currency: 'All', risk: 'All',
  status: 'All', amount: 'All', highRiskOnly: false,
}
const rows = [
  { id: 'TX-1', account_number: 'ACC-01', customer_name: 'Test One', currency: 'USD', channel: 'ACH', amount: 9_999,
    risk_level: 'HIGH', execution_status: 'UNDER REVIEW' },
  { id: 'TX-2', account_number: 'ACC-02', customer_name: 'Test Two', currency: 'EUR', channel: 'ACH', amount: 10_000,
    risk_level: 'MODERATE', execution_status: 'CLEARED' },
  { id: 'TX-3', account_number: 'ACC-03', customer_name: 'Test Three', currency: 'EUR', channel: 'SWIFT', amount: 100_000,
    risk_level: 'CRITICAL', execution_status: 'UNDER REVIEW' },
]
const ids = (changes) => filterTransactions(rows, { ...defaults, ...changes }).map((row) => row.id)

test('combines currency, status, channel, and risk filters', () => {
  assert.deepEqual(ids({ currency: 'EUR', status: 'UNDER REVIEW', channel: 'SWIFT', highRiskOnly: true }), ['TX-3'])
  assert.deepEqual(ids({ currency: 'EUR', status: 'CLEARED', highRiskOnly: true }), [])
  assert.deepEqual(ids({ risk: 'HIGH' }), ['TX-1'])
})

test('uses nonoverlapping amount thresholds', () => {
  assert.deepEqual(ids({ amount: '1k-10k' }), ['TX-1'])
  assert.deepEqual(ids({ amount: '10k-100k' }), ['TX-2'])
  assert.deepEqual(ids({ amount: '100k+' }), ['TX-3'])
})

test('finds account numbers, customer names, and IDs without case or whitespace sensitivity', () => {
  assert.deepEqual(ids({ search: ' acc-02 ' }), ['TX-2'])
  assert.deepEqual(ids({ search: 'TEST THREE' }), ['TX-3'])
  assert.deepEqual(ids({ search: 'tx-1' }), ['TX-1'])
})

test('keeps page range in bounds after a filter change and shows a zero range for no results', () => {
  assert.deepEqual(paginateTransactions([], 9, 10), { rows: [], currentPage: 1, totalPages: 1, from: 0, to: 0 })
  assert.deepEqual(paginateTransactions(rows, 9, 2), {
    rows: [rows[2]], currentPage: 2, totalPages: 2, from: 3, to: 3,
  })
})
