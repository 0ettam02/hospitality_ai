# Architettura

Il codice server è un monolite modulare. API e worker eseguono gli stessi servizi in processi separati. SQLite coordina i passaggi persistenti. Next.js serve l'interfaccia e inoltra le richieste REST same-origin.

```mermaid
flowchart LR
  Browser --> Next[Next.js App Router]
  Next --> API[FastAPI v1]
  API --> Auth[Sessioni e membership]
  Auth --> R[Repository per hotel]
  R --> DB[(SQLite WAL)]
  Worker --> R
  Worker --> G[LangGraph]
  G --> P[Provider demo o Qwen]
  G --> A[Policy e registro tool]
  A --> PMS[PMS e messaggi simulati]
  PMS --> R
  Worker --> L[Learning]
  L --> E[Evaluation in savepoint]
  E --> A
  E --> Q[Approvazioni]
  Q --> R
```

| Percorso | Responsabilità |
|---|---|
| `apps/web/app`, `components`, `lib` | Console, sessione, cache TanStack Query per hotel, tipi generati e presentazione italiana |
| `apps/api/app/core`, `auth`, `api` | Configurazione, errori, RBAC, contratto HTTP |
| `repositories`, `services`, `alembic` | SQLAlchemy Core, unità di lavoro, schema, seed, analisi |
| `schemas`, `policies`, `integrations` | Procedure tipizzate, permessi, azioni idempotenti, PMS |
| `agents`, `workers` | Grafo, classificazione, checkpoint, coda e scheduler |
| `learning`, `evaluation`, `skills`, `memory` | Dimostrazioni, generazione, test, promozione, memoria |
| `scripts`, `infrastructure`, `.github/workflows` | Avvio, snapshot, prove, container e CI |

Il Master sceglie fra gli intenti delle versioni attive. Reception gestisce late check-out e soggiorni. Reservation modifica le prenotazioni. Guest Experience apre richieste e attività. Learning ed Evaluation sono servizi richiamati dal worker. Housekeeping, Revenue Management, Administration, Maintenance e Supervisor sono voci future. L'apertura di un ticket da Guest Experience non avvia un agente Maintenance.

## Esecuzione

Il grafo usa `StateGraph`. I nodi sono ricezione, classificazione, recupero, selezione, piano, autorizzazione, strumenti, validazione, riscontro di approvazione, esperienza e valutazione. Il nodo autorizzazione può sospendere **prima** degli effetti. Il checkpoint `task_executions` è applicativo. Include il prossimo indice e il contesto JSON, salvati nella stessa transazione delle modifiche del nodo. Un riavvio ricompila il grafo dal nodo persistito. Il risultato finale e l'esperienza si confermano insieme. Le modifiche di un gruppo di strumenti vengono applicate atomicamente.

Il worker POSIX acquisisce un lock di processo sul volume dati. Il claim usa `BEGIN IMMEDIATE` e una scadenza. La selezione ordina per priorità e data. Dopo un'interruzione il worker proprietario rende recuperabili le lease. Tre tentativi al massimo per errori temporanei, timeout e stop controllati ai confini dei nodi. La cancellazione è ammessa fino all'esecuzione degli strumenti. L'intervallo di polling è configurabile. La schedulazione è nella policy del singolo hotel.

## Estensioni

I protocolli in `integrations/base.py` separano PMS, messaggi, CRM, sorgenti di eventi e browser. Gli unici connettori attivi sono locali. L'adapter browser legge attributi espliciti da una pagina Playwright già autorizzata. I connettori Mews, Cloudbeds, OPERA Cloud, Gmail, Graph, WhatsApp e Channel Manager richiederanno autenticazione, mapping eventi, riconciliazione e test di conformità specifici. Nessun servizio cloud è richiesto dalla demo.
