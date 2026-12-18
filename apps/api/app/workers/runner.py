import json
import logging
import time
from app.agents.graph import run_task, experience
from app.core.common import now, Problem, require
from app.core.config import cfg
from app.evaluation.engine import evaluate
from app.learning.optimizer import optimize, prepare_gepa
from app.learning.gepa_local import propose
from app.learning.teach import cycle
from app.memory.store import SQLiteMemory
from app.repositories import db
from app.workers.health import worker_lock


def schedule(store):
    for policy in store.rows("SELECT * FROM policies WHERE next_cycle<=?", now()):
        repo = store.tenant(policy["hotel_id"])
        SQLiteMemory(repo).expire()
        if cfg.learning_enabled and policy["learning"] == "running" and not policy["stopped"]:
            if not repo.one("learning_cycles", state="queued"):
                cycle(repo)
        repo.edit("policies", policy["id"], next_cycle=now(cfg.learning_interval_seconds))


def claim():
    with db.transaction() as store:
        schedule(store)
        store.execute("UPDATE scheduled_jobs SET state='queued',lease=NULL WHERE state='running' AND lease<=?", (now(),))
        job = store.first(
            "SELECT j.* FROM scheduled_jobs j JOIN policies p ON p.hotel_id=j.hotel_id WHERE "
            "j.state='queued' AND j.due<=? AND p.stopped=0 AND "
            "(j.kind NOT IN ('learn','gepa') OR p.learning='running') "
            "ORDER BY j.priority DESC,j.created_at LIMIT 1", now())
        if job:
            repo = store.tenant(job["hotel_id"])
            return repo.edit("scheduled_jobs", job["id"], state="running", attempts=job["attempts"]+1,
                             lease=now(cfg.job_timeout_seconds))


def fail(job, exc):
    with db.transaction() as store:
        repo = store.tenant(job["hotel_id"])
        current = repo.get("scheduled_jobs", job["id"])
        if current["state"] != "running" or job["lease"] != current["lease"]:
            return
        transient = not isinstance(exc, Problem) or exc.status >= 500
        retry = transient and job["attempts"] < 3
        message = exc.detail if isinstance(exc, Problem) else "Errore interno · "+type(exc).__name__
        repo.edit("scheduled_jobs", job["id"], state="queued" if retry else "failed",
                  error=message, lease=None, due=now(job["attempts"]*2))
        if not retry:
            key = job["subject"]
            if job["kind"] == "task":
                task = repo.get("tasks", key)
                if task["state"] in ("running", "queued"):
                    repo.edit("tasks", key, state="failed", error=message)
                    cp = json.loads(repo.one("task_executions", task_id=key)["checkpoint"])
                    experience(repo, task, "failed", cp | {"error": message})
            elif job["kind"] == "evaluate":
                version = repo.get("skill_versions", key)
                if version["state"] == "candidate":
                    # Preserve the proposal as an editable draft after execution errors.
                    repo.edit("skill_versions", key, state="draft")
                    repo.audit("skill.evaluation_interrupted", key)
            elif job["kind"] in ("learn", "gepa"):
                repo.edit("learning_cycles", key, state="failed", report=json.dumps({"error": message}))
            repo.audit("job.failed", job["id"])


def tick():
    job = claim()
    if not job:
        return False
    try:
        require(job["attempts"] <= 3, "Limite tentativi", 409)
        proposal = None
        if job["kind"] == "task":
            run_task(job)
        if job["kind"] == "gepa":
            with db.transaction(False) as store:
                change_id, samples = prepare_gepa(store.tenant(job["hotel_id"]))
            proposal = change_id, propose(samples)
        with db.transaction() as store:
            repo = store.tenant(job["hotel_id"])
            current = repo.get("scheduled_jobs", job["id"])
            if current["state"] != "running" or current["lease"] != job["lease"]:
                return True
            if job["kind"] == "evaluate":
                evaluate(repo, job["subject"])
            if job["kind"] in ("learn", "gepa"):
                require(cfg.learning_enabled and repo.one("policies")["learning"] == "running")
                optimize(repo, job["subject"], "gepa" if job["kind"] == "gepa" else "deterministic", proposal)
            require(now() < job["lease"], "Timeout job", 408)
            repo.edit("scheduled_jobs", job["id"], state="completed", lease=None, error=None)
    except Exception as exc:
        fail(job, exc)
    logging.info(json.dumps({"job": job["id"], "kind": job["kind"], "attempt": job["attempts"]}))
    return True


def main():
    logging.basicConfig(format="%(message)s", level=cfg.log_level)
    with worker_lock() as signal_ready:
        with db.transaction() as store:
            store.execute("UPDATE scheduled_jobs SET lease=? WHERE state='running'", (now(),))
        while True:
            signal_ready()
            if not tick():
                time.sleep(cfg.job_poll_interval_seconds)


if __name__ == "__main__":
    main()
