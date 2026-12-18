"use client"
import { useState } from "react"
import { Bot, Send, ShieldCheck } from "lucide-react"
import { useSession, useList, useData, Button, Table, Details, dateColumn, statusColumn, Field, Badge, fields, BookingSelect, type Item } from "@/lib/client"
import { result } from "@/lib/format"
import type { TaskInput } from "@/lib/api"

export function Level({ item, path }: { item: Item; path: string }) {
  const { admin, run } = useSession()
  return <Field title="Autonomia"><select disabled={!admin} value={item.autonomy} onChange={e => run(path + "/" + item.id, { autonomy: Number(e.target.value) }, "PATCH")}>
    {["Osservazione", "Consiglio", "Assistita", "Autonoma", "Adattiva"].map((x, i) => <option value={i} key={x}>{i} · {x}</option>)}
  </select></Field>
}

export function Agents() {
  const rows = useList("/agents")
  const { admin, run } = useSession()
  return <div className="gridcards">{rows.map(x => <section className="panel stack" key={x.id}>
    <div className="between"><span className="tile"><Bot /></span><Badge state={!x.implemented ? "planned" : x.enabled ? "active" : "paused"} /></div>
    <div><h2>{x.name}</h2><p>{x.goal}</p></div>
    {!!x.implemented && <><small>{x.model} · {x.metrics.completed || 0} di {x.metrics.tasks} task completati</small>
      <details><summary>Competenze e permessi</summary><p>{x.instructions}</p><p>{x.skills.join(", ")}</p><p>{x.tools.join(" · ")}</p></details>
      <Level item={x} path="/agents" />
      {admin && <Button variant="outline" onClick={() => run("/agents/" + x.id, { enabled: !x.enabled }, "PATCH")}>{x.enabled ? "Disattiva" : "Attiva"}</Button>}</>}
  </section>)}</div>
}

function Inspect({ id }: { id: string }) {
  const { run, write, go } = useSession()
  const x = useData<Item & { steps: Item[]; calls: Item[]; execution: { checkpoint: string; stage: number } }>("/tasks/" + id, 2000).data
  const agents = useList("/agents")
  if (!x) return <div className="skeleton" />
  const cp = JSON.parse(x.execution.checkpoint)
  return <section className="panel stack">
    <div className="between"><h2>{x.request} · {x.reference}</h2><Badge state={x.state} /></div>
    <p>{agents.find(a => a.id === x.agent_id)?.name || "Master Agent"} · {cp.skill ? cp.skill + " v" + cp.version : "Classificazione"}</p>
    <progress max={11} value={x.execution.stage} />
    <div className="chips">{x.steps.map(s => <small key={s.id}>{s.name}</small>)}</div>
    {cp.routing === "approved_expression" && <div className="notice">Procedura selezionata tramite una frase appresa e approvata dall’hotel.</div>}
    {cp.plan && <div><h3>Piano operativo</h3><ol>{cp.plan.map((s: { tool: string; when: string }, i: number) => <li key={i}>{s.tool.replaceAll("_", " ")} {s.when !== "always" && " · " + s.when}</li>)}</ol></div>}
    {x.calls.map(s => <Details key={s.id} value={s.result} title={s.tool} />)}
    {x.result && <div className="notice"><b>Risultato</b> · {result(x.result)}</div>}
    {x.error && <p role="alert">{x.error}</p>}
    {write && x.error === "Nessuna competenza per la richiesta" &&
      <Button variant="outline" onClick={() => go("learning")}>Correggi in Apprendimento</Button>}
    {x.state === "pending_approval" && <Button onClick={() => go("approvals")}>Vai alle approvazioni</Button>}
    {write && ["queued", "running", "pending_approval"].includes(x.state) && x.execution.stage <= 6 && <Button variant="danger" onClick={() => confirm("Annullare il task?") && run("/tasks/" + id + "/cancel")}>Annulla task</Button>}
    {write && cp.intent === "late_checkout" && x.state === "completed" && <form className="actions" onSubmit={async e => {
      e.preventDefault()
      const v = fields(e.currentTarget)
      await run("/feedback", { task_id: id, rule: { free_until: Number(v.until), reason: v.reason } }, "POST", "Correzione salvata per il prossimo ciclo")
    }}><Field title="Gratuito per i fedeli fino alle"><input name="until" type="number" min={12} max={16} defaultValue={14} /></Field>
      <Field title="Motivazione"><input required name="reason" /></Field><Button variant="outline">Invia correzione</Button></form>}
  </section>
}

