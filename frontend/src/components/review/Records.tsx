import { useState, type ReactNode } from 'react'
import { useQuery } from '@tanstack/react-query'
import { AxiosError } from 'axios'
import { Link, useParams } from 'react-router-dom'
import { api } from '@/services/api'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'

type RecordId = { id: number }
type Page<T> = { items: T[]; total: number; total_pages: number }
type Filter = { key: string; label: string; options: readonly string[] }
type Column<T> = { label: string; show: (row: T) => ReactNode }

export const human = (value: string | null | undefined) => value ? value.replace(/_/g, ' ') : '—'
export function date(value: string | null | undefined) {
  if (!value) return '—'
  const parsed = new Date(/[Zz]$|[+-]\d{2}:\d{2}$/.test(value) ? value : value + 'Z')
  return Number.isNaN(parsed.valueOf()) ? '—' : parsed.toLocaleString()
}
export function currency(amount: string, code: string) {
  const value = Number(amount)
  if (!Number.isFinite(value)) return '—'
  try { return new Intl.NumberFormat(undefined, { style: 'currency', currency: code }).format(value) }
  catch { return value.toLocaleString() + ' ' + code }
}
export const itemLink = (group: string, id: number, title: string) => (
  <Link className="font-medium text-primary hover:underline" to={'/' + group + '/' + id}>{title}</Link>
)
function LoadFailure({ name, error, retry }: { name: string; error: Error; retry: () => void }) {
  return <div role="alert" className="flex flex-wrap items-center gap-3 rounded border border-destructive/40 p-4">
    <p>{error instanceof AxiosError && error.response?.status === 404 ? 'Record not found.' : 'Could not load ' + name.toLowerCase() + '.'}</p>
    <Button variant="outline" onClick={retry}>Try again</Button>
  </div>
}
export function RecordList<T extends RecordId>({ title, subtitle, endpoint, filters, columns }: {
  title: string; subtitle: string; endpoint: string; filters: readonly Filter[]; columns: readonly Column<T>[]
}) {
  const [page, setPage] = useState(1)
  const [params, setParams] = useState<Record<string, string>>({})
  const report = useQuery({
    queryKey: [endpoint, page, params],
    queryFn: async ({ signal }) => (await api.get<Page<T>>(endpoint, {
      params: { ...params, page, page_size: 20 }, signal, timeout: 10000,
    })).data,
    retry: false,
  })
  return <section className="space-y-5">
    <header><h1 className="text-2xl font-semibold sm:text-3xl">{title}</h1><p className="mt-1 text-sm text-muted-foreground">{subtitle}</p></header>
    <div className="flex flex-wrap items-end gap-3">
      {filters.map(f => <label key={f.key} className="grid gap-1 text-sm">{f.label}
        <select className="rounded border border-border bg-background p-2 capitalize" value={params[f.key] ?? ''} onChange={e => {
          const value = e.target.value
          setPage(1)
          setParams(current => {
            const next = { ...current }
            if (value) next[f.key] = value; else delete next[f.key]
            return next
          })
        }}>
          <option value="">All</option>
          {f.options.map(x => <option key={x} value={x}>{human(x)}</option>)}
        </select>
      </label>)}
      <Button variant="outline" disabled={report.isFetching} onClick={() => report.refetch()}>Refresh</Button>
    </div>
    {report.isPending && <p role="status">Loading {title.toLowerCase()}…</p>}
    {report.error && <LoadFailure name={title} error={report.error} retry={() => report.refetch()} />}
    {report.data && <Card><CardContent className="p-0">
      {report.data.items.length === 0 ? <p className="p-5 text-muted-foreground">No records match these filters.</p> :
        <div className="overflow-x-auto"><table className="w-full text-left text-sm">
          <caption className="sr-only">{title}</caption>
          <thead className="border-b border-border bg-muted/30"><tr>{columns.map(c => <th key={c.label} scope="col" className="px-4 py-3">{c.label}</th>)}</tr></thead>
          <tbody>{report.data.items.map(row => <tr key={row.id} className="border-b border-border last:border-0">
            {columns.map(c => <td className="px-4 py-3 align-top" key={c.label}>{c.show(row)}</td>)}
          </tr>)}</tbody>
        </table></div>}
      <div className="flex flex-wrap items-center justify-between gap-3 border-t px-4 py-3">
        <span className="text-sm text-muted-foreground">{report.data.total} records · page {page} of {Math.max(1, report.data.total_pages)}</span>
        <div className="flex gap-2">
          <Button variant="outline" size="sm" disabled={page <= 1 || report.isFetching} onClick={() => setPage(page - 1)}>Previous</Button>
          <Button variant="outline" size="sm" disabled={page >= report.data.total_pages || report.isFetching} onClick={() => setPage(page + 1)}>Next</Button>
        </div>
      </div>
    </CardContent></Card>}
  </section>
}
export function RecordDetail<T>({ endpoint, back, title, display }: {
  endpoint: string; back: string; title: string; display: (row: T) => Array<[string, ReactNode]>
}) {
  const { id } = useParams()
  const valid = !!id && /^\d+$/.test(id)
  const result = useQuery({
    queryKey: [endpoint, id],
    queryFn: async ({ signal }) => (await api.get<T>(endpoint + '/' + id, { signal, timeout: 10000 })).data,
    enabled: valid,
    retry: false,
  })
  return <section className="space-y-4">
    <Link className="text-sm text-primary hover:underline" to={back}>Back to list</Link>
    <Card><CardHeader><CardTitle>{title}</CardTitle></CardHeader><CardContent>
      {!valid ? <p role="alert">Invalid record ID.</p> : result.error ?
        <LoadFailure name={title} error={result.error} retry={() => result.refetch()} /> : result.data ?
          <dl className="grid grid-cols-1 gap-4 md:grid-cols-2">{display(result.data).map(([name, value]) => (
            <div className="min-w-0 break-words" key={name}><dt className="text-sm text-muted-foreground">{name}</dt><dd className="mt-1 whitespace-pre-wrap">{value ?? '—'}</dd></div>
          ))}</dl> : <p role="status">Loading record…</p>}
    </CardContent></Card>
  </section>
}
