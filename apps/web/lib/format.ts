export const labels: Record<string, string> = {
  queued: "In coda", running: "In corso", completed: "Completato", failed: "Fallito", pending_approval: "Da approvare", active: "Attiva",
  observed: "Osservato", advisory: "Consiglio", escalated: "Da verificare", cancelled: "Annullato", approved: "Approvato", pending: "In attesa",
  rejected: "Rifiutato", draft: "Bozza", candidate: "Candidata", deprecated: "Archiviata", rolled_back: "Ripristinata versione precedente",
  open: "Aperta", closed: "Chiusa", confirmed: "Confermata", checked_in: "In hotel", checked_out: "Partito", ready: "Pronta", cleaning: "In pulizia",
  blocked: "Bloccata", simulated: "Simulata", planned: "In roadmap", paused: "In pausa", stopped: "Interrotto", semantic: "Semantica",
  episodic: "Episodica", procedural: "Procedurale", low: "Basso", medium: "Medio", high: "Alto", platform_admin: "Admin piattaforma",
  hotel_admin: "Admin hotel", operator: "Operatore", viewer: "Lettore"
}
export const label = (s: string) => labels[s] ?? s
export const pct = (n: number | null) => n == null ? "—" : new Intl.NumberFormat("it-IT", { style: "percent", maximumFractionDigits: 1 }).format(n)
export const stamp = (s: string) => new Date(s).toLocaleString("it-IT", { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" })
export function result(s?: string | null) {
  if (!s) return "—"
  const x = JSON.parse(s)
  if (x.decision === "escalate") return "Verifica con l’operatore"
  if (x.decision === "quote") return "Fino alle " + x.hour + " · " + x.fee + " €"
  if (x.created) return x.created.replaceAll("_", " ")
  return Object.entries(x).map(([k, v]) => k + " · " + (typeof v === "object" ? JSON.stringify(v) : String(v))).join(" / ")
}

const scenarios: Record<string, string> = {
  boundary: "Ora limite", after: "Oltre la soglia", standard: "Ospite standard",
  occupancy: "Nuovo arrivo", service: "Pulizia pianificata", different_rate: "Tariffa alternativa",
  experience: "Esperienza precedente", late: "Uscita serale", courtesy: "Richiesta cortese",
  punctuation: "Maiuscole e punteggiatura", negation: "Richiesta negata",
  different_request: "Richiesta diversa", existing: "Frase già appresa"
}

export type Scenario = { source?: string; prompt?: string; hour?: number; loyal?: boolean }
export function describeScenario(sample: Scenario, quote: boolean) {
  const title = scenarios[sample.source || ""] || "Verifica PMS"
  if (sample.prompt) return title + " · “" + sample.prompt + "”"
  if (!quote) return sample.source === "occupancy" ? title : sample.loyal ? "Ospite fidelizzato" : "Ospite standard"
  return title + (sample.hour ? " · ore " + sample.hour : "")
}
