"""Online snapshot and non-overwriting restore using the SQLite backup interface."""
import argparse
import os
import sqlite3
from pathlib import Path
from app.core.config import cfg
#ok

def snapshot(source: Path, destination: Path):
    if not source.is_file():
        raise FileNotFoundError(source)
    destination.parent.mkdir(exist_ok=True, parents=True)
    os.close(os.open(destination, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
    with sqlite3.connect(source.as_uri()+"?mode=ro", uri=True) as src, sqlite3.connect(destination) as dst:
        src.backup(dst)
        if dst.execute("PRAGMA integrity_check").fetchone()[0] != "ok" or dst.execute("PRAGMA foreign_key_check").fetchone():
            raise ValueError("Invalid snapshot")
        dst.execute("SELECT id FROM hotels LIMIT 1")
    src.close()
    dst.close()
    print(destination)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("operation", choices=["backup", "restore"])
    parser.add_argument("file", type=Path)
    parser.add_argument("--target", type=Path)
    args = parser.parse_args()
    if args.operation == "backup":
        snapshot(cfg.db, args.file.resolve())
    else:
        snapshot(args.file.resolve(), (args.target or cfg.db).resolve())
