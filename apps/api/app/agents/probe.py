"""Small inference test with synthetic inputs. No hotel, guest or database access."""
import json
from time import monotonic

from app.agents.provider import embed, provider
from app.agents.routing import ALIASES
from app.core.common import Problem, require
from app.core.config import cfg


def probe():
    require(cfg.ai_provider != "demo", "La demo non esegue inferenza. Seleziona local o gpu.", 409)
    model = provider()
    require(model.health(), "Modello assente da /v1/models o server non raggiungibile.", 503)
    started = monotonic()
    checks = [
        ("Posso fare il late check-out alle 14?", "late_checkout"),
        ("Vorrei altri asciugamani in camera", "guest_request"),
        ("Vorrei modificare la mia prenotazione", "change_booking"),
    ]
    for request, expected in checks:
        require(model.classify(request, ALIASES) == expected,
                f"Classificazione errata per {expected}. Verifica template e budget di token.", 502)
    vector = embed("Orario di partenza dell’hotel")
    return {
        "provider": cfg.ai_provider,
        "model": cfg.model,
        "classifications": len(checks),
        "embedding_dimensions": len(vector) if vector else None,
        "elapsed_seconds": round(monotonic() - started, 2),
    }


if __name__ == "__main__":
    try:
        print(json.dumps(probe(), ensure_ascii=False))
    except Problem as error:
        raise SystemExit(error.detail) from None
