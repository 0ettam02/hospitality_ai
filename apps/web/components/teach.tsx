"use client"
import { useState } from "react"
import { GraduationCap, Plus } from "lucide-react"
import { BookingSelect, Button, Details, Field, fields, useData, useList, useSession, type Item } from "@/lib/client"
import type { Procedure, RecordedStep } from "@/lib/api"
import { stamp } from "@/lib/format"
import { Comparison } from "./dashboard"

const conditions: Record<string, string> = {
  always: "Sempre", loyal: "Fidelizzato", standard: "Standard", available: "Disponibile", blocked: "Bloccata"
}
const captions: Record<string, string> = {
  get_reservation: "Identifica la prenotazione", check_room_availability: "Verifica la disponibilità",
  check_housekeeping_schedule: "Consulta le pulizie", calculate_late_checkout_fee: "Calcola il preventivo",
  create_guest_request: "Registra richiesta", create_housekeeping_task: "Pianifica pulizie",
  create_maintenance_ticket: "Apri intervento", draft_guest_message: "Prepara messaggio",
  send_simulated_guest_message: "Simula invio", update_reservation: "Modifica prenotazione",
  assign_room: "Assegna camera", check_in: "Check-in", check_out: "Check-out",
  search_reservation: "Cerca prenotazione", record_late_checkout: "Conferma uscita tardiva"
}

function Condition({ value }: { value?: string }) {
  return <Field title="Condizione"><select name="when" defaultValue={value || "always"}>
    {Object.entries(conditions).map(([id, title]) => <option value={id} key={id}>{title}</option>)}
  </select></Field>
}

function Recording({ lesson, agent, skill, spec, onClose, onFinish }: {
  lesson: Item; agent: Item; skill?: Item; spec?: Procedure; onClose: () => void; onFinish: () => void
}) {
  const { run, busy, admin } = useSession()
  const path = "/demonstrations/" + lesson.id
  const { data: steps } = useData<RecordedStep[]>(path + "/steps")
  const [tool, choose] = useState("")
  const late = skill?.intent === "late_checkout"
  const tools = late ? spec?.steps.map(s => s.tool) ?? [] : agent.tools.filter(
    t => t !== "create_reservation" && (admin || !["record_late_checkout", "send_simulated_guest_message"].includes(t))
  )
  if (!steps) return <div className="skeleton" />
  const action = late ? tools[steps.length] : tool || tools[0]
  const complete = late ? steps.length === tools.length && steps.length > 0 : steps.length > 0
  return <div className="split">
    <section className="panel stack">
      <div className="between">
        <h2>{lesson.goal}</h2><Button variant="ghost" onClick={onClose}>Salva ed esci</Button>
      </div>
      <p>{lesson.reference} · PMS simulato · {agent.name}</p>
      {late && <progress aria-label="Controlli registrati" max={tools.length} value={steps.length} />}
      {steps.map((step, index) => <div className="lesson-step" key={step.id}>
        <div className="log">{index + 1}. {captions[step.action.tool] || step.action.tool} · {conditions[step.action.when || "always"]}</div>
        <Details value={step.result} title="Risultato PMS" />
        <details><summary>Correggi annotazione</summary>
          <form className="stack" onSubmit={async e => {
            e.preventDefault()
            const f = fields(e.currentTarget)
            await run(path + "/steps/" + step.id, { when: f.when || "always", reason: f.reason }, "PATCH")
          }}>
            {!late && <Condition value={step.action.when} />}
            <Field title="Motivazione corretta"><input required name="reason" defaultValue={step.reason} /></Field>
            <Button disabled={busy} variant="outline">Salva senza ripetere l’azione</Button>
          </form>
        </details>
      </div>)}
      {action && <form className="stack" key={steps.length} onSubmit={async e => {
        e.preventDefault()
        const f = fields(e.currentTarget)
        const row = await run(path + "/steps", {
          action: { tool: action, when: f.when || "always", body: f.body || null },
          params: { reference: lesson.reference, hour: 14, room: f.room || null, departure: f.departure || null },
          reason: f.reason, token: crypto.randomUUID()
        })
        if (row) choose("")
      }}>
        <Field title="Azione PMS">
          <select disabled={late} value={action} onChange={e => choose(e.target.value)}>
            {tools.map(t => <option key={t} value={t}>{captions[t] || t}</option>)}
          </select>
        </Field>
        {!late && <>
          <Condition />
          <Field title="Istruzione per il PMS"><input name="body" /></Field>
          {["update_reservation", "assign_room"].includes(action) &&
            <div className="actions"><Field title="Camera"><input name="room" /></Field>
              <Field title="Partenza"><input name="departure" type="date" /></Field></div>}
        </>}
        <Field title="Motivazione"><input required name="reason" defaultValue={late ? captions[action] : ""} /></Field>
        <Button disabled={busy} variant="outline"><Plus /> Esegui e registra</Button>
      </form>}
    </section>
    <form className="panel stack" onSubmit={async e => {
      e.preventDefault()
      const f = fields(e.currentTarget)
      const row = await run(path + "/finish", {
        trigger: f.trigger, exception: f.exception,
        rule: late ? { free_until: Number(f.until), reason: f.reason } : null
      })
      if (row) onFinish()
    }}>
      <h2>Regola operativa</h2>
      <Field title="Frase di attivazione"><input name="trigger" required defaultValue={spec?.trigger || lesson.goal} readOnly={late} /></Field>
      {late && <>
        <Field title="Gratuito per i fidelizzati fino alle"><input required name="until" type="number" defaultValue="14" min="12" max="16" /></Field>
        <Field title="Motivazione della correzione"><input required name="reason" defaultValue="Vantaggio fedeltà" /></Field>
      </>}
      <Field title="Eccezione"><input required name="exception" defaultValue="Interrompi in caso di conflitto" readOnly={late} /></Field>
      <p>{late ? "Registra le quattro verifiche in ordine. Il calcolo usa la versione attiva prima della correzione." :
        "Il codice della prenotazione e le date saranno quelli del prossimo task. Il testo dell’azione resterà nella procedura."}</p>
      <Button disabled={busy || !complete}>Concludi e valuta</Button>
      <Button type="button" disabled={busy} variant="ghost" onClick={async () => {
        if (confirm("Annullare la dimostrazione? Le operazioni PMS già eseguite resteranno registrate.")) {
          if (await run(path + "/cancel")) onClose()
        }
      }}>Annulla dimostrazione</Button>
    </form>
  </div>
}

