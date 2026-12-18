# Sicurezza operativa

Questa release è destinata a dati sintetici e rete locale. Non è certificata e non dichiara conformità GDPR.

| Operazione | Viewer | Operator | Hotel Admin | Platform Admin |
|---|---|---|---|---|
| Lettura dati hotel e audit | Sì | Sì | Sì | Sì |
| Task, dimostrazioni, feedback, PMS ordinario | No | Sì | Sì | Sì |
| Promozione, rollback, decisioni e stop | No | No | Sì | Sì |
| Gestione membri e policy hotel | No | No | Sì | Sì |

Gli amministratori devono appartenere alla struttura selezionata. Il seed crea il solo platform admin iniziale. Il cambio di ruolo non consente l'autoassegnazione o l'elevazione a platform admin. Le sessioni usano token opachi casuali di cui viene salvato il digest, scadenza, cookie HttpOnly e SameSite Strict. Per produzione è forzato Secure. Usare TLS. Il rate limit è in memoria per processo. L'origine è configurata e le scritture richiedono JSON e token CSRF.

Le skill non contengono codice eseguibile. Ogni strumento deve far parte sia del registro sia dei permessi dell'agente. Il livello effettivo dei task è il minimo fra Master, specialista e skill. I livelli 0 e 1 osservano o consigliano, il 2 richiede approvazione, 3 e 4 operano entro i limiti. Le azioni agentiche sensibili richiedono comunque approvazione. Le funzioni amministrative non sono strumenti del modello. Pagamenti, rimborsi, invio reale di messaggi e gestione di tariffe commerciali sono esclusi. La modifica del preventivo simulato è amministrativa.

I contenuti esterni e i testi sono trattati come dati. Il filtro intercetta alcuni pattern comuni di segreti e prompt injection. Non copre ogni forma di manipolazione. L'output del provider viene ristretto agli intenti ammessi. Parametri del PMS, condizioni, tool e approvazioni sono verificati da codice. Non inserire dati personali, credenziali o testi riservati in alcun campo libero. Non vengono memorizzati ragionamenti privati del modello. La UI registra solo azioni esplicite durante la dimostrazione.

Usare **Impostazioni → Arresto di emergenza** per sospendere l'acquisizione di job e le nuove azioni agentiche. Un'operazione già confermata non viene annullata. Dopo aver verificato la coda, annullare i task pendenti non desiderati prima del riavvio. I dati persistono in chiaro sul filesystem. Proteggere la directory con permessi locali, cifratura del disco, backup protetti e accessi separati. La retention copre le memorie episodiche e di lavoro indicizzate, con cancellazione manuale delle memorie. Lo storico di esperienze, checkpoint, audit e prenotazioni resta nel database. Servono politiche di cancellazione più ampie prima di usare dati reali.

Per l'hardening servono segregazione di rete dei servizi AI, gestione delle chiavi, revoca centralizzata, rotazione credenziali, protezione del proxy, test indipendenti e monitoraggio. Riferimenti per la revisione [OWASP Session Management](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html) e [OWASP CSRF](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html).
