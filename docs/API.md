# Contratto HTTP

La base è `/api/v1`. Swagger UI è disponibile in `/docs`, il documento JSON in `/openapi.json`. `make types` trasforma le componenti dello schema in tipi TypeScript. Le collezioni generiche restituiscono righe con colonne aggiuntive, tipizzate a mano nella console. Il frontend usa polling e invalidazione della cache dopo le mutazioni.

## Sessione

Inviare `POST /auth/login` con `Content-Type: application/json`, email e password. Conservare il cookie HttpOnly restituito. `GET /auth/me` restituisce identità e token CSRF. `GET /hotels` elenca gli hotel accessibili. Inviare `X-Hotel-ID` sulle route dell'hotel e `X-CSRF-Token` su ogni mutazione autenticata, incluso logout. Per operazioni senza parametri inviare `{}`. Dal browser è ammessa solo l'origine configurata. Una membership esplicita è necessaria anche per il platform admin.

Esempio da radice dopo il bootstrap locale

```sh
PYTHONPATH=apps/api uv run python - <<'PY'
import httpx
from pathlib import Path
from uuid import uuid4

with httpx.Client(base_url="http://127.0.0.1:8000/api/v1/") as c:
    user = c.post("auth/login", json={"email":"admin@hotel.test",
        "password":Path("data/initial-password").read_text().strip()}).raise_for_status().json()
    hotel = c.get("hotels").raise_for_status().json()[0]
    c.headers.update({"X-Hotel-ID":hotel["id"], "X-CSRF-Token":user["csrf"]})
    task = c.post("tasks", json={"request":"Late check-out","reference":"HA101",
                  "hour":14,"token":str(uuid4())}).raise_for_status().json()
    print(task["id"], task["job_id"])
    print(c.get("tasks/"+task["id"]).json()["state"])
    c.post("auth/logout", json={}).raise_for_status()
PY
```

| Dominio | Operazioni principali |
|---|---|
| Stato | `GET /health` per il processo e `GET /ready` per SQLite, FTS5 e disponibilità del provider. Leggere `available` anche quando lo stato HTTP è 200. |
| Configurazione | `GET /hotels`, `GET/PATCH /settings`, `GET/POST /users`, `PATCH /users/{key}`, `GET /agents`, `PATCH /agents/{key}` |
| Task | `POST /tasks` accoda subito, `GET /tasks?state=completed`, `GET /tasks/{key}`, `POST /tasks/{key}/execute` o `/cancel`, `GET /jobs/{key}` |
| PMS | `GET /pms/rooms`, `/room-types`, `/reservations`, `/guests`, `/requests`, `/maintenance`, `/messages` e `/housekeeping` sotto `/pms`. `GET /pms/availability?arrival=2030-07-01&departure=2030-07-03` |
| Azione PMS | `POST /pms/actions` con `tool`, `params` e `token`. `POST /pms/guests` e `POST /pms/{resource}/{key}/close` |
| Dimostrazione | `POST /demonstrations`, `POST /demonstrations/{key}/steps`, `POST /demonstrations/{key}/finish` |
| Versionamento | `GET /skills`, `GET/POST /skills/{key}/versions`, `POST /skills/{key}/evaluate`, `/activate`, `/rollback` con `version_id` |
| Controllo | `GET /approvals`, `POST /approvals/{key}` con `accept` booleano. `GET /evaluations`, `/experiences`, `GET/POST /feedback` |
| Apprendimento | `GET/PATCH /learning`, `GET/POST /learning/cycles`, `POST /learning/optimize`, `GET /learning/runs`, `GET /learning/export` |
| Memoria | `GET /memories?q=...&kind=semantic`, `POST /memories`, `PATCH/DELETE /memories/{key}` |
| Monitoraggio | `GET /analytics?days=7`, `/integrations`, `/audit-logs`, `/jobs` |

Le liste standard accettano `limit` tra 1 e 500 e `offset` a partire da zero. Le mutazioni lunghe rispondono 202. Conservare i token di idempotenza attraverso i retry. Un token già usato per dati diversi restituisce conflitto. I principali errori sono 401 per sessione, 403 per permessi, 404 per risorsa, 409 per conflitto, 422 per input e 429 per frequenza. Consultare `detail` e lo stato del job. Non ripetere una mutazione con una nuova chiave se l'esito è incerto.

### Correzioni da esperienze e ripresa delle sessioni

| Rotta | Contratto |
|---|---|
| `GET /learning/missing` | Gruppi di richieste fallite per frase normalizzata, numero di occorrenze, task di riferimento, ultimo evento e indicazione di una correzione in corso. |
| `POST /feedback/intent` | Accetta `task_id`, `skill_id`, `reason`. La frase proviene dall'esperienza fallita registrata. Il ciclo successivo può proporre una versione. |
| `GET /demonstrations/open` | Sessioni aperte di chi sta operando nell'hotel. |
| `GET /demonstrations/{key}/steps` | Passaggi ordinati, annotazioni e risultati del PMS per l'autore della sessione. |
| `PATCH /demonstrations/{key}/steps/{step_id}` | Aggiorna `when` e `reason` durante la registrazione senza riapplicare gli effetti. |
| `POST /demonstrations/{key}/cancel` | Cancella la sessione aperta conservando lo storico delle azioni. |

## Diagnostica locale

`GET /api/v1/health` indica che il processo API risponde. `GET /api/v1/ready` restituisce lo stato del database inizializzato con WAL e FK, disponibilità FTS5, lock e attività recente del worker, provider e modello. Il campo `available` verifica il modello pubblicato nel catalogo o il provider demo. `ready` richiede database, worker e provider operativi. FTS5 ha un fallback testuale e resta una voce diagnostica separata. Usare `GET /api/v1/ready?strict=true` per ricevere HTTP 503 se un componente richiesto manca. Le eccezioni impreviste o uno schema illeggibile restituiscono errore HTTP. La classificazione effettiva si prova con `make probe` oppure `bash scripts/local.sh model`.

Il worker mantiene un lock POSIX esclusivo in `data/worker.lock`. Aggiorna il timestamp ad ogni iterazione. Il rilascio del lock rende il worker indisponibile anche se il file esiste ancora. Il controllo segnala inoltre un timestamp più vecchio del timeout del job più due intervalli di polling e dieci secondi di margine. Per provare l'esecuzione di un task usare il collaudo isolato.
