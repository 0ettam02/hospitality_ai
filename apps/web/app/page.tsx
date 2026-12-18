"use client"
import { useEffect, useState } from "react"
import { QueryClient, QueryClientProvider, QueryCache, useQuery, useQueryClient } from "@tanstack/react-query"
import {
  LayoutDashboard, SquareTerminal, Bot, GraduationCap, Layers3, BrainCircuit, Database, ClipboardList, ShieldCheck,
  BedDouble, Blocks, ScrollText, Settings2, PanelLeft, Building2, Moon, Sun, LogOut, Plus, Bell, ChevronRight, CheckCircle2, X
} from "lucide-react"
import type { Identity, Hotel, Analytics, Readiness } from "@/lib/api"
import { api, Context, Button, type Session, type Item } from "@/lib/client"
import { label } from "@/lib/format"
import { Login, Brand } from "@/components/login"
import { Dashboard } from "@/components/dashboard"
import { Agents, Tasks, Approvals } from "@/components/operations"
import { Teach } from "@/components/teach"
import { Learning, Skills } from "@/components/learning"
import { Settings, Memory, PMS, Records } from "@/components/hotel"

const pages = [
  ["home", "Panoramica", LayoutDashboard, Dashboard, "Operatività"],
  ["command", "AI Command Center", SquareTerminal, () => <Tasks command />],
  ["tasks", "Task", ClipboardList, Tasks],
  ["approvals", "Approvazioni", ShieldCheck, Approvals],
  ["pms", "Hotel PMS", BedDouble, PMS],
  ["agents", "Agenti", Bot, Agents, "Intelligenza"],
  ["teach", "Teach Mode", GraduationCap, Teach],
  ["skills", "Competenze", Layers3, Skills],
  ["learning", "Apprendimento", BrainCircuit, Learning],
  ["memory", "Memoria", Database, Memory],
  ["integrations", "Integrazioni", Blocks, Records, "Sistema"],
  ["audit", "Registro attività", ScrollText, () => <Records audit />],
  ["settings", "Impostazioni", Settings2, Settings],
] as const
function Console() {
  const query = useQueryClient()
  const [selected, select] = useState(""), [page, setPage] = useState("home"), [dark, theme] = useState(false), [menu, toggle] = useState(false)
  const [busy, working] = useState(false), [toast, say] = useState("")
  const me = useQuery({ queryKey: ["me"], queryFn: () => api<Identity>("/auth/me"), retry: false, staleTime: Infinity })
  const user = me.data
  const hotels = useQuery({ queryKey: ["hotels"], queryFn: () => api<Hotel[]>("/hotels"), enabled: !!user })
  const hotel = hotels.data?.find(h => h.id === selected) || hotels.data?.[0]
  const status = useQuery({ queryKey: ["ready"], queryFn: () => api<Readiness>("/ready"), enabled: !!user, refetchInterval: 15000 })
  const ready = status.isError ? undefined : status.data
  const analytics = useQuery({ queryKey: [hotel?.id, "/analytics"], queryFn: () => api<Analytics>("/analytics", hotel!.id), enabled: !!hotel, refetchInterval: 5000 }).data
  useEffect(() => {
    const reset = () => { query.clear(); window.location.reload() }
    const report = (e: Event) => say((e as CustomEvent<string>).detail)
    const hash = () => setPage(location.hash.slice(1) || "home")
    const initial = window.requestAnimationFrame(() => { hash(); theme(localStorage.getItem("theme") === "dark") })
    window.addEventListener("hashchange", hash)
    window.addEventListener("expired", reset)
    window.addEventListener("query-error", report)
    return () => { window.cancelAnimationFrame(initial); window.removeEventListener("hashchange", hash); window.removeEventListener("expired", reset); window.removeEventListener("query-error", report) }
  }, [query])
  useEffect(() => { if (toast) { const t = setTimeout(() => say(""), 4500); return () => clearTimeout(t) } }, [toast])
  if (me.isPending) return <div className="skeleton" />
  if (!user) return <Login onLogin={u => query.setQueryData(["me"], u)} />
  if (!hotel) return <div className="empty">{hotels.isPending ? "Caricamento…" : "Nessun hotel accessibile"}<Button onClick={() => hotels.refetch()}>Riprova</Button></div>
  const [activeKey, activeTitle, , ActivePage] = pages.find(p => p[0] === page) || pages[0]
  const go = (next: string) => {
    const hash = "#" + next
    if (window.location.hash !== hash) window.history.pushState(null, "", hash)
    setPage(next)
    toggle(false)
    window.scrollTo(0, 0)
  }
  const run: Session["run"] = async (path, body = {}, method = "POST", message = "Operazione completata") => {
    working(true)
    try {
      const data = await api<Item>(path, hotel.id, user.csrf, method, body)
      if (path === "/auth/logout") { query.clear(); location.replace("/"); return }
      await query.invalidateQueries({ predicate: q => q.queryKey[0] === hotel.id || q.queryKey[0] === "hotels" })
      say(message); return data
    } catch (e) { say((e as Error).message) } finally { working(false) }
  }
  const admin = hotel.role.endsWith("admin"), write = hotel.role !== "viewer"
  return <Context.Provider value={{ user, hotel, admin, write, go, run, busy }}>
    <div className={"shell " + (dark ? "dark " : "") + (menu ? "open" : "")}>
      {menu && <button className="shade" aria-label="Chiudi menu" onClick={() => toggle(false)} />}
      <aside className="sidebar"><Brand /><nav>{pages.map(([key, title, Icon, , group]) => <div key={key}>
        {group && <div className="eyebrow">{group}</div>}
        <button aria-current={page === key ? "page" : undefined} onClick={() => go(key)}><Icon />{title}{key === "approvals" && !!analytics?.pending && <em>{analytics.pending}</em>}</button>
      </div>)}</nav>
        <footer><span className="avatar">{user.email.slice(0, 2).toUpperCase()}</span><div><b>{user.email}</b><small>{label(hotel.role)}</small></div>
          <Button variant="ghost" aria-label="Esci" onClick={() => run("/auth/logout")}><LogOut /></Button></footer></aside>
      <div className="workspace"><header><button aria-label="Menu" className="menu" onClick={() => toggle(!menu)}><PanelLeft /></button>
        <Building2 /><select aria-label="Hotel" value={hotel.id} onChange={e => { select(e.target.value); go("home") }}>{hotels.data?.map(h => <option key={h.id} value={h.id}>{h.name}</option>)}</select>
        <div className="spacer" /><span className={"provider " + (!ready?.available ? "offline" : "")}>{ready?.provider === "demo" ? "Demo · IA simulata" : ready?.available ? "IA locale online" : "IA non disponibile"}</span>
        <Button variant="ghost" aria-label="Cambia tema" onClick={() => { localStorage.setItem("theme", dark ? "light" : "dark"); theme(!dark) }}>{dark ? <Sun /> : <Moon />}</Button>
        <Button variant="ghost" aria-label="Notifiche" onClick={() => go("approvals")}><Bell />{!!analytics?.pending && <i />}</Button>
      </header>
        <main key={hotel.id + activeKey}><div className="between heading"><div><small>Console <ChevronRight />{activeTitle}</small>
          <h1>{page === "home" ? "Panoramica operativa" : activeTitle}</h1></div>
          {page !== "command" && write && <Button onClick={() => go("command")}><Plus />Nuovo task</Button>}</div>
          {status.isError ? <p className="notice" role="alert">Stato del sistema non raggiungibile. Verifica il servizio API.</p>
            : ready && !ready.ready && <p className="notice" role="alert">
              {!ready.database && "Verifica migrazioni e configurazione del database. "}
              {!ready.worker && "Worker non attivo. I task e le valutazioni restano in coda. "}
              {!ready.available && "Modello non raggiungibile. Controlla il server locale e il nome del modello."}
            </p>}
          <ActivePage /></main></div>
      {toast && <div role="status" className="toast"><CheckCircle2 />{toast}<button aria-label="Chiudi" onClick={() => say("")}><X /></button></div>}</div>
  </Context.Provider>
}
export default function Home() {
  const [client] = useState(() => new QueryClient({
    defaultOptions: { queries: { retry: false, refetchOnWindowFocus: false } }, queryCache: new QueryCache({
      onError: (e, q) => { if (q.queryKey[0] !== "me" && typeof window !== "undefined") window.dispatchEvent(new CustomEvent("query-error", { detail: e.message })) }
    })
  }))
  return <QueryClientProvider client={client}><Console /></QueryClientProvider>
}
