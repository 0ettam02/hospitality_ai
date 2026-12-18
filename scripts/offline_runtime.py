"""Explicit, process-local adapters for the disconnected lab and the offline checks only."""
import ctypes
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from app.agents import graph
from app.auth import security
from app.core.config import cfg
from app.repositories import db


@contextmanager
def transaction(write=True):
    connection = sqlite3.connect(cfg.db, check_same_thread=False)
    try:
        db.configure(connection)
        with connection:
            connection.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield db.Store(connection.execute)
    finally:
        connection.close()


def migrate():
    with transaction() as store:
        for statement in Path("apps/api/alembic/versions/v001.sql").read_text().split(";"):
            if statement.strip():
                store.execute(statement)
        store.execute("PRAGMA user_version=1")


def direct(step, start):
    state = {"index": start, "stopped": False}
    while not state["stopped"] and state["index"] < len(graph.NODES):
        state = step(state)


class SodiumHasher:
    def __init__(self):
        self.lib = ctypes.CDLL(os.environ["LIBSODIUM"])
        if self.lib.sodium_init() < 0:
            raise RuntimeError("Errore di inizializzazione libsodium")

    def hash(self, password):
        buf = ctypes.create_string_buffer(128)
        pwd = password.encode()
        status = self.lib.crypto_pwhash_str_alg(
            buf, pwd, ctypes.c_ulonglong(len(pwd)), ctypes.c_ulonglong(3),
            ctypes.c_size_t(65536 * 1024), 2,
        )
        if status != 0 or not buf.value.startswith(b"$argon2id$"):
            raise RuntimeError("Argon2id non disponibile")
        return buf.value.decode()

    def verify(self, hashed, password):
        pwd = password.encode()
        return self.lib.crypto_pwhash_str_verify(hashed.encode(), pwd, ctypes.c_ulonglong(len(pwd))) == 0


def install():
    if cfg.ai_provider != "demo":
        raise RuntimeError("Adattatori offline riservati alla modalità demo")
    security.hasher = SodiumHasher
    db.transaction = transaction
    graph.run_graph = direct
