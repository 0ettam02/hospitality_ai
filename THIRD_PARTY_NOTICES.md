# Componenti di terze parti

Il codice applicativo di Hospitality AI OS rimane riservato. Le licenze qui elencate riguardano software e modelli di terzi. I pesi non sono inclusi nella distribuzione. L'inventario è preliminare fino alla risoluzione delle dipendenze transitive e alla raccolta di LICENSE, NOTICE e attribuzioni delle build distribuite.

| Componente | Licenza indicata dal progetto |
|---|---|
| Python | PSF License |
| FastAPI, Pydantic, Pydantic Settings, SQLAlchemy, Alembic, pytest | MIT |
| [argon2-cffi](https://pypi.org/project/argon2-cffi/25.1.0/), [LangGraph](https://github.com/langchain-ai/langgraph), [DSPy](https://pypi.org/project/dspy/3.0.4/), [GEPA](https://github.com/gepa-ai/gepa) | MIT |
| Starlette, Uvicorn, HTTPX | BSD-3-Clause |
| [swagger-ui-bundle 1.1.0](https://pypi.org/project/swagger-ui-bundle/1.1.0/) e Swagger UI, asset serviti localmente | Apache-2.0 |
| [SQLite](https://sqlite.org/copyright.html) | Pubblico dominio |
| uv e Ruff | uv offre Apache-2.0 o MIT, Ruff MIT |
| Node.js, Next.js, React, React DOM, React Is | MIT per i progetti principali. Node include ulteriori componenti |
| Tailwind CSS, [shadcn/ui](https://github.com/shadcn-ui/ui/blob/main/LICENSE.md), Radix Slot, CVA | MIT per Tailwind, shadcn e Radix. CVA Apache-2.0 |
| Recharts, TanStack Query, React Hook Form, Hook Form Resolvers, Zod, ESLint, Prettier | MIT |
| [Lucide](https://lucide.dev/license) | ISC con porzioni Feather MIT |
| TypeScript, Playwright, vLLM, Docker Engine e Docker Compose | Apache-2.0 per i progetti principali |
| llama.cpp | MIT |
| libsodium, usato solo per la verifica offline | ISC |
| Git, strumento di sviluppo esterno | GPL-2.0 |
| [Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B) | Apache-2.0 |
| [Qwen3-4B-Instruct-2507](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507) | Apache-2.0 |
| [Qwen3-Embedding-0.6B](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B) | Apache-2.0 |
| [Qwen3-14B](https://huggingface.co/Qwen/Qwen3-14B), solo per la prova facoltativa con il modello già installato | Apache-2.0 per i pesi originali. Verificare la variante locale |

Il percorso Docker usa il motore Linux e il plugin Compose. Il pacchetto sorgente non include Docker Desktop, driver GPU, CUDA, runtime di inferenza, modelli o browser. Le build in container usano immagini Python e Node su Debian con componenti soggetti alle rispettive licenze. L'opzione browser installa Chromium tramite Playwright. L'uso di una GPU richiede una verifica delle licenze di hardware, driver e librerie del fornitore. Il percorso CPU con llama.cpp evita la necessità di un runtime GPU.

Il componente Button adatta il modello di composizione shadcn/ui, Copyright (c) 2023 shadcn, [testo MIT](https://github.com/shadcn-ui/ui/blob/main/LICENSE.md). Per redistribuire pacchetti, immagini di base, varianti quantizzate o adapter, controllare le licenze incluse in ciascun artefatto e conservare gli avvisi applicabili. Questo documento non è una certificazione legale.
