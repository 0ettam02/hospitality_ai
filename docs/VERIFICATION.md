# Registro delle verifiche locali

## Pulizia della cache di uv del 21 dicembre 2026

Su macOS arm64 con uv 0.14.0 e una cache temporanea, `uv cache prune --ci` ha restituito il codice 2 mentre un processo `uv run` era attivo. La pulizia è riuscita dopo il suo arresto. Per riprodurre il problema è stato usato un timeout di due secondi solo nella prova locale.

Lo step E2E di `integration` avvia API e worker con Python da `.venv` e la console con Next.js. All'uscita termina i tre processi e ne attende la chiusura. Lo step Bash estratto dal workflow è stato eseguito su un database demo dedicato sia con un errore simulato di `make e2e` (codice 42 conservato) sia con i due test Chromium superati (codice 0). In entrambi i casi le porte 3000 e 8000 e il lock del worker sono risultati liberi e `uv cache prune --ci` è riuscito.

Sono passati anche `make test proof lint` e la build Next.js. La verifica della fase finale di `setup-uv` sul runner Ubuntu resta da confermare su GitHub.

## Runner di GitHub Actions del 20 dicembre 2026

Il job `integration` usa `ubuntu-24.04`. Con Playwright 1.57.0 la simulazione dell'installazione di Chromium ha riprodotto l'errore sulle dipendenze per Ubuntu 26.04 x64. Per Ubuntu 24.04 x64 ha restituito i pacchetti di sistema e gli indirizzi di download dei browser.

Su macOS arm64, con un database demo dedicato, sono passati `make test proof lint`, la build Next.js e i due test di `make e2e`. L'installazione effettiva su Ubuntu resta da confermare alla prossima esecuzione del workflow su GitHub.

## Verifica della CI in modalità demo del 18 dicembre 2026

Su macOS arm64 con Python 3.12.16, uv 0.14.0, Node.js 22.24.0 e npm 10.9.9, `make setup` ha inizializzato un database SQLite temporaneo e generato entrambi i lockfile. `uv lock --check` è riuscito anche con uv 0.9.18, la versione dell'immagine API. Una seconda installazione npm con `ci --offline --ignore-scripts` ha verificato il lockfile della console.

- `make types` ha lasciato invariato `apps/web/lib/api.ts`.
- `make test proof lint` ha superato 30 test Python, 7 test web, la prova di riavvio e ripristino da snapshot, Ruff, TypeScript ed ESLint.
- `npm --prefix apps/web run build` e `make e2e` hanno avuto esito positivo. Chromium ha completato entrambi gli scenari con API, worker e console in esecuzione su localhost.

`make doctor` ha rilevato l'assenza di Docker. Il job `containers` resta da verificare su un host con Docker e Compose. La prova locale usa il provider demo e dati sintetici.

## Ambiente delle verifiche offline precedenti

Ambiente macOS arm64 con Python 3.12.16 recuperato dalla cache utente, SQLite 3.54.1, FastAPI 0.120.4, HTTPX 0.28.1 e Pydantic 2.14.4 in cache. Il manifest standard specifica Pydantic 2.12.5. Le dipendenze in cache non equivalgono a una risoluzione di uv.

## Prove eseguite

- **25 test applicativi offline** eseguiti tramite unittest, TestClient ASGI e SQLite su file temporanei. Coprono login e CSRF, isolamento, ruoli, idempotenza, conflitti, check-in/out, strumenti e iniezioni, stop, livelli e cancellazione, apprendimento, regressione, rifiuto, rollback, nuova skill, memoria, analytics, scheduler, job interrotto e provider indisponibile simulato.
- **Prova in tre processi** con `scripts/proof.py`. Primo processo con preventivo iniziale 30 €, 5/8 casi superati in v1, 8/8 in v2, approvazione e preventivo 0 €. Secondo processo con riapertura dello stesso file, due esperienze pregresse, memoria ritrovata, v2 attiva, 0 € per il fidelizzato, 30 € per lo standard e 30 € dopo rollback. Terzo processo con la stessa verifica sulla copia prodotta dalla SQLite Backup API.
- **Sette test frontend** eseguiti tramite node:test nel runtime Node 24.22.3 di Electron. Coprono formattazione delle percentuali, preventivi, escalation, stati e descrizioni degli scenari e restrizioni del proxy verso il backend locale. Conversione sintattica di 18 file TS, TSX e MTS con TypeScript locale. Verifica statica parziale delle componenti con dichiarazioni temporanee per le librerie mancanti. Il typecheck con tutte le dipendenze reali resta aperto.
- Compilazione dei sorgenti Python, generazione dei tipi OpenAPI, parsing YAML di Compose e CI e verifica dei comandi Make in dry run. Nessuna esecuzione dei workflow su GitHub.

## Verifica per il trasferimento del 18 dicembre 2026

