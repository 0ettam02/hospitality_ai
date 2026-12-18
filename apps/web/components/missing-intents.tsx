"use client"
import type { IntentFeedback, MissingIntent } from "@/lib/api"
import { Button, Field, fields, useData, useList, useSession } from "@/lib/client"
import { stamp } from "@/lib/format"

export function MissingIntents() {
  const { run, busy, write, go } = useSession()
  const { data } = useData<MissingIntent[]>("/learning/missing")
  const skills = useList("/skills")
  const versions = useList("/versions")
  if (!data?.length) return null
  return <section className="panel stack">
    <div>
      <h2>Richieste non riconosciute</h2>
      <p>Associa una frase a una procedura attiva. Il prossimo ciclo proverà anche varianti e richieste negate.
        Per utilizzare la frase servirà una decisione dell’amministratore.</p>
    </div>
    {data.map(item => <article className="unmatched" key={item.task_id}>
      <div className="between">
        <h3>“{item.phrase}”</h3>
        <small>{item.occurrences} {item.occurrences === 1 ? "segnalazione" : "segnalazioni"} · {stamp(item.last_seen)}</small>
      </div>
      {item.pending ? <p>Correzione in attesa di elaborazione o approvazione</p> :
        write && <form className="actions" onSubmit={async e => {
          e.preventDefault()
          const f = fields(e.currentTarget)
          const data: IntentFeedback = { task_id: item.task_id, skill_id: f.skill_id, reason: f.reason }
          await run("/feedback/intent", data, "POST", "Correzione registrata. Avvia un ciclo per valutarla.")
        }}>
          <Field title="Procedura corretta">
            <select required name="skill_id" defaultValue="">
              <option value="" disabled>Scegli una competenza</option>
              {skills.filter(skill => versions.some(v => v.skill_id === skill.id && v.state === "active"))
                .map(skill => <option key={skill.id} value={skill.id}>{skill.name}</option>)}
            </select>
          </Field>
          <Field title="Motivazione"><input required name="reason" maxLength={500} placeholder="Perché questa procedura?" /></Field>
          <Button disabled={busy}>Associa frase</Button>
        </form>}
    </article>)}
    {write && <div><Button variant="outline" onClick={() => go("teach")}>Insegna una nuova procedura</Button></div>}
  </section>
}
