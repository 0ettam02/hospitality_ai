# Installazione sulla workstation aziendale

## Scelta della macchina

Il percorso di riferimento è Linux con Bash, Docker Engine locale, BuildKit e plugin Docker Compose ≥ 2.24. Su Ubuntu seguire la [guida di Docker Engine](https://docs.docker.com/engine/install/ubuntu/) per la propria versione e architettura. Usare un account autorizzato a eseguire il motore Linux sul socket Unix locale. Docker Desktop, account cloud, abbonamenti, Python e Node sull'host non servono per questo percorso. La procedura nativa usa anche Python 3.12, uv, Node 22.14+, npm e Make. Il worker usa lock POSIX. Windows nativo resta fuori dal percorso verificabile. Usare un filesystem Linux locale.

La demo funziona su CPU. Per scegliere l'inferenza servono modello della scheda, VRAM realmente disponibile, sistema operativo, driver, precisione dei pesi e contesto. I 4 TB di disco o RAM di sistema non indicano la VRAM. Controllare le licenze dei driver, del runtime GPU, del firmware e dell'eventuale quantizzazione prima di abilitarli. Una macchina con acceleratore può richiedere componenti proprietari. Per un ambiente che ammette solo software libero, il percorso più semplice per l'inferenza è Linux con llama.cpp compilato per CPU e pesi verificati.

## Primo avvio

Copiare `hospitality-ai-os.zip` e `hospitality-ai-os.zip.sha256` su un percorso locale. Il pacchetto contiene i sorgenti. Non trasferisce sessioni, credenziali, pesi né database. In una directory nuova eseguire

```bash
sha256sum -c hospitality-ai-os.zip.sha256
unzip hospitality-ai-os.zip
cd hospitality-ai-os
bash scripts/local.sh start
bash scripts/local.sh password
```

Per una cartella di sorgenti già estratta bastano gli ultimi due comandi dalla radice. Aprire [la console](http://localhost:3000) e accedere con `admin@hotel.test` e la password appena letta. Se si imposta `ADMIN_PASSWORD` in `.env` prima del primo seed, usare quel valore. In questo caso il file della password iniziale non viene creato. Non condividere l'output del comando `password`. Usare soltanto ospiti fittizi.

La prima build richiede Internet per immagini e dipendenze gratuite dai registri pubblici. I pacchetti e le immagini restano locali. Il comando non scarica modelli e non acquista servizi. La versione consegnata qui non include lockfile risolti. La procedura estrae `uv.lock` e `apps/web/package-lock.json` dalle immagini se mancano. Conservarli per le build successive. L'applicazione si può eseguire senza Internet con le immagini già costruite. Se l'azienda richiede isolamento fisico o blocco delle uscite usare il percorso offline e una macchina disconnessa o una rete con regole di uscita applicate dall'amministratore. L'avvio ordinario non imposta un firewall dell'host.

### Che cosa verifica il comando

1. Controlla la disponibilità del motore locale e di Compose e mostra disco, memoria e informazioni GPU quando rilevabili.
2. Costruisce API e console. La build esegue pytest e la prova di persistenza con le dipendenze ordinarie, i test Node, il controllo TypeScript e la build Next. I comandi di test e compilazione hanno la rete disattivata.
3. Crea un progetto Compose con nome casuale, rete interna, nessuna porta pubblicata e volume dedicato. Inizializza due hotel con Alembic e seed. Verifica asset locali Swagger, OpenAPI, stato del worker, modello demo, SQLite WAL, chiavi esterne e FTS5.
4. Usa HTTP attraverso Next per accedere e inviare sette task. Controlla isolamento hotel, undici fasi, strumenti, Teach Mode, valutazione, approvazione, riavvio di web, API e worker, memoria, preventivi, ripristino della v1, housekeeping e statistiche. Rimuove esclusivamente il progetto di collaudo con il relativo volume.
5. Se il collaudo riesce, avvia il progetto `hospitality_local` con `./data` persistente. Verifica i servizi dal container worker. Con un provider reale esegue anche tre classificazioni sintetiche e un embedding quando configurato. Una classificazione errata restituisce un errore. I servizi già partiti restano disponibili per la diagnosi.
6. Verificare [la console nel browser](http://localhost:3000) e riprodurre [la demo](DEMO_WALKTHROUGH.md). Il controllo HTTP automatico non interagisce con il DOM. Per eseguire i test di interazione usare `browser` su una nuova istanza temporanea.

### Comandi di gestione

| Dalla radice | Effetto |
|---|---|
| `bash scripts/local.sh doctor` | Diagnosi iniziale senza build |
| `bash scripts/local.sh verify` | Build e collaudo isolato, nessun avvio persistente |
| `bash scripts/local.sh browser` | Scarica esplicitamente Chromium e dipendenze di sistema alla build. Esegue i due test Playwright su dati temporanei |
| `bash scripts/local.sh status` | Controlla web, API, worker e provider già avviati. Esegue inferenza se configurata |
| `bash scripts/local.sh model` | Prova il modello dal worker. Rifiuta la demo |
| `bash scripts/local.sh stop` | Ferma lo stack locale e mantiene i dati |
| `bash scripts/local.sh offline` | Ripete il collaudo e avvia con le due immagini locali, senza build o pull |
| `docker compose ps -a` | Verifica anche l'uscita di init, attesa con codice 0 |
| `docker compose logs --tail 60 api worker web` | Diagnostica locale dei servizi |

### Passaggio all'inferenza reale

Per cominciare con un modello leggero, predisporre separatamente llama.cpp e un GGUF di Qwen3-4B-Instruct-2507 verificato. In un terminale Linux con Docker Engine standard avviare

```bash
bash scripts/serve-model.sh cpu /models/qwen3-instruct.gguf docker
```

Per Qwen4, dopo aver verificato la [compatibilità della GPU e del runtime](MODEL_SETUP.md), usare in alternativa

```bash
bash scripts/serve-model.sh gpu /models/Qwen4-35B-A3B docker
```

Con il server attivo, creare il file di configurazione se manca

```bash
cp -n .env.example .env
```

Impostare in `.env` la riga `AI_PROVIDER=local` per Qwen3 oppure `AI_PROVIDER=gpu` per Qwen4. Lasciare `DOCKER_AI_BASE_URL=http://host.docker.internal:8001/v1` per il bridge standard. Verificare che gli altri container in grado di raggiungere il bridge siano attendibili. Il server è privo di autenticazione. Per un PC con più utenti isolare il servizio prima dell'uso. Per avviare nuovamente senza ricostruire

```bash
bash scripts/local.sh stop
bash scripts/local.sh offline
bash scripts/local.sh model
```

La console deve mostrare il modello locale raggiungibile. Inviare un nuovo task e controllare il piano, la skill realmente usata e le chiamate agli strumenti. Il test di classificazione usa richieste sintetiche, separate dal database alberghiero. Il collaudo isolato usa sempre il provider demo.

## Installazione su PC disconnesso

Preparare prima le immagini su un altro host Linux autorizzato della stessa architettura e con il medesimo codice. Dopo `bash scripts/local.sh verify` conservare i due lockfile prodotti. Includerli nel pacchetto aggiornato con `python3 scripts/package_source.py` se Python 3 è disponibile. Esportare le immagini

```bash
docker image save -o hospitality-images.tar hospitality-ai-api:local hospitality-ai-web:local
sha256sum hospitality-images.tar > hospitality-images.tar.sha256
```

Trasferire sorgenti, checksum e immagini con un supporto aziendale autorizzato. Dalla radice estratta, con gli archivi delle immagini nella directory corrente

```bash
sha256sum -c hospitality-images.tar.sha256
docker image load -i hospitality-images.tar
bash scripts/local.sh offline
bash scripts/local.sh password
```

Usare solo archivi da fonti attendibili. Verificare i digest mediante un canale fidato. I pesi e il runtime di inferenza si preparano separatamente. La procedura non trasferisce il laboratorio del Mac né lo storico di un hotel. Per migrare un database autorizzato consultare [backup e ripristino](DATABASE.md).

## Se qualcosa fallisce

- **Manca Docker**. Controllare `docker info` e `docker compose version`. Il launcher rifiuta contesti remoti.
- **Build interrotta**. Identificare lo step fallito, verificare spazio libero e permessi verso i registri. La prima installazione offline richiede le immagini già pronte.
- **API raggiungibile, task fermi**. Controllare [lo stato dettagliato](http://localhost:8000/api/v1/ready) e il campo `worker`. Non avviare contemporaneamente due worker sulla stessa directory dati.
- **Modello assente**. Controllare nome servito, indirizzo del bridge e disponibilità del server. Il loopback dell'host e quello del container sono distinti. Un errore non cambia il provider selezionato.
- **Porte occupate**. Verificare che 3000 e 8000 siano disponibili e che un eventuale stack nativo sia fermo.
