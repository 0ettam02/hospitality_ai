# Dimostrazione ripetibile

Usare un database demo iniziale, il primo hotel e il profilo amministrativo. Per ripetere senza alterare un database esistente usare `make proof` oppure configurare un altro file SQLite prima del seed.

1. In **AI Command Center** scegliere **Late check-out**, prenotazione `HA101`, ora 14. Inviare e attendere il completamento. Aprire le chiamate per vedere la ricerca della prenotazione, disponibilità, calendario pulizie e preventivo di 30 €. Il valore è un preventivo simulato.
2. In **Teach Mode** scegliere Reception, competenza Late check-out e `HA101`. Avviare. Usare **Esegui e registra** quattro volte, annotando i motivi. Ogni pulsante invoca un'azione PMS visibile. Confermare la soglia di gratuità alle 14 per i fidelizzati.
3. Premere **Concludi e valuta**. In **Apprendimento** controllare coda, ciclo, feedback e punteggi per soglia. La versione successiva deve apparire in **Competenze**.
4. Espandere i test. La v1 deve fallire almeno il caso fedeltà. Le prenotazioni in conflitto devono continuare a richiedere intervento. Prima dell'approvazione il preventivo rimane 30 €.
5. In **Competenze** premere **Approva e attiva** oppure aprire **Approvazioni**. La decisione richiede un amministratore.
6. Inviare “Late check-out” alle 14 per `HA103`, altro fidelizzato. Verificare v2 e 0 €. Ripetere per `HA102`, ospite standard, e verificare 30 €.
7. Riavviare con Ctrl+C e `make dev` o `docker compose down` e `docker compose up`. Aprire **Memoria** e cercare `HA103`. Ripetere il task. Il valore per `HA101` deve essere ancora 0 €.
8. In **Panoramica** confrontare le barre e le attività. In **Competenze** usare **Ripristina v1** per verificare il ritorno a 30 €. Lo storico rimane consultabile.

## Altri percorsi

- Creare una prenotazione in **Hotel PMS** con codice nuovo, camera 201, ospite sintetico e date libere. Invocare “Modifica prenotazione” indicando una nuova partenza. Provare una sovrapposizione per verificare il rifiuto.
- Inviare “Richiesta ospite” con dettaglio “Due asciugamani”. Verificare **Hotel PMS → Richieste** e **Pulizie**, poi chiudere le attività.
- Per acquisire una procedura inedita scegliere **Teach Mode → Guest Experience → Nuova procedura**. Obiettivo “Kit benvenuto”. Eseguire `create_housekeeping_task` con “Porta il kit”, registrare il motivo, impostare come trigger “Kit benvenuto”, concludere, verificare i test e approvare. Inviare ora il trigger per una prenotazione diversa. Autorizzare l'azione in **Approvazioni** poiché le nuove skill partono dal livello 2.
- Cambiare hotel in alto. Le competenze, le memorie e le modifiche della prima struttura non vengono trasferite.

## Laboratorio guidato da terminale

Eseguire `make demo-offline` su questo Mac. Il laboratorio usa solo il database sintetico `data/laboratorio/demo.db`. Le approvazioni vengono richieste a chi usa il terminale. Nessuna password viene mostrata. Il menu indica versione attiva per ogni procedura, cicli e decisioni da prendere.

| Scelta | Come provarla |
|---|---|
| 1 · Invia richiesta | Premere Invio per usare “Late check-out”, HA101, ore 14. La v1 calcola 30 €. |
| 2 · Insegna late check-out | Accettare la soglia 14 e la motivazione oppure inserirne altre. Le quattro verifiche vengono eseguite nel PMS simulato. |
| 4 · Esamina e approva | Scegliere la proposta per numero. Digitare `APPROVA` o `RIFIUTA`. Invio rimanda la decisione. |
| 1 · Ripeti | Richiedere il preventivo per HA103 e HA102. Verificare che il beneficio valga solo per il fidelizzato. |
| 0 · Salva ed esci | Riaprire con lo stesso comando. La procedura rimane nel file di laboratorio. |
| 6 · Ripristina | Scegliere la v1 di Late check-out e digitare `RIPRISTINA`. |
| 7 · Cambia hotel | Passare a Villa Levante per verificare l'isolamento. |
| 8 · Report | Esportare i risultati della struttura selezionata. Su macOS, per la prima struttura, usare `open data/laboratorio/risultati-1.html`. |

### Insegnare una frase sconosciuta

1. Dal menu **1** inviare “Vorrei biancheria in camera” per HA101. Il primo tentativo produce un'esperienza fallita se la frase non è già attiva.
2. Scegliere **3**, selezionare la frase, associarla a **Richiesta ospite** e spiegare la scelta. Il laboratorio avvia il ciclo e misura la candidata. Nella console web le azioni corrispondenti sono **Apprendimento → Richieste non riconosciute → Associa frase → Avvia ciclo**.
3. Dal menu **4** verificare scenari e strumenti. Digitare `APPROVA`.
4. Dal menu **1** inviare “Biancheria in camera, grazie!” per HA102. Il menu **5** mostra la richiesta completata e l'attività di pulizia. Dopo il rollback dal menu **6**, la frase torna a non essere riconosciuta.

### Riprendere Teach Mode nella console web

Dopo un passaggio usare **Salva ed esci** oppure ricaricare la pagina. In **Teach Mode → Dimostrazioni in corso** scegliere **Riprendi**. I risultati e le motivazioni provengono dal database. **Correggi annotazione** modifica la motivazione e, per i passaggi non obbligatori, la condizione. Le operazioni PMS non vengono ripetute. L'annullamento termina la registrazione e conserva gli effetti già confermati.
