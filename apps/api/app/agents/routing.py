"""Approved phrase rules and the catalog visible to the intent classifier."""
import re
import unicodedata

from app.core.common import require
from app.schemas.actions import Procedure

MISSING = "Nessuna competenza per la richiesta"
ALIASES = {
    "late_checkout": ["late check out", "late checkout", "partenza tardiva", "posticipare il check out"],
    "change_booking": ["modifica prenotazione", "sposta prenotazione", "cambia camera"],
    "guest_request": ["asciugamani", "richiesta ospite", "pulizia", "cuscino"],
    "maintenance": ["guasto", "manutenzione"],
}


def normalize(request: str) -> str:
    text = unicodedata.normalize("NFKC", request).casefold()
    text = " ".join(re.findall(r"\w+", text))
    text = re.sub(r"^(?:(?:per favore|vorrei|potrei avere|buongiorno) )+", "", text)
    return re.sub(r"(?: (?:per favore|grazie))+$", "", text)


def expression(request: str) -> str:
    value = normalize(request)
    words = value.split()
    require(2 <= len(words) <= 10 and len(value) <= 90 and all(w.isalpha() for w in words),
            "Usa da due a dieci parole senza codici, numeri o dati dell’ospite", 422)
    return value


def catalog(repo) -> dict[str, Procedure]:
    rows = repo.db.rows(
        "SELECT v.spec FROM skill_versions v WHERE v.hotel_id=? AND v.state='active'", repo.hotel
    )
    specs = [Procedure.model_validate_json(row["spec"]) for row in rows]
    return {s.intent: s for s in specs}


def options(specs):
    return {key: [spec.trigger, *ALIASES.get(key, [])] for key, spec in specs.items()}


def learned_intent(request: str, specs) -> str | None:
    phrase = normalize(request)
    matches = [key for key, spec in specs.items() if phrase in spec.expressions]
    require(len(matches) <= 1, "Frase associata a più competenze", 409)
    return matches[0] if matches else None


def verify_routes(specs):
    owners = {}
    for key, spec in specs.items():
        phrases = [normalize(spec.trigger), *(normalize(x) for x in ALIASES.get(key, []))]
        for value in spec.expressions:
            require(expression(value) == value, "Frase non normalizzata", 422)
            phrases.append(value)
        for phrase in phrases:
            require(phrase and owners.setdefault(phrase, key) == key,
                    "Frase già associata a un’altra competenza", 409)
