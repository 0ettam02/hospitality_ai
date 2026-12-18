"use client"
import { useState } from "react"
import { Play, Pause, Square, Plus } from "lucide-react"
import { useSession, useList, useData, Button, Table, Details, dateColumn, statusColumn, Field, Badge, type Item } from "@/lib/client"
import type { Procedure } from "@/lib/api"
import { Assessment } from "./assessment"
import { MissingIntents } from "./missing-intents"
import { label, stamp } from "@/lib/format"
import { Comparison } from "./dashboard"
import { Level } from "./operations"

export function Skills() {
  const { write, admin, run, go } = useSession()
  const skills = useList("/skills"), versions = useList("/versions"), tests = useList("/evaluations")
  const [id, select] = useState("")
  const skill = skills.find(s => s.id === id) || skills.find(s => s.intent === "late_checkout") || skills[0]
  return <div className="stack"><div className="actions"><Field title="Competenza"><select value={skill?.id || ""} onChange={e => select(e.target.value)}>{skills.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}</select></Field>
    {skill && <Level item={skill} path="/skills" />}{write && <Button onClick={() => go("teach")}><Plus /> Insegna procedura</Button>}</div>
    {versions.filter(v => v.skill_id === skill?.id).map(v => {
      const spec: Procedure = JSON.parse(v.spec), test = tests.find(t => t.version_id === v.id)
      const path = "/skills/" + skill.id + "/"
      return <section key={v.id} className="panel stack">
        <div className="between"><h2>{skill.name} · v{v.version}</h2><Badge state={v.state} /></div>
        <small>{stamp(v.created_at)} · Rischio {label(spec.risk || "")} · {spec.trigger}</small>
        <div className="chips">{spec.steps.map((s, i) => <small key={i}>{i + 1} · {s.tool} {s.when !== "always" && s.when}</small>)}</div>
        {spec.rule && <p>Fidelizzati senza supplemento fino alle {spec.rule.free_until} · {spec.rule.reason}</p>}
        {!!spec.expressions?.length && <div>
          <h3>Frasi apprese in questo hotel</h3>
          <div className="chips">{spec.expressions.map(phrase => <small key={phrase}>{phrase}</small>)}</div>
        </div>}
        {test && <Assessment evaluation={test} />}
        {write && <details><summary>Modifica come nuova versione</summary><form className="stack" onSubmit={e => {
          e.preventDefault()
          const input = e.currentTarget.querySelector("textarea")!
          try { const parsed = JSON.parse(input.value); run(path + "versions", parsed) }
          catch { input.setCustomValidity("JSON non valido"); input.reportValidity() }
        }}><textarea aria-label="Procedura JSON" rows={12} defaultValue={JSON.stringify(spec, null, 2)} onChange={e => e.target.setCustomValidity("")} /><Button>Salva bozza</Button></form></details>}
        {write && ["draft", "candidate"].includes(v.state) && <Button onClick={() => run(path + "evaluate", { version_id: v.id })}>Esegui test</Button>}
        {admin && v.state === "pending_approval" && <Button onClick={() => confirm("Attivare la versione valutata?") && run(path + "activate", { version_id: v.id })}>Approva e attiva</Button>}
        {admin && v.state === "deprecated" && <Button variant="outline" onClick={() => confirm("Ripristinare la versione precedente?") && run(path + "rollback", { version_id: v.id })}>Ripristina v{v.version}</Button>}
      </section>
    })}</div>
}

export function Learning() {
  const { admin, write, run } = useSession()
  const settings = useData<Item>("/settings").data
  const data = useData<{ errors: Record<string, number>; pending: number }>("/learning").data
  const cycles = useList("/learning/cycles"), feedback = useList("/feedback"), experiences = useList("/experiences"), runs = useList("/learning/runs"), jobs = useList("/jobs")
  return <div className="stack"><section className="panel stack">
    <div className="between"><h2>Apprendimento procedurale</h2><Badge state={settings?.learning || "…"} /></div>
    <div className="actions">{write && <Button disabled={!settings || settings.learning !== "running"} onClick={() => run("/learning/cycles")}><Play /> Avvia ciclo</Button>}
      {admin && <><Button variant="outline" onClick={() => run("/learning", { state: settings?.learning === "paused" || settings?.learning === "stopped" ? "running" : "paused" }, "PATCH")}><Pause />{settings?.learning === "running" ? "Pausa" : "Riprendi"}</Button>
        <Button variant="outline" onClick={() => confirm("Interrompere i cicli in coda?") && run("/learning", { state: "stopped" }, "PATCH")}><Square /> Interrompi</Button>
        {settings?.gepa_available && <Button variant="outline" onClick={() => run("/learning/optimize?method=gepa")}>Ottimizza con GEPA</Button>}
        {settings && settings.provider !== "demo" && !settings.gepa_available && <small>GEPA non installato · Ottimizzazione deterministica disponibile</small>}</>}</div>
    <p>{data?.pending ?? 0} correzioni in attesa · Errori ricorrenti {Object.entries(data?.errors || {}).map(([k, v]) => k + " (" + v + ")").join(", ") || "—"}</p>
  </section><MissingIntents /><div className="split"><section className="panel stack"><h2>Cicli</h2><Table rows={cycles} columns={{ ...dateColumn, ...statusColumn, Analisi: x => <Details value={x.report} /> }} /></section><Comparison /></div>
    <section className="panel stack"><h2>Esperienze</h2><Table rows={experiences} columns={{ ...dateColumn, Esito: x => <Badge state={x.outcome} />, Piano: x => <Details value={x.details} /> }} /></section>
    <section className="panel stack"><h2>Correzioni degli operatori</h2><Table rows={feedback} columns={{ ...dateColumn, Regola: x => <Details value={x.correction} /> }} /></section>
    <section className="panel stack"><h2>Esperimenti</h2><Table rows={runs} columns={{ ...dateColumn, Metodo: x => x.method, Valori: x => <Details value={x.report} /> }} /></section>
    <section className="panel stack"><h2>Coda di lavoro</h2><Table rows={jobs} columns={{ ...dateColumn, Tipo: x => x.kind, ...statusColumn, Errore: x => x.error }} /></section></div>
}