- I 25 test applicativi comprendono il percorso di collaudo con sette attività tramite TestClient e riapertura del database, il controllo dei lock del worker, il controllo della pagina Swagger senza CDN, le restrizioni sugli indirizzi, il rifiuto di risposte invalide e la gestione dell’ottimizzatore mancante. Il contratto HTTP di classificazione e embedding è stato verificato con HTTPX MockTransport. La prova non misura la qualità di un modello reale.
- Altri **5 test dello script di avvio** usano un eseguibile locale che registra gli argomenti al posto di Docker. Verificano ordine, interruzione su errore, pulizia del progetto temporaneo, assenza di build in modalità offline, rifiuto di contesti remoti e opzione browser. Il parsing YAML usa un costruttore locale per il tag Compose `!reset`. La risoluzione effettiva dei file uniti richiede Compose.
- L'esecuzione di `bash scripts/local.sh doctor` ha rilevato Docker mancante. `make probe-ollama` ha riportato un provider non disponibile. Sul Mac è presente il manifesto di `qwen3:14b`, ma la chiamata a `127.0.0.1:11434` non è arrivata al server. Nessun peso è stato caricato.
- Sono stati tentati `make setup`, `make test proof lint`, `make format`, `make types`, la build npm e `make e2e`. Si sono fermati all'assenza degli eseguibili uv o npm. La generazione dei tipi è stata eseguita tramite `make types-offline`.
- Prova da ripetere sul PC aziendale con [la guida della workstation](WORKSTATION.md). Eseguire `bash scripts/local.sh start`, poi `bash scripts/local.sh browser`. Per l'IA reale configurare il server scelto e usare `bash scripts/local.sh model`. Conservare gli esiti, i lockfile generati, l'hardware e la versione del modello.

## Secondo percorso e laboratorio

Il 18 dicembre 2026 è stato eseguito `make demo-offline` con più avvii. Il preventivo dopo il riavvio è rimasto a 0 € per HA103 e 30 € per HA102. Il rollback ha riportato HA101 a 30 €. Per la richiesta “Vorrei biancheria in camera” il laboratorio ha misurato 5 casi superati su 7 prima della correzione e 7 su 7 dopo. La correzione è stata approvata. Il sistema ha aperto una richiesta e un'attività di pulizia alla frase “Biancheria in camera, grazie!”. Dopo una nuova riapertura ha riconosciuto una seconda variante. Le due procedure sono state riportate alla v1 mediante rollback. Lo storico dimostrativo è stato conservato.

Il report locale `data/laboratorio/risultati-1.html` è stato verificato con un parser HTML. Contiene due confronti, quindici scenari complessivi, nessuno script e nessun dato ospite delle fixture. Il rendering nel browser resta da verificare. Sono stati aggiunti controlli di isolamento sulla ripresa delle dimostrazioni, verifica degli effetti PMS, rifiuto delle regressioni e scadenza delle approvazioni concorrenti. Il secondo test Playwright per il riconoscimento delle frasi è configurato ma non è stato eseguito.

## Ripetizione con le risorse disponibili

Il comando `make verify-offline` è stato eseguito con esito positivo sul Mac del workspace. `scripts/verify_cached.sh` cerca il runtime Python 3.12 per Apple Silicon, i pacchetti ASGI nella cache locale di uv e libsodium. Eseguirlo solo con cache di provenienza attendibile. Gli override sono `PYTHON_312`, `UV_CACHE_DIR` e `LIBSODIUM`. Non avvia il frontend o servizi di rete.

## Portata degli adattatori

`scripts/offline_runtime.py` sostituisce esclusivamente nei processi dei test offline e del laboratorio il driver SQLAlchemy con sqlite3, il runner LangGraph con il passaggio sequenziale sugli stessi nodi, il comando Alembic con l'esecuzione dello stesso SQL e la libreria argon2-cffi con Argon2id via libsodium. Ogni transazione apre una nuova connessione. Lo script non viene caricato dall'app. Per ripetere le prove in un ambiente con FastAPI, Pydantic Settings e HTTPX già disponibili nel path di Python 3.12, indicare un percorso attendibile della libreria nativa in `LIBSODIUM`.

```sh
export PYTHONPATH="$PWD/apps/api:$PYTHONPATH"
python3.12 scripts/offline_check.py
PROOF_ADAPTERS=offline python3.12 scripts/proof.py
```

Il percorso di validazione ordinario è `make setup && make test proof lint` seguito da build ed E2E come da README.

## Limiti delle verifiche offline precedenti

Il sandbox ha rifiutato la creazione di `.git` e il bind su 127.0.0.1. I nomi di PyPI e del registro npm non erano risolvibili. Mancano uv, npm, Docker, pytest, Ruff, Alembic, SQLAlchemy, LangGraph e diverse dipendenze web. Non è stato possibile produrre veri lockfile, avviare i server su socket, eseguire un build Next.js, la suite Playwright, Docker Compose, il typecheck completo o l'integrazione con i modelli. Nessun peso è stato scaricato. I test su provider reali, embedding e DSPy/GEPA sono da eseguire. Non considerare soddisfatta l'intera Definition of Done prima di queste verifiche.
