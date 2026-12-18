# Istruzioni per lo sviluppo

- Operare dalla radice con Python 3.12 e Node.js 22.14+. Usare uv per Python e npm in apps/web. Inizializzare con `make setup` in un ambiente con accesso ai registri. Conservare i lockfile risultanti.
- Mantenere il monolite modulare. Le route traducono richieste HTTP, i servizi realizzano i casi d'uso e il repository delimita tenant e transazioni. Nomi sorgente in inglese, interfaccia e documentazione in italiano.
- Nuove tabelle di hotel richiedono ID, FK composte, indici, migrazione e prove di isolamento. Mai concatenare input non attendibili agli identificativi SQL. Non riscrivere una revisione distribuita.
- Ogni nuovo tool richiede schema, permessi, idempotenza, rischio, audit, scenari di successo e conflitto. Le skill non possono modificare codice, ruoli o policy. Conservare checkpoint ed effetti in una singola transazione locale.
- Vietare fallback impliciti. Tenere pesi e segreti fuori dal repository. Non inviare dati a servizi esterni e non registrare credenziali o ragionamenti privati. Usare fixture sintetiche.
- Aggiornare i tipi con `make types` dopo modifiche alle API. Verificare `make test proof lint`, `npm --prefix apps/web run build` e `make e2e` su un database demo dedicato. Applicare `make format`. Il percorso offline è descritto in docs/VERIFICATION.md e non sostituisce i controlli dell'integrazione completa.
- Non dichiarare un test superato senza averlo eseguito. Registrare ipotesi e limiti in docs. Evitare push e operazioni distruttive senza autorizzazione.
