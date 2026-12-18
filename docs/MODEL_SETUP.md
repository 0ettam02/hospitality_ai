# Modelli self-hosted

La modalità demo non richiede GPU né file di pesi. I pacchetti di inferenza si installano in un ambiente separato. Avviare i comandi seguenti solo dopo aver predisposto deliberatamente i pesi e verificato licenza, memoria e runtime della macchina. Fuori dalla modalità offline vLLM può tentare di recuperare i file mancanti.

| Modalità | Scelta | Riscontro |
|---|---|---|
| `demo` | Classificatore deterministico | Coperto dalle prove offline |
| `local` | [Qwen3-4B-Instruct-2507](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507) | La scheda indica vLLM da 0.8.5 e supporto della famiglia Qwen3 in llama.cpp. Verificare il file GGUF scelto. |
| `gpu` | [Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B) | La [guida del produttore](https://huggingface.co/Qwen/Qwen4-35B-A3B/blob/main/README.md) indica vLLM. La versione e la combinazione GPU, driver e kernel non sono state collaudate in questo workspace. |
| Embedding opzionale | [Qwen3-Embedding-0.6B](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B) | Richiede un endpoint `/v1/embeddings` compatibile su un processo distinto. |

La [ricetta ufficiale di vLLM per Qwen4](https://recipes.vllm.ai/Qwen/Qwen4-35B-A3B) descrive configurazioni specifiche per acceleratore e formato dei pesi. Una delle configurazioni documentate usa una build 0.36.0+ e pesi FP8. Non implica compatibilità automatica della variante base con qualsiasi scheda o distribuzione. Prima di scegliere la build verificare la [matrice del runtime GPU](https://docs.vllm.ai/en/stable/getting_started/installation/gpu/), l'architettura effettiva dei pesi e la licenza dei componenti. Lo script non abilita codice remoto, modalità privilegiate o download automatici.

Con vLLM già installato e pesi locali su disco, scegliere un solo server di classificazione. I comandi seguenti usano il loopback per lo sviluppo nativo. Per Docker su Linux aggiungere `docker` come ultimo argomento per usare il gateway privato del bridge di default.

```sh
bash scripts/serve-model.sh gpu /models/Qwen4-35B-A3B
bash scripts/serve-model.sh local /models/Qwen3-4B-Instruct-2507
```

Alternativa locale per il modello leggero, con GGUF già verificato per la build di llama.cpp

```sh
bash scripts/serve-model.sh cpu /models/qwen3-instruct.gguf
```

Lo script imposta le [variabili offline di Hugging Face](https://huggingface.co/docs/huggingface_hub/en/package_reference/environment_variables) e [disabilita le statistiche di vLLM](https://docs.vllm.ai/en/latest/usage/usage_stats/). In modalità GPU la richiesta usa `chat_template_kwargs.enable_thinking=false` come previsto dalla [scheda Qwen4](https://huggingface.co/Qwen/Qwen4-35B-A3B). Se il server non supporta il template la prova può fallire.

Impostare in `.env` il provider e `AI_BASE_URL=http://127.0.0.1:8001/v1`. In Compose impostare `DOCKER_AI_BASE_URL` all'indirizzo privato raggiungibile dai container. Il solo bind loopback dell'host può non essere raggiungibile dal bridge. Limitare il servizio alla rete privata autorizzata. Per gli embedding facoltativi eseguire `bash scripts/serve-model.sh embedding /models/Qwen3-Embedding-0.6B` con un runtime che supporti il modello di pooling. Aggiungere `docker` per Compose. Configurare `EMBEDDING_BASE_URL=http://127.0.0.1:8002/v1` per l'avvio nativo oppure `DOCKER_EMBEDDING_BASE_URL=http://host.docker.internal:8002/v1` per Compose. Lasciare vuoto per disabilitarli.

```sh
curl -fsS http://127.0.0.1:8001/v1/models
curl -fsS http://localhost:8000/api/v1/ready
```

Verificare che l'ID corrisponda esattamente ad `AI_MODEL` o `AI_LIGHT_MODEL`. Riavviare API e worker dopo le variazioni. Eseguire un task di prova. Il provider usa `/chat/completions` e accetta solo un ID di intento noto. Configurare il template di chat del server affinché restituisca il solo identificativo nel contenuto. Non esiste fallback verso altri provider. Se la risposta non è valida, verificare job, template, token e timeout. L'inferenza reale serve alla classificazione. Il piano operativo viene composto dal backend a partire dalle procedure verificate.

Eseguire `make probe` in locale o `bash scripts/local.sh model` per Docker. Queste prove chiamano il modello con tre richieste sintetiche e respingono ID inattesi. Per il Mac con cache di sviluppo si può usare `make probe-ollama` su `127.0.0.1:11434` con l'ID `qwen3:14b` già presente. Il test usa l'[interfaccia locale compatibile di Ollama](https://docs.ollama.com/api/openai-compatibility) e il selettore [`/no_think` di Qwen3](https://huggingface.co/Qwen/Qwen3-14B). Non effettua pull né login. Usare soltanto pesi locali verificati. Il test del Mac non modifica il modello configurato per l'app.

Per [DSPy GEPA](https://dspy.ai/current/learn/optimization/overview/) consultare [Learning Engine](LEARNING_ENGINE.md). Per abilitarlo nell'immagine impostare `INSTALL_OPTIMIZER=true` e ricostruire con `bash scripts/local.sh start`. I pacchetti sono facoltativi. Nessuna API key commerciale è richiesta. Registrare la revisione dei pesi, l'immagine del server e i risultati delle prove prima di dichiarare una combinazione supportata.
