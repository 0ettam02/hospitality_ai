"use client"
import { createContext, useContext, useState, type ReactNode } from "react"
import { useQuery } from "@tanstack/react-query"
import { Inbox, Search } from "lucide-react"
import { label, stamp } from "./format"
import type { Hotel, Identity, Row } from "./api"
export { Button } from "@/components/ui/button"

export type Item = Row & {
  name: string; state: string; code: string; agent_id: string; goal: string; intent: string; autonomy: number;
  reference: string; version_id: string; version: number; skill_id: string; spec: string; reason: string; result: string; summary: string;
  request: string; error: string; body: string; kind: string; report: string; source: string; subject: string; actor: string; event: string;
  tools: string[]; skills: string[]; metrics: { tasks: number; completed: number }; implemented: number; enabled: number;
  score: number; previous: number | null; outcome: string; details: string; correction: string; action: string; tool: string;
  number: string; type_id: string; rate: number; guest_id: string; room_id: string; arrival: string; departure: string; loyal: number;
  role: string; email: string; fee: number; stopped: number; assisted: number; learning: string; model: string; provider: string;
  gepa_available: boolean;
  task_id: string; priority: number; late_hour: number; instructions: string; method: string; passed: number; baseline: number
}

export type Session = {
  user: Identity; hotel: Hotel; admin: boolean; write: boolean; go: (page: string) => void;
  run: (path: string, body?: object, method?: string, message?: string) => Promise<Item | undefined>; busy: boolean
}
export const Context = createContext<Session | null>(null)
export function useSession() { return useContext(Context)! }
export async function api<T>(path: string, hotel = "", csrf = "", method = "GET", body?: object): Promise<T> {
  const res = await fetch("/api/v1" + path, { method, headers: { "Content-Type": "application/json", "X-Hotel-ID": hotel, "X-CSRF-Token": csrf }, body: body ? JSON.stringify(body) : undefined, cache: "no-store" })
  if (res.status === 401 && path !== "/auth/login" && path !== "/auth/me") window.dispatchEvent(new Event("expired"))
  const value = await res.json().catch(() => ({ detail: "Servizio non disponibile" }))
  if (!res.ok) throw Error(value.detail || "Errore della richiesta")
  return value
}
export function useData<T = Item[]>(path: string, interval = 5000) {
  const { hotel, user } = useSession()
  return useQuery<T>({ queryKey: [hotel.id, path], queryFn: () => api<T>(path, hotel.id, user.csrf), enabled: !!path, refetchInterval: interval || false })
}
export function useList(path: string) { return useData(path).data ?? [] }
export function Badge({ state }: { state: string }) { return <span className={"badge " + state}>{label(state)}</span> }
export function Empty({ children = "Nessun elemento da mostrare" }: { children?: ReactNode }) {
  return <div className="empty"><Inbox />{children}</div>
}
export function Table({ rows, columns, search = true }: { rows: Item[]; columns: Record<string, (x: Item) => ReactNode>; search?: boolean }) {
  const [q, setQ] = useState("")
  const filtered = rows.filter(x => JSON.stringify(Object.values(x)).toLowerCase().includes(q.toLowerCase()))
  return <>{search && rows.length > 0 && <label className="search"><Search size={16} /><input aria-label="Cerca nella tabella" placeholder="Filtra risultati…" value={q} onChange={e => setQ(e.target.value)} /></label>}
    {!filtered.length ? <Empty /> : <div className="scroll"><table><thead><tr>{Object.keys(columns).map(k => <th key={k}>{k}</th>)}</tr></thead>
      <tbody>{filtered.map(x => <tr key={x.id}>{Object.entries(columns).map(([k, render]) => <td key={k}>{render(x)}</td>)}</tr>)}</tbody></table></div>}</>
}
export const dateColumn = { Data: (x: Item) => stamp(x.created_at) }
export const statusColumn = { Stato: (x: Item) => <Badge state={x.state} /> }
export function Details({ value, title = "Dettagli" }: { value: string; title?: string }) {
  if (!value) return null
  return <details><summary>{title}</summary><pre>{JSON.stringify(JSON.parse(value), null, 2)}</pre></details>
}
export function Field({ title, children }: { title: string; children: ReactNode }) {
  return <label className="field">{title}{children}</label>
}
export function fields(form: HTMLFormElement) { return Object.fromEntries(new FormData(form).entries()) as Record<string, string> }
export function BookingSelect({ value, change }: { value?: string; change?: (s: string) => void }) {
  const rows = useList("/pms/reservations")
  const guests = useList("/pms/guests")
  return <Field title="Prenotazione"><select name="reference" required value={value} onChange={e => change?.(e.target.value)}>
    {[...rows].sort((a, b) => a.reference.localeCompare(b.reference)).map(x => <option key={x.id} value={x.reference}>{x.reference} · {guests.find(g => g.id === x.guest_id)?.name}</option>)}
  </select></Field>
}
