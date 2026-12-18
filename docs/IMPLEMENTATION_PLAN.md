# Piano di implementazione

1. Preparare repository, configurazione e verifica offline dei runtime.
2. Modellare tenant, utenti, PMS, agenti, procedure, esperienze e coda in SQLite con migrazione iniziale.
3. Esporre servizi autenticati, tool tipizzati, provider locali e grafo ripristinabile.
4. Registrare dimostrazioni e memorie. Estrarre regole, confrontare baseline e candidata, approvare e ripristinare.
5. Collegare worker, scheduler e console Next.js in italiano attraverso OpenAPI.
6. Provare il caso di late check-out prima e dopo riavvio, i confini di autorizzazione e i conflitti nel PMS.
7. Documentare esecuzione, vincoli verificati, manutenzione, licenze e percorso verso la produzione.

Il primo criterio di accettazione è una variazione misurabile e durevole del preventivo per gli ospiti fedeli, senza regressioni sui casi ordinari e sui conflitti di camera.

## Trasferimento sulla workstation

1. Verificare prerequisiti, dipendenze da rete e isolamento del runtime.
2. Controllare coda, database, modello e connessione della console al backend.
3. Automatizzare il collaudo con dati temporanei e riavvio di API e worker. Separare le prove deterministiche dai controlli sul modello reale.
4. Preparare sorgenti trasferibili senza credenziali, pesi o dati. Registrare risultati e prove ancora da eseguire sulla GPU.
