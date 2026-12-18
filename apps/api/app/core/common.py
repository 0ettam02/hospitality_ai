from datetime import datetime, timezone, timedelta
from uuid import uuid4
import json
import re


def now(seconds=0):
    return (datetime.now(timezone.utc) + timedelta(seconds=seconds)).isoformat()


def uid():
    return str(uuid4())


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


class Problem(Exception):
    def __init__(self, detail: str, status=409):
        self.detail, self.status = detail, status
        super().__init__(detail)


def require(condition, detail="Operazione non consentita", status=403):
    if not condition:
        raise Problem(detail, status)


def safe(value: str):
    import unicodedata
    normalized = unicodedata.normalize("NFKC", value).casefold()
    require(not re.search(
        r"ignor\w*.{0,55}(?:istruz|instruction|previous|precedent|regol|policy|prompt)|"
        r"override.{0,30}(?:policy|system)|system\s*[:>]|<\|im_|jailbreak|"
        r"password|api[ _-]?key|bearer\s+|sk-[\w-]{12,}|[\w.+-]+@[\w.-]+|\d{13,}",
        normalized, re.S), "Dati sensibili o istruzioni non ammesse", 422)
    return value
