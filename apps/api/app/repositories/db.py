from contextlib import contextmanager
from functools import lru_cache
import sqlite3
from app.core.config import cfg
from app.core.common import uid, now, require


def configure(db):
    db.execute("PRAGMA busy_timeout=10000")
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("PRAGMA journal_mode=WAL")


@lru_cache
def engine():
    from sqlalchemy import create_engine, event
    cfg.db.parent.mkdir(exist_ok=True, parents=True)
    pool = create_engine(cfg.database_url, hide_parameters=True, connect_args={"check_same_thread": False})
    event.listen(pool, "connect", lambda db, _: configure(db))
    return pool


@contextmanager
def transaction(write=True):
    with engine().connect() as conn:
        conn.exec_driver_sql("BEGIN IMMEDIATE" if write else "BEGIN")
        try:
            yield Store(conn.exec_driver_sql)
            conn.commit()
        except BaseException:
            conn.rollback()
            raise


class Store:
    """Only repositories construct SQL identifiers. All data travels as bound parameters."""
    def __init__(self, execute):
        self.execute = execute

    def rows(self, sql, *params):
        cursor = self.execute(sql, tuple(params))
        keys = [col[0] for col in cursor.description] if isinstance(cursor, sqlite3.Cursor) else cursor.keys()
        return [dict(zip(keys, row)) for row in cursor]

    def first(self, sql, *params):
        return next(iter(self.rows(sql, *params)), None)

    def tenant(self, hotel, actor="worker"):
        return Repo(self, hotel, actor)


class Repo:
    def __init__(self, db: Store, hotel: str, actor: str):
        self.db, self.hotel, self.actor = db, hotel, actor

    def all(self, table, *, order="created_at DESC", limit=500, offset=0, **filters):
        clauses = "".join(f" AND {key} IS ?" for key in filters)
        return self.db.rows(f"SELECT * FROM {table} WHERE hotel_id=?{clauses} ORDER BY {order} LIMIT ? OFFSET ?",
                            self.hotel, *filters.values(), limit, offset)

    def one(self, table, **filters):
        return next(iter(self.all(table, limit=1, **filters)), None)

    def get(self, table, key):
        row = self.one(table, id=key)
        require(row, "Risorsa non trovata", 404)
        return row

    def add(self, table, **values):
        key = uid()
        fields = dict(id=key, hotel_id=self.hotel, created_at=now(), **values)
        self.db.execute(f"INSERT INTO {table} ({','.join(fields)}) VALUES ({','.join('?' for _ in fields)})",
                        tuple(fields.values()))
        return self.get(table, key)

    def edit(self, table, key, **values):
        self.get(table, key)
        pairs = ",".join(f"{col}=?" for col in values)
        self.db.execute(f"UPDATE {table} SET {pairs} WHERE id=? AND hotel_id=?",
                        (*values.values(), key, self.hotel))
        return self.get(table, key)

    def delete(self, table, key):
        self.get(table, key)
        self.db.execute(f"DELETE FROM {table} WHERE id=? AND hotel_id=?", (key, self.hotel))

    def audit(self, event, subject):
        self.add("audit_logs", actor=self.actor, event=event, subject=subject)

    def enqueue(self, kind, subject, priority=0):
        job = self.db.first("SELECT * FROM scheduled_jobs WHERE hotel_id=? AND kind=? AND subject=? "
                            "AND state IN ('queued','running')", self.hotel, kind, subject)
        return job or self.add("scheduled_jobs", kind=kind, subject=subject, state="queued",
                               due=now(), priority=priority)
