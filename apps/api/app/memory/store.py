import json
import math
import re
from typing import Protocol
from app.agents.provider import embed
from app.core.common import encode, now, require
from app.core.config import cfg


class MemoryStore(Protocol):
    def search(self, query: str, kind: str | None, semantic: bool = False) -> list[dict]: ...
    def save(self, kind: str, body: str, source: str) -> dict: ...


def cosine(a, b):
    if not a or not b or len(a) != len(b):
        return 0
    return sum(x*y for x, y in zip(a, b)) / (math.hypot(*a)*math.hypot(*b) or 1)


def has_fts(store):
    return bool(store.first("SELECT name FROM sqlite_master WHERE name='memory_index'"))


def init_fts(store):
    if store.first("SELECT sqlite_compileoption_used('ENABLE_FTS5') AS enabled")["enabled"] and not has_fts(store):
        store.execute("CREATE VIRTUAL TABLE memory_index USING fts5(id UNINDEXED,body)")
        store.execute("INSERT INTO memory_index SELECT id,body FROM memories")


class SQLiteMemory:
    def __init__(self, repo):
        self.repo = repo

    def save(self, kind, body, source, key=None):
        data = {"body": body, "kind": kind, "source": source}
        vector = embed(body) if kind == "semantic" else None
        data["embedding"] = encode(vector) if vector else None
        if key:
            row = self.repo.edit("memories", key, **data)
        else:
            row = self.repo.add("memories", **data)
        if has_fts(self.repo.db):
            self.repo.db.execute("DELETE FROM memory_index WHERE id=?", (row["id"],))
            self.repo.db.execute("INSERT INTO memory_index VALUES (?,?)", (row["id"], body))
        return row

    def remove(self, key):
        self.repo.delete("memories", key)
        if has_fts(self.repo.db):
            self.repo.db.execute("DELETE FROM memory_index WHERE id=?", (key,))

    def expire(self):
        for row in self.repo.db.rows("SELECT id FROM memories WHERE hotel_id=? AND kind IN ('episodic','working') "
                                     "AND created_at<?", self.repo.hotel, now(-86400*cfg.retention_days)):
            self.remove(row["id"])

    def search(self, query="", kind=None, semantic=False):
        tokens = re.findall(r"\w+", query)[:10]
        sql = "SELECT m.* FROM memories m WHERE m.hotel_id=? AND (? IS NULL OR m.kind=?)"
        params = [self.repo.hotel, kind, kind]
        if semantic and tokens:
            vector = embed(query)
            require(vector, "Embeddings locali non configurati", 409)
            rows = self.repo.db.rows(sql+" AND embedding IS NOT NULL LIMIT 1000", *params)
            return sorted(rows, key=lambda x: -cosine(vector, json.loads(x["embedding"])))[:50]
        if tokens and has_fts(self.repo.db):
            sql += " AND m.id IN (SELECT id FROM memory_index WHERE memory_index MATCH ?)"
            params.append(" OR ".join('"'+word+'"*' for word in tokens))
        elif tokens:
            sql += " AND ("+" OR ".join("body LIKE ?" for _ in tokens)+")"
            params.extend("%"+word+"%" for word in tokens)
        return self.repo.db.rows(sql+" ORDER BY created_at DESC LIMIT 100", *params)
