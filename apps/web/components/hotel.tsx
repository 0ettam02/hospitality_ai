"use client"
import { useState } from "react"
import { useSession, useList, useData, Button, Table, Details, dateColumn, statusColumn, Field, Badge, fields, BookingSelect, type Item } from "@/lib/client"
import { label } from "@/lib/format"

const tabs: Record<string, string> = { reservations: "Prenotazioni", rooms: "Camere", guests: "Ospiti", requests: "Richieste", housekeeping: "Pulizie", maintenance: "Manutenzione", messages: "Messaggi" }
const tools: Record<string, string> = { create_reservation: "Nuova prenotazione", update_reservation: "Modifica prenotazione", check_in: "Check-in", check_out: "Check-out", update_room_status: "Stato camera", create_guest_request: "Nuova richiesta", create_housekeeping_task: "Pianifica pulizie", create_maintenance_ticket: "Segnala guasto", draft_guest_message: "Bozza messaggio", send_simulated_guest_message: "Simula invio", record_late_checkout: "Conferma uscita tardiva" }
export function PMS() {
  const { write, admin, run, busy } = useSession()
  const [tab, setTab] = useState("reservations"), [tool, choose] = useState("create_reservation")
  const [dates, filter] = useState(""), [response, show] = useState("")
  const rooms = useList("/pms/rooms"), guests = useList("/pms/guests"), types = useList("/pms/room-types")
  const data = useList(dates && tab === "rooms" ? "/pms/availability?" + dates : "/pms/" + tab)
  const create = tool === "create_reservation", editing = tool === "update_reservation", status = tool === "update_room_status"
  const roomName = (x: Item) => rooms.find(r => r.id === x.room_id)?.number
  return <div className="stack">
    <div className="chips">{Object.entries(tabs).map(([k, v]) => <button key={k} className={k === tab ? "selected" : ""} onClick={() => setTab(k)}>{v}</button>)}</div>
    <section className="panel stack"><div className="between"><h2>{tabs[tab]}</h2><Badge state="simulated" /></div>
      {tab === "rooms" && <form className="actions" onSubmit={e => { e.preventDefault(); filter(new URLSearchParams(fields(e.currentTarget)).toString()) }}>
        <Field title="Arrivo"><input type="date" name="arrival" required /></Field><Field title="Partenza"><input type="date" name="departure" required /></Field>
        <Button>Disponibilità</Button><Button type="button" variant="outline" onClick={() => filter("")}>Tutte</Button></form>}
      {tab === "guests" && write && <form className="actions" onSubmit={e => { e.preventDefault(); const f = fields(e.currentTarget); run("/pms/guests", { name: f.name, loyal: !!f.loyal }) }}>
        <Field title="Nome fittizio"><input required name="name" /></Field><label><input type="checkbox" name="loyal" /> Fidelizzato</label><Button>Aggiungi ospite</Button></form>}
      {tab === "reservations" ? <Table rows={data} columns={{ Codice: x => <b>{x.reference}</b>, Ospite: x => guests.find(g => g.id === x.guest_id)?.name, Camera: roomName, Arrivo: x => x.arrival, Partenza: x => x.departure + (x.late_hour ? " · " + x.late_hour + ":00" : ""), ...statusColumn }} /> :
        tab === "rooms" ? <Table rows={data} columns={{ Camera: x => x.number, Tipologia: x => types.find(t => t.id === x.type_id)?.name, Tariffa: x => types.find(t => t.id === x.type_id)?.rate + " €", ...statusColumn }} /> :
          tab === "guests" ? <Table rows={data} columns={{ Nome: x => x.name, Programma: x => x.loyal ? "Fidelizzato" : "Standard" }} /> :
            <Table rows={data} columns={{ ...dateColumn, Camera: roomName, Dettaglio: x => x.body, ...statusColumn, Azioni: x => write && x.state === "open" && <Button variant="outline" onClick={() => run("/pms/" + tab + "/" + x.id + "/close")}>Chiudi</Button> }} />}
    </section>
    {write && <form className="panel stack" onSubmit={async e => {
      e.preventDefault()
      const f = fields(e.currentTarget)
      const params = Object.fromEntries(Object.entries(f).filter(([, v]) => v))
      const row = await run("/pms/actions", { tool, params: { reference: "ROOM", ...params }, token: crypto.randomUUID() })
      if (row) show(row.result)
    }}><h2>Operazioni PMS</h2><div className="formgrid"><Field title="Operazione"><select value={tool} onChange={e => { choose(e.target.value); show("") }}>
      {Object.entries(tools).filter(([k]) => admin || !["record_late_checkout", "send_simulated_guest_message"].includes(k)).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></Field>
        {create ? <><Field title="Codice univoco"><input pattern="[A-Z0-9-]{2,18}" name="reference" required /></Field>
          <Field title="Ospite"><select name="guest_id">{guests.map(g => <option key={g.id} value={g.id}>{g.name}</option>)}</select></Field></> : !status && <BookingSelect />}
        {(create || editing || status) && <Field title="Camera"><select name="room" required={!editing}>{editing && <option value="">Invariata</option>}{rooms.map(r => <option key={r.id}>{r.number}</option>)}</select></Field>}
        {(create || editing) && <><Field title="Arrivo"><input type="date" name="arrival" required={create} /></Field><Field title="Partenza"><input type="date" name="departure" required={create} /></Field></>}
        {status && <Field title="Stato"><select name="status">{["ready", "cleaning", "blocked"].map(s => <option key={s} value={s}>{label(s)}</option>)}</select></Field>}
        {tool === "record_late_checkout" && <Field title="Ora"><input name="hour" type="number" defaultValue="14" min="12" max="18" /></Field>}
        {tool === "create_housekeeping_task" && <Field title="Data"><input name="arrival" type="date" /></Field>}
        {!create && !editing && !status && !tool.startsWith("check_") && tool !== "record_late_checkout" && <Field title="Dettaglio"><input name="body" required /></Field>}
      </div><Button disabled={busy}>Conferma operazione</Button><Details value={response} title="Risultato operazione" /></form>}
  </div>
}

export function Memory() {
  const [term, search] = useState("")
  const data = useList("/memories?" + term)
  const { admin, write, run } = useSession()
  return <section className="panel stack"><h2>Memoria della struttura</h2>
    <form className="actions" onSubmit={e => { e.preventDefault(); const f = fields(e.currentTarget); search(new URLSearchParams(Object.entries(f).filter(([, v]) => v)).toString()) }}>
      <Field title="Cerca"><input name="q" placeholder="Parola o prenotazione" /></Field>
      <Field title="Tipo"><select name="kind"><option value="">Tutte</option>{["semantic", "procedural", "episodic"].map(k => <option key={k} value={k}>{label(k)}</option>)}</select></Field>
      <label><input type="checkbox" name="semantic" value="true" /> Embedding locale</label><Button>Cerca</Button></form>
    {write && <form className="actions" onSubmit={e => { e.preventDefault(); run("/memories", fields(e.currentTarget)) }}><Field title="Nuova conoscenza"><input required name="body" /></Field><Button variant="outline">Memorizza</Button></form>}
    <Table rows={data} search={false} columns={{
      ...dateColumn, Tipo: x => label(x.kind), Contenuto: x => <span title={x.source}>{x.body}</span>,
      Azioni: x => admin && <div className="actions">{x.kind === "semantic" && <Button variant="ghost" onClick={() => { const body = prompt("Nuovo contenuto", x.body); if (body) run("/memories/" + x.id, { body }, "PATCH") }}>Modifica</Button>}
        <Button variant="ghost" onClick={() => confirm("Eliminare la memoria?") && run("/memories/" + x.id, {}, "DELETE")}>Elimina</Button></div>
    }} /></section>
}

export function Settings() {
  const { hotel, admin, user, run } = useSession()
  const s = useData<Item>("/settings").data, users = useList(admin ? "/users" : "")
  const roles = ["hotel_admin", "operator", "viewer"].map(k => <option key={k} value={k}>{label(k)}</option>)
  if (!s) return <div className="skeleton" />
  return <div className="stack"><section className="panel stack"><h2>Configurazione hotel</h2>
    <p>Provider {s.provider} · {s.model} · Configurazione di inferenza nel file .env</p>
    {admin && <><form className="actions" onSubmit={e => { e.preventDefault(); const f = fields(e.currentTarget); if (confirm("Aggiornare le condizioni dell’hotel?")) run("/settings", { name: f.name, fee: Number(f.fee), assisted: !!f.assisted }, "PATCH") }}>
      <Field title="Nome hotel"><input required name="name" defaultValue={hotel.name} /></Field><Field title="Preventivo late check-out (€)"><input type="number" name="fee" min="1" max="500" required defaultValue={s.fee} /></Field>
      <label><input type="checkbox" name="assisted" defaultChecked={!!s.assisted} /> Approva ogni azione</label><Button>Salva</Button></form>
      <Button variant={s.stopped ? "outline" : "danger"} onClick={() => confirm("Cambiare lo stato di tutti gli agenti?") && run("/settings", { stopped: !s.stopped }, "PATCH")}>{s.stopped ? "Riattiva gli agenti" : "Arresto di emergenza"}</Button></>}
  </section>{admin && <section className="panel stack"><h2>Accessi e ruoli</h2>
    <Table rows={users} columns={{
      Utente: x => x.email, Ruolo: x => x.email === user.email || x.role === "platform_admin" ? label(x.role) :
        <select aria-label="Ruolo" value={x.role} onChange={e => run("/users/" + x.id, { role: e.target.value }, "PATCH")}>{roles}</select>
    }} />
    <form className="actions" onSubmit={async e => { e.preventDefault(); const form = e.currentTarget; if (await run("/users", fields(form))) form.reset() }}>
      <Field title="Email"><input name="email" type="email" required /></Field><Field title="Password iniziale"><input type="password" autoComplete="new-password" name="password" minLength={12} required /></Field>
      <Field title="Ruolo"><select name="role" defaultValue="operator">{roles}</select></Field><Button>Crea utente</Button></form></section>}</div>
}

export function Records({ audit = false }: { audit?: boolean }) {
  const rows = useList(audit ? "/audit-logs" : "/integrations")
  return <section className="panel stack">{audit ? <Table rows={rows} columns={{ ...dateColumn, Evento: x => x.event, Attore: x => x.actor, Oggetto: x => x.subject }} /> :
    <><p>I connettori simulati operano sul database locale. Le integrazioni in roadmap sono disattivate.</p><Table rows={rows} columns={{ Integrazione: x => x.name, ...statusColumn }} /></>}</section>
}
