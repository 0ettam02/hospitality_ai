# Persistenza SQLite

La posizione predefinita è `data/hospitality.db` relativa alla radice. Il volume Compose usa `/srv/data`. Tenere backup e segreti fuori dalle directory pubbliche. Il database SQLite e i file ausiliari non sono versionati. Si usa il formato ISO 8601 UTC per i timestamp degli eventi. Le date del soggiorno sono date civili senza ora. Gli identificativi delle risorse sono UUID, con due identificativi stabili per gli hotel dimostrativi.

## Schema e migrazione

`apps/api/alembic/versions/v001.sql` è la base versionata applicata da Alembic. `make init` equivale ai comandi seguenti.

```sh
export PYTHONPATH="$PWD/apps/api"
uv run alembic upgrade head
uv run python -m app.services.seed
uv run alembic current
```

Il seed aggiunge i riferimenti mancanti senza riscrivere le versioni esistenti. Se disponibile crea anche l'indice virtuale FTS5. La configurazione dell'agente risiede nella riga `agents` e nelle autorizzazioni normalizzate. Il nome del modello è condiviso dal processo. `scheduled_jobs` è la coda, `policies.next_cycle` è lo scheduler. `task_executions.checkpoint` rappresenta la memoria di lavoro.

```mermaid
erDiagram
  HOTELS ||--o{ HOTEL_MEMBERSHIPS : includes
  USERS ||--o{ HOTEL_MEMBERSHIPS : joins
  HOTELS ||--o{ AGENTS : runs
  AGENTS ||--o{ SKILLS : owns
  SKILLS ||--o{ SKILL_VERSIONS : retains
  SKILL_VERSIONS ||--o{ SKILL_EVALUATIONS : measures
  SKILL_VERSIONS ||--o{ TASKS : handles
  TASKS ||--o{ TOOL_CALLS : invokes
  TASKS ||--o| EXPERIENCES : produces
  ROOMS ||--o{ RESERVATIONS : hosts
  GUESTS ||--o{ RESERVATIONS : books
  RESERVATIONS ||--o{ GUEST_REQUESTS : generates
```

Le relazioni fra entità locali accoppiano `hotel_id` e ID della riga. Indici unici parziali proteggono versione attiva, soggiorno in corso e job vivo. La sovrapposizione fra intervalli di prenotazione è controllata in transazione dal connettore. La partenza è esclusa dall'intervallo base. Una richiesta tardiva è bloccata quando la camera viene rioccupata lo stesso giorno.

## Concorrenza

Ogni connessione abilita WAL, foreign key e busy timeout di 10 s. Le letture possono coesistere con un writer. Le scritture si serializzano con `BEGIN IMMEDIATE` e la coda ha un solo consumer su disco POSIX locale. Il volume deve supportare lock affidabili. Evitare filesystem di rete, replica del file a caldo e più worker. Per cambiare schema generare una nuova revisione, collaudarla su snapshot, fermare i writer e applicarla una sola volta. La revisione iniziale non elimina tabelle con downgrade.

## Ripristino

`make backup` crea uno snapshot tramite SQLite Backup API. Controlla integrità e chiavi esterne. Per ripristinarlo su un file nuovo eseguire, dopo aver fermato lo stack

```sh
export PYTHONPATH="$PWD/apps/api"
uv run python scripts/database.py restore backups/hotel-AAAAMMGG-HHMMSS.db --target data/restored.db
```

Sostituire il nome dello snapshot con quello effettivo. Il comando rifiuta destinazioni esistenti. In sviluppo impostare `DATABASE_URL=sqlite:///./data/restored.db` e rilanciare `make dev`. In Compose cambiare il percorso del database condiviso in `x-backend.environment`. Verificare gli hotel e le versioni prima della riapertura. Proteggere lo snapshot come il database originale, comprende sessioni e hash. Snapshot e restore non comprendono `.env`, password iniziale o modelli.