export function Tasks({ command = false }: { command?: boolean }) {
  const { write, busy, run } = useSession()
  const [id, setId] = useState("")
  const [text, setText] = useState("Late check-out")
  const tasks = useList("/tasks"), agents = useList("/agents")
  return <div className="stack">
    {command && write && <form className="panel stack" onSubmit={async e => {
      e.preventDefault()
      const f = fields(e.currentTarget)
      const data: TaskInput = {
        reference: f.reference, request: text, hour: Number(f.hour), token: crypto.randomUUID(),
        priority: Number(f.priority), body: f.body || text, room: f.room || null, departure: f.departure || null, agent_id: f.agent || null
      }
      const row = await run("/tasks", data, "POST", "Richiesta in coda")
      if (row) setId(row.id)
    }}>
      <h2>Assegna un’attività</h2>
      <div className="chips">{["Late check-out", "Modifica prenotazione", "Richiesta ospite", "Segnala guasto"].map(t =>
        <button type="button" className={text === t ? "selected" : ""} key={t} onClick={() => setText(t)}>{t}</button>)}</div>
      <textarea aria-label="Richiesta" required maxLength={500} value={text} onChange={e => setText(e.target.value)} placeholder="Descrivi l’attività…" />
      <div className="formgrid"><BookingSelect /><Field title="Ora di uscita"><input type="number" min="12" max="18" name="hour" defaultValue="14" /></Field>
        <Field title="Priorità"><select name="priority" defaultValue="1"><option value="0">Bassa</option><option value="1">Normale</option><option value="3">Alta</option></select></Field>
        <Field title="Nuova partenza"><input name="departure" type="date" /></Field><Field title="Nuova camera"><input name="room" placeholder="Es. 201" /></Field>
        <Field title="Agente"><select name="agent"><option value="">Automatico</option>{agents.filter(a => a.tools.length > 0 && a.enabled).map(a => <option key={a.id} value={a.id}>{a.name}</option>)}</select></Field></div>
      <div className="actions"><Field title="Dettagli operativi"><input name="body" placeholder="Es. Due asciugamani" /></Field><Button disabled={busy}><Send /> Esegui task</Button></div>
    </form>}
    {(id || command && tasks[0]) && <Inspect id={id || tasks[0].id} />}
    <section className="panel stack"><h2>Cronologia task</h2><Table rows={tasks} columns={{
      ...dateColumn, Richiesta: x => <button className="link" onClick={() => { setId(x.id); window.scrollTo(0, 0) }}>{x.request}</button>,
      Codice: x => x.reference, Priorità: x => x.priority, ...statusColumn, Risultato: x => x.error || result(x.result)
    }} /></section></div>
}

export function Approvals() {
  const approvals = useList("/approvals"), tasks = useList("/tasks"), versions = useList("/versions"), tests = useList("/evaluations")
  const { admin, run } = useSession()
  return <section className="panel stack"><h2><ShieldCheck /> Decisioni e storico</h2><Table rows={approvals} columns={{
    ...dateColumn, Oggetto: x => <><b>{x.reason}</b>{x.task_id ? <Details title="Parametri" value={((tasks.find(t => t.id === x.task_id)) as (Item & { context: string }) | undefined)?.context || ""} /> : <>
      <Details title="Procedura" value={versions.find(t => t.id === x.version_id)?.spec || ""} /><Details title="Valutazione" value={tests.find(t => t.version_id === x.version_id)?.report || ""} /></>}</>,
    ...statusColumn, Decisione: x => admin && x.state === "pending" ? <div className="actions">{[true, false].map(accept =>
      <Button key={String(accept)} variant={accept ? "default" : "outline"} onClick={() => confirm(accept ? "Autorizzare questa operazione?" : "Rifiutare questa operazione?") && run("/approvals/" + x.id, { accept })}>{accept ? "Approva" : "Rifiuta"}</Button>)}</div> : "—"
  }} /></section>
}
