# Hospitality AI OS

Console locale in italiano per insegnare procedure alberghiere, eseguirle su un PMS simulato e verificare come cambiano dopo una correzione. La prima dimostrazione riguarda un preventivo di late check-out per ospiti fidelizzati. Dashboard, task, esperienze e versioni condividono un database SQLite.

**Stato della consegna.** Il percorso applicativo è stato provato offline con adattatori di test. Build Next.js, dipendenze complete, avvio Docker e inferenza su GPU richiedono ancora una verifica su una macchina abilitata. Leggere [prove e limiti](docs/VERIFICATION.md) prima di usare questa versione. Usare soltanto dati fittizi.

## Nuovo PC aziendale

Il percorso consigliato usa Linux, Docker Engine e il plugin Compose. Dalla radice estratta eseguire

```bash
bash scripts/local.sh start
bash scripts/local.sh password
```

Il primo comando costruisce le immagini, collauda un database temporaneo attraverso il proxy Next.js con riavvio e rollback, poi avvia lo stack su `./data`. Il secondo legge il segreto di bootstrap. Aprire [localhost:3000](http://localhost:3000) con `admin@hotel.test`. La prima build accede ai registri di pacchetti gratuiti. Nessun download automatico di pesi. Per un PC disconnesso, il collaudo nel browser o un modello reale consultare la [guida della workstation](docs/WORKSTATION.md).

## Prova immediata sul Mac usato per lo sviluppo

Dalla radice del progetto avviare il laboratorio da terminale, con dati sintetici e senza accesso di rete.

```sh
make demo-offline
```

Per il primo percorso usare **1 → 2 → 4 → 1**. Inviare il task predefinito, insegnare il vantaggio fedeltà, esaminare la proposta e scrivere `APPROVA`. Ripetere il task su HA103. Il menu **8** salva il report HTML delle valutazioni. Il menu **0** chiude la sessione. La [guida passo passo](docs/DEMO_WALKTHROUGH.md) copre anche le richieste non riconosciute.

Il laboratorio usa le dipendenze disponibili nella cache locale attendibile, FastAPI tramite ASGI nello stesso processo e gli [adattatori offline](docs/VERIFICATION.md). Usa il profilo amministrativo sintetico locale, protetto dai permessi dell'account sul Mac. Nessun servizio di rete viene avviato. Gli esiti restano in `data/laboratorio/`, separati dal database della console web. Il worker esaurisce la coda all'avvio e dopo le azioni. L'esecuzione continua in background richiede lo stack completo.

`make verify-offline` ripete 25 test applicativi, 5 controlli dello script con Docker simulato e il confronto tra versioni in tre processi su database temporanei. `make types-offline` rigenera i tipi dall'OpenAPI locale quando uv non è disponibile. `make probe-ollama` verifica il modello già installato `qwen3:14b` solo se il server Ollama locale è in ascolto.

## Avvio rapido

### Con Docker

Per l'avvio diretto senza il collaudo temporaneo usare Docker Engine e Docker Compose v2.24 o successivo. Dalla radice del progetto eseguire

```sh
docker compose up --build
```

Il servizio `init` migra lo schema e crea due hotel al primo avvio. API e worker condividono `./data`. In un secondo terminale, leggere la password generata con

```sh
docker compose exec worker cat /srv/data/initial-password
```

I servizi pubblicano solo sulla macchina locale. Per arrestarli usare `docker compose down`. Un nuovo avvio riutilizza i dati. Le immagini non installano modelli.

### Senza Docker

Usare macOS o Linux, Python 3.12, uv, Node.js 22.14 o superiore con npm e GNU Make. Per installare le dipendenze serve accesso a PyPI e al registro npm. Per la demo non serve una GPU. Non avviare contemporaneamente due stack sullo stesso file.

```sh
cp -n .env.example .env
make setup
cat data/initial-password
make dev
```

`make setup` esegue il primo sync, installa la console, applica Alembic e avvia il seed idempotente. `make dev` ripete l'inizializzazione e avvia API, worker e Next.js fino a Ctrl+C. Per terminali separati usare `make api`, `make worker` e `make web`. La root del repository è la directory di lavoro anche per le migrazioni. Per generare i lockfile con accesso ai registri usare `make lock`, verificare e versionare `uv.lock` e `apps/web/package-lock.json`. La consegna corrente non include lockfile risolti.

| Servizio | Indirizzo |
|---|---|
| Console | [localhost:3000](http://localhost:3000) |
| Documentazione interattiva | [localhost:8000/docs](http://localhost:8000/docs) |
| OpenAPI | [localhost:8000/openapi.json](http://localhost:8000/openapi.json) |
| Stato database, FTS5, worker e provider | [localhost:8000/api/v1/ready](http://localhost:8000/api/v1/ready) |

Accedere con `admin@hotel.test` e la password letta sopra. In alternativa impostare `ADMIN_PASSWORD` a una stringa casuale di 12–128 caratteri in `.env` **prima** del primo seed. In questo caso il file della password non viene creato. Il seed non cambia la password di un account esistente. Conservare il segreto in un gestore locale sicuro, poi rimuovere il file di bootstrap quando non serve più. Non inserire credenziali nei task.

## Primo percorso

1. Scegliere **Palazzo Aurora**. La modalità predefinita **Demo · IA simulata** usa un classificatore deterministico.
2. In **AI Command Center** inviare “Late check-out” per `HA101` alle 14. Il preventivo iniziale è 30 €.
3. In **Teach Mode** selezionare Reception e Late check-out. Registrare le quattro verifiche e impostare la gratuità per i fidelizzati fino alle 14.
4. In **Competenze** esaminare i casi prima di approvare la v2. Inviare la richiesta per `HA103`. Il preventivo atteso è 0 €. `HA102` conserva il prezzo ordinario.
5. Riavviare e verificare nuovamente. Per annullare la modifica usare **Ripristina v1**. I dettagli sono nella [guida della demo](docs/DEMO_WALKTHROUGH.md).

L'apprendimento modifica una procedura JSON tipizzata. Il worker esamina correzioni, ottimizza una soglia e confronta le procedure in ambienti di prova transazionali. Le dimostrazioni possono anche comporre nuovi strumenti in sequenza. Non vengono addestrati pesi neurali. Un operatore configura le azioni simulate. Le applicazioni esterne restano disconnesse.

## Configurazione e manutenzione

`.env.example` elenca gli indirizzi, i limiti, la sessione e i flag di apprendimento. Il browser chiama lo stesso dominio tramite riscrittura Next.js. In sviluppo usare `localhost` come da `WEB_ORIGIN`. La riscrittura usa `API_INTERNAL` all'avvio o alla build, in Compose usa `http://api:8000`. Per Qwen4 impostare `AI_PROVIDER=gpu` e l'URL del server vLLM self-hosted dopo i controlli in [MODEL_SETUP](docs/MODEL_SETUP.md). Per Qwen3 usare `local`. Le scelte di modello sono riservate alla configurazione del processo.

```sh
make test
make proof
make lint
make types
make backup
npm --prefix apps/web run build
(cd apps/web && npx playwright install chromium)
make e2e
```

`make proof` usa un database temporaneo in tre processi e controlla anche lo snapshot. `make e2e` richiede lo stack già in esecuzione su **dati dimostrativi iniziali dedicati ai test**. Modifica i dati di prova e ripristina la v1. `make format` applica Ruff e Prettier. [DATABASE](docs/DATABASE.md) descrive il ripristino senza sovrascrittura.

## Risoluzione dei problemi

| Sintomo | Verifica |
|---|---|
| Login rifiutato o 403 | Controllare credenziali del primo seed, origine esatta e cookie. In HTTP locale lasciare `COOKIE_SECURE=false`. |
| Task in coda | Verificare che il worker sia attivo e che l'arresto di emergenza sia disattivato. Ispezionare Apprendimento → Coda di lavoro. |
| Preventivo inatteso | Controllare versione, iscrizione dell'ospite, ora, prenotazioni adiacenti e pulizie programmate. |
| Provider indisponibile | Verificare il campo `available`, il modello pubblicato sotto `/v1/models` e la raggiungibilità dal worker. |
| Database bloccato | Usare un disco locale e un solo worker. Non cancellare i file WAL. |
| Asset o moduli assenti | Verificare la connettività ai registri, Node, Python e `make setup`. |

## Mappa del progetto

- [Architettura e responsabilità](docs/ARCHITECTURE.md) · [Decisioni](docs/DECISIONS.md) · [API](docs/API.md)
- [Learning Engine](docs/LEARNING_ENGINE.md) · [Demo](docs/DEMO_WALKTHROUGH.md) · [Verifiche](docs/VERIFICATION.md)
- [Sicurezza](docs/SECURITY.md) · [Dipendenze e licenze](THIRD_PARTY_NOTICES.md) · [Roadmap commerciale](docs/PRODUCTION_ROADMAP.md)

Il sorgente applicativo è riservato. Nessuna licenza open source viene concessa al progetto.
# hospitality_ai
