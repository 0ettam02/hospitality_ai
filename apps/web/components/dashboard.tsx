"use client"
import { useState } from "react"
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts"
import { Bot, CheckCheck, Layers3, ArrowUpRight, GraduationCap, Clock3, ArrowRight, Activity, ShieldCheck } from "lucide-react"
import { useSession, useData, useList, Badge, Button, Empty, type Item } from "@/lib/client"
import type { Analytics } from "@/lib/api"
import { pct, stamp, result } from "@/lib/format"

export function Comparison() {
  const evaluations = useList("/evaluations"), versions = useList("/versions"), skills = useList("/skills")
  const { go } = useSession()
  return <section className="panel"><div className="between"><h2>Evoluzione competenze</h2><Button variant="ghost" onClick={() => go("learning")} aria-label="Apri apprendimento"><ArrowUpRight /></Button></div>
    {evaluations.length ? evaluations.slice(0, 4).map(e => {
      const v = versions.find(x => x.id === e.version_id)
      return <div className="comparison" key={e.id}>
        <div className="between"><b>{skills.find(x => x.id === v?.skill_id)?.name}</b><small>{stamp(e.created_at)}</small></div>
        {e.previous != null && <div className="meter">v{v?.baseline}<progress value={e.previous} max={1} />{pct(e.previous)}</div>}
        <div className="meter current">v{v?.version}<progress value={e.score} max={1} />{pct(e.score)}</div></div>
    }) : <div className="lesson"><GraduationCap /><h3>Insegna una procedura</h3><p>Registra un esempio nel PMS e confronta i risultati delle versioni.</p><Button variant="outline" onClick={() => go("teach")}>Apri Teach Mode <ArrowRight /></Button></div>}
  </section>
}

export function Dashboard() {
  const { go, hotel } = useSession()
  const [days, setDays] = useState("7")
  const stats = useData<Analytics>("/analytics?days=" + days)
  const recent = useList("/tasks?limit=6")
  const a = stats.data
  if (!a) return <div className="skeleton" />
  const s = a.states
  const queue = (s.running || 0) + (s.queued || 0)
  const cards = [
    { label: "Agenti attivi", value: a.active_agents, icon: Bot, page: "agents" },
    { label: "Task completati", value: s.completed || 0, icon: CheckCheck, page: "tasks" },
    { label: "Competenze attive", value: a.skills, icon: Layers3, page: "skills" },
    { label: "Cicli di apprendimento", value: a.cycles, icon: GraduationCap, page: "learning" }
  ]
  return <div className="stack">
    <div className="cards">{cards.map(({ label, value, icon: Icon, page }) => <button key={page} className="panel stat" onClick={() => go(page)}>
      <span className="tile"><Icon /></span><ArrowUpRight className="corner" /><strong>{value}</strong><span>{label}</span>
    </button>)}</div>
    <div className="split">
      <section className="panel"><div className="between"><h2>Andamento dei task</h2>
        <select aria-label="Periodo" value={days} onChange={e => setDays(e.target.value)}>{[7, 14, 30].map(n => <option value={n} key={n}>Ultimi {n} giorni</option>)}</select></div>
        <div className="legend"><span>Completati</span><span>Falliti</span></div>
        <div className="chart"><ResponsiveContainer width="100%" height="100%"><AreaChart data={a.trend} margin={{ top: 8, left: -24, right: 14 }}>
          <defs><linearGradient id="wash" x1="0" x2="0" y1="0" y2="1"><stop offset="0%" stopColor="#6556e8" stopOpacity=".25" /><stop offset="100%" stopColor="#6556e8" stopOpacity=".01" /></linearGradient></defs>
          <CartesianGrid vertical={false} stroke="var(--line)" strokeDasharray="4 4" />
          <XAxis dataKey="day" axisLine={false} tickLine={false} tickMargin={10} tickFormatter={(s: string) => s.slice(8) + "/" + s.slice(5, 7)} minTickGap={20} />
          <YAxis allowDecimals={false} axisLine={false} tickLine={false} domain={[0, (n: number) => Math.max(4, n)]} />
          <Tooltip contentStyle={{ background: "var(--panel)", borderRadius: 12, borderColor: "var(--line)" }} />
          <Area name="Completati" dataKey="completed" stroke="#7665ef" strokeWidth={3} fill="url(#wash)" type="monotone" />
          <Area name="Falliti" dataKey="failed" stroke="#ef916c" fill="none" type="monotone" strokeWidth={2} />
        </AreaChart></ResponsiveContainer></div></section>
      <section className="panel health"><h2>Stato operativo</h2><div className="score"><div className="ring" style={{ background: "conic-gradient(var(--brand) " + ((a.success ?? 0) * 360) + "deg,var(--line) 0deg)" }}><Activity /></div>
        <div><strong>{pct(a.success)}</strong><p>Tasso di successo</p></div></div>
        <div className="between"><span><Clock3 /> In corso o in coda</span><b>{queue}</b></div>
        <div className="between"><span><ShieldCheck /> Task da approvare</span><b>{s.pending_approval || 0}</b></div>
        <div className="between"><span><Activity /> Task falliti</span><b>{s.failed || 0}</b></div>
        <Button variant="outline" onClick={() => go("approvals")}>Approvazioni ({a.pending}) <ArrowRight /></Button></section>
    </div>
    <div className="split"><section className="panel"><div className="between"><h2>Attività recenti</h2><Button variant="ghost" onClick={() => go("tasks")}>Vedi tutte <ArrowUpRight /></Button></div>
      {recent.length ? recent.map((x: Item) => <div className="feed" key={x.id}><span className="tile"><Bot /></span><div><b>{x.request}</b><small>{x.reference} · {stamp(x.created_at)} {x.result && " · " + result(x.result)}</small></div><Badge state={x.state} /></div>) : <Empty>Nessun task per {hotel.name}</Empty>}
    </section><Comparison /></div>
  </div>
}
