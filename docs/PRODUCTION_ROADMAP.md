# Percorso alla distribuzione commerciale

## Prima di un pilota

- Risolvere e versionare i lockfile. Eseguire CI, build, prove browser e verifica delle licenze transitive. Preparare SBOM e immagini riproducibili.
- Qualificare separatamente vLLM e llama.cpp. Conservare revisioni, requisiti GPU, latenza e throughput osservati. Ripetere i test su italiano, richieste ambigue e input fuori dominio.
- Aggiungere gestione completa del ciclo di vita dell'utente, recupero credenziali, revoca sessioni, autenticazione forte e Keycloak self-hosted. Verificare l'isolamento al livello DB e negli export.
- Introdurre regole di retention anche per checkpoint, log, esperienze e backup, audit append-only, vault locale, TLS, test di sicurezza e valutazione privacy. Definire ruoli e basi giuridiche prima di trattare dati di ospiti reali.

## Storage e disponibilità

1. Rifattorizzare SQL specifico di SQLite, placeholder e aggregazioni. Creare revisioni Alembic per UUID e timestamp nativi PostgreSQL, vincoli di esclusione temporale e policy per tenant. Copiare in staging e confrontare conteggi, relazioni e scenari di ripristino.
2. Sostituire FTS5 e la similarità Python con ricerca testuale PostgreSQL e pgvector dietro MemoryStore. Registrare modello e dimensione di ogni embedding, reindicizzare e confrontare il recupero.
3. Coordinare più consumer con claim transazionali, fencing e outbox. Usare eventualmente Valkey per rate limiting e cache. Adottare Temporal se le integrazioni richiedono workflow durevoli distribuiti.
4. Introdurre object storage separato per allegati ed export, backup cifrati automatici, replica e test periodici di disaster recovery con RPO e RTO concordati.
5. Preparare distribuzione on-premise e profili SaaS distinti. Valutare Kubernetes e alta disponibilità solo dopo aver eliminato la dipendenza dal lock sul volume locale.

## Estensioni del prodotto

Sviluppare i connettori PMS in sandbox autorizzate con mapping, riconciliazione, deduplicazione, controllo delle quote e conferme per ogni azione esterna. Ampliare i valutatori di dominio prima di abilitare promozioni automatiche. Integrare Langfuse self-hosted con campi minimizzati e metriche di qualità per struttura. Aggiungere billing SaaS e limiti per tenant. Valutare server GPU dedicati e, solo su dataset validati e autorizzati, addestramento offline TRL/PEFT con confronti indipendenti e rollback del modello.
