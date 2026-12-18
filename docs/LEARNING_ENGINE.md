# Apprendimento procedurale

```mermaid
flowchart TD
  A[Dimostrazione o feedback] --> B[Esperienze e regole]
  B --> C[Ottimizzazione limitata]
  C --> D[Candidata JSON]
  D --> E[Replay isolato]
  E -->|regressione| F[Rifiutata]
  E -->|test superati| G[Validata]
  G --> H[Decisione umana]
  H --> I[Attiva]
  I --> J[Esito nel PMS]
  J --> B
  I --> K[Ripristino versione precedente]
```

## Come viene generata una skill

`Procedure` limita gli step a strumenti registrati. Le condizioni disponibili sono `always`, `loyal`, `standard`, `available` e `blocked`. Uno step può mantenere una descrizione operativa costante. Riferimento e dati del soggiorno vengono risolti sul task successivo. La motivazione e l'eccezione descrittiva restano dati. Il comportamento di sicurezza è deciso dal codice. Tutte le operazioni verificano hotel, versione, stato, strumenti e autonomia.

Una nuova dimostrazione crea un nuovo intento, un trigger e una sequenza. L'autonomia iniziale della nuova skill è 2. La correzione del late check-out mantiene le quattro verifiche obbligatorie e apprende il parametro `free_until`. La v1 non prevede eccezioni. Il preventivo vale zero se l'iscrizione è confermata e l'ora è entro la soglia. Conflitti di arrivo, pulizie alla partenza, camera bloccata o soggiorno concluso portano a escalation.

## Dati e metrica

Le esperienze includono contesto, versione, piano, azioni, esito e numero di chiamate. Il collegamento alle correzioni usa `task_id` o `demo_id`. L'analisi raggruppa errori, competenze mancanti ed esiti positivi delle ultime 500 esperienze. Si attiva a richiesta o per scadenza. Le correzioni pendenti dello stesso tipo vengono consolidate dando priorità alla più recente.

Il percorso deterministico misura su 12 esempi sintetici di ottimizzazione quante tariffe rispettano la nuova regola. Prova al massimo `AI_MAX_ITERATIONS` soglie. Il controllo finale è un secondo insieme di scenari che esegue le procedure sul PMS con dati temporanei e `SAVEPOINT`. Comprende un ospite standard, confine orario e oltre soglia, arrivo, pulizie, tariffa diversa e, se disponibile, un caso ricostruito da un'esperienza precedente. I due insiemi sono archiviati come `train` e `evaluation`. Sono test funzionali sintetici, senza stima di generalizzazione statistica.

Il punteggio è la frazione di scenari che restituiscono sia decisione sia importo previsti. Per una modifica ottimizzata occorrono il 100% dei casi superati, nessuna regressione e miglioramento sulla baseline. Per le procedure generiche si verifica la sequenza condizionale e l'eseguibilità degli strumenti. La qualità operativa della regola richiede comunque la revisione dell'hotel.

`draft → learning → candidate → testing → validated → pending_approval → active` descrive il percorso di ottimizzazione. Una versione manuale può passare da draft a testing. Lo storico degli stati transitori è nell'audit. Un rifiuto porta a `rejected`, la sostituzione a `deprecated` e un rollback a `rolled_back` per la versione rimossa. L'attivazione verifica che la baseline sia ancora corrente. Promozione automatica disattivata per default e limitata alle ottimizzazioni a rischio basso in autonomia adattiva sia dell'agente sia della skill.

## Memoria e strategia

Il checkpoint conserva il contesto di lavoro. Le versioni attive e la cronologia costituiscono la memoria procedurale. I riepiloghi episodici sono indicizzati, le conoscenze semantiche sono inserite esplicitamente. Il grafo recupera riferimenti di memoria pertinenti. Le regole attive restano l'unica fonte eseguibile. FTS5 viene rilevato al seed, con ricerca LIKE alternativa. Gli embedding opzionali si applicano alle note semantiche, con coseno Python su un massimo di 1000 note.

`make proof` verifica persistenza, rollback e copia locale. Per un esperimento DSPy/GEPA usare `uv sync --extra optimizer` e avviare il worker con `uv run --extra optimizer python -m app.workers.runner`. In modalità local/gpu inviare una correzione dal task completato, quindi usare **Ottimizza con GEPA** prima del ciclo pianificato. Un processo separato usa il solo endpoint configurato, budget massimo di 32 chiamate alla metrica e timeout. L'output è ammesso solo come soglia discreta verificata. Compatibilità runtime non confermata in questo ambiente. Gli errori lasciano visibile il job fallito.

L'export amministrativo `GET /learning/export` restituisce i soli esempi sintetici delle versioni attive validate. `TrainingAdapter` definisce un confine futuro per TRL, PyTorch, PEFT, LoRA o QLoRA. Nessuna operazione di fine-tuning è inclusa.

## Apprendere una nuova formulazione

Il sistema raggruppa fino a 500 richieste non riconosciute dello stesso hotel e mostra soltanto le frasi idonee. L'operatore sceglie una competenza già attiva. Le parole sono normalizzate per maiuscole, punteggiatura e alcune formule di cortesia italiane. La corrispondenza richiede l'intera espressione risultante. Non si presume una comprensione semantica generale. Sono ammesse da due a dieci parole alfabetiche, al massimo 32 espressioni per competenza. L'operatore deve escludere nomi e contenuti sensibili.

Il worker produce una nuova versione conservando strumenti, regole e permessi della baseline. Prova gli scenari PMS e, per ogni frase, due varianti positive e due controlli negativi. Ripete anche le corrispondenze già approvate. Questo punteggio valuta la regola di riconoscimento e gli effetti PMS sul dataset di test, senza misurare la qualità di un LLM. Le frasi richiedono sempre approvazione umana e sono escluse dall'export dei dati di training. Dopo la promozione il Master può risolvere la corrispondenza esatta prima di interrogare il classificatore. Il checkpoint riporta `routing=approved_expression`. Se manca una corrispondenza viene usato il provider configurato. Una decisione non cambia i permessi di esecuzione.

Per le richieste ospite e di manutenzione il valutatore controlla l'apertura di una sola richiesta e di una sola attività del tipo previsto, legate al soggiorno e alla camera. Le modifiche di prenotazione includono un caso di conflitto in cui la prenotazione deve restare invariata. Gli stessi controlli sugli effetti sono eseguiti durante la transazione dei tool. L'attivazione di una versione invalida le proposte concorrenti valutate sulla precedente baseline. Una correzione pendente per la stessa competenza può essere elaborata al ciclo successivo.
