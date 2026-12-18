# Changelog

## 0.1.0 · sviluppo locale

- Prima implementazione della console italiana, API v1, SQLite multi-hotel, sessioni e worker persistente.
- PMS sintetico, strumenti autorizzati, modalità demo e provider locali.
- Dimostrazioni, feedback, valutazioni con confronto, approvazioni e rollback.
- Prove offline di persistenza e snapshot. La validazione completa dello stack è in sospeso.

## 0.2.0 · laboratorio offline e apprendimento dalle esperienze

- Associazione di richieste fallite a una procedura esistente, test di riconoscimento, decisione umana e rollback.
- Ripresa, correzione e annullamento delle sessioni Teach Mode con controlli sull'autore e sull'ordine delle verifiche.
- Verifiche degli effetti PMS, invalidazione delle approvazioni superate e confronto dei casi nella console.
- Laboratorio guidato `make demo-offline` ed esportazione locale del report HTML.

## In preparazione · trasferimento su workstation

- Diagnostica del worker e del provider, controllo delle risposte di inferenza, documentazione API con asset locali.
- Launcher Compose con primo collaudo isolato, persistenza dopo il riavvio e modalità senza pull. Test nel browser opzionale.
- Avvio vLLM o llama.cpp da file già presenti, test sintetico per classificazione ed embedding, pacchetto sorgente con checksum.