export function Teach() {
  const { write, run, busy, go } = useSession()
  const agents = useList("/agents"), skills = useList("/skills"), versions = useList("/versions")
  const open = useList(write ? "/demonstrations/open" : "")
  const [department, setDepartment] = useState("reception")
  const [target, setTarget] = useState("late_checkout")
  const [lesson, start] = useState<Item>()
  const [done, finish] = useState(false)
  const agent = agents.find(a => lesson ? a.id === lesson.agent_id : a.code === department)
  const skill = skills.find(s => lesson ? s.id === lesson.skill_id : s.intent === target)
  const version = versions.find(v => v.skill_id === skill?.id && v.state === "active")
  const spec = version ? JSON.parse(version.spec) as Procedure : undefined
  if (!write) return <p>Accesso in sola lettura</p>
  return <div className="stack">
    <div className="steps">{["Obiettivo", "Dimostrazione", "Validazione"].map((s, i) =>
      <span key={s} className={i === (done ? 2 : lesson ? 1 : 0) ? "current" : ""}>{i + 1} · {s}</span>)}</div>
    {!lesson ? <>
      {open.length > 0 && <section className="panel stack">
        <h2>Dimostrazioni in corso</h2>
        {open.map(item => <div key={item.id} className="between">
          <div><b>{item.goal}</b><small>{item.reference} · {stamp(item.created_at)}</small></div>
          <Button variant="outline" onClick={() => start(item)}>Riprendi</Button>
        </div>)}
      </section>}
      <form className="panel stack" onSubmit={async e => {
        e.preventDefault()
        const f = fields(e.currentTarget)
        const row = await run("/demonstrations", { goal: f.goal, department, skill_id: skill?.id, reference: f.reference })
        if (row) start(row)
      }}>
        <h2><GraduationCap /> Cosa vuoi insegnare?</h2>
        <div className="formgrid">
          <Field title="Reparto"><select value={department} onChange={e => { setDepartment(e.target.value); setTarget("") }}>
            {agents.filter(a => a.tools.length && a.enabled).map(a => <option key={a.id} value={a.code}>{a.name}</option>)}
          </select></Field>
          <Field title="Competenza"><select value={target} onChange={e => setTarget(e.target.value)}>
            <option value="">Nuova procedura</option>
            {skills.filter(s => s.agent_id === agent?.id).map(s => <option key={s.id} value={s.intent}>{s.name}</option>)}
          </select></Field>
          <BookingSelect />
        </div>
        <Field title="Obiettivo"><input key={target} name="goal" defaultValue={target === "late_checkout" ?
          "Late check-out gratuito per ospiti fidelizzati" : skill?.name} required placeholder="Es. Preparare un kit di benvenuto" /></Field>
        <p>Le azioni confermate vengono eseguite nel PMS simulato. Puoi riprendere la registrazione in seguito.</p>
        <Button disabled={busy || !agent?.enabled || Boolean(target && !version)}>Avvia dimostrazione</Button>
      </form>
    </> : done ? <section className="panel stack">
      <h2>Dimostrazione acquisita</h2><p>Il worker genera e valuta la versione. Controlla i risultati prima della pubblicazione.</p>
      <Comparison /><div className="actions"><Button onClick={() => go("skills")}>Vedi competenze</Button>
        <Button variant="outline" onClick={() => go("approvals")}>Apri approvazioni</Button></div>
    </section> : agent && (!lesson.skill_id || spec) ?
      <Recording lesson={lesson} agent={agent} skill={skill} spec={spec} onClose={() => start(undefined)} onFinish={() => finish(true)} />
      : <div className="skeleton" />}
  </div>
}
