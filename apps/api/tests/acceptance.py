"""HTTP test used only with a fresh, isolated Compose project or a test fixture."""
import json
import os
import sys
import time
from uuid import uuid4

import httpx
from app.core.config import cfg


def check(ok, message):
    if not ok:
        raise RuntimeError(message)


def wait_for(read, timeout=90, interval=0.5):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        value = read()
        if value:
            return value
        time.sleep(interval)
    raise RuntimeError("Timeout durante il controllo di " + read.__name__)


def online(client):
    def services():
        try:
            page = client.get("/")
            status = client.get("/api/v1/ready?strict=true")
            if status.status_code == 200 and page.status_code == 200 and "_next/" in page.text:
                data = status.json()
                if data["ready"]:
                    return data
        except (httpx.HTTPError, ValueError):
            return None
    status = wait_for(services)
    with httpx.Client(base_url="http://api:8000", trust_env=False, timeout=5) as api:
        for path in ("/docs", "/docs/swagger-ui-bundle.js", "/docs/swagger-ui.css", "/openapi.json"):
            api.get(path).raise_for_status()
    check(status["provider"] == cfg.ai_provider and status["model"] == cfg.model,
          "Il worker e le API hanno configurazioni diverse")
    print(json.dumps(status, ensure_ascii=False))
    return status


def exercise(client, password, phase, advance=lambda: None):
    def get(path):
        result = client.get("/api/v1" + path)
        result.raise_for_status()
        return result.json()

    def post(path, **body):
        result = client.post("/api/v1" + path, json=body)
        result.raise_for_status()
        return result.json()

    def submit(request, reference, **kwargs):
        task = post("/tasks", request=request, reference=reference, token=str(uuid4()), **kwargs)

        def completed():
            advance()
            row = get("/tasks/" + task["id"])
            if row["state"] in {"queued", "running"}:
                return None
            check(row["state"] == "completed", "Task fallito o sospeso")
            return row
        row = wait_for(completed)
        check(len(row["steps"]) == 11 and row["calls"], "Esecuzione incompleta")
        check(get("/jobs/" + task["job_id"])["kind"] == "task", "Job assente")
        return row

    def quote(reference, expected):
        row = submit("Late check-out", reference)
        fee = json.loads(row["result"])["fee"]
        check(fee == expected, f"Preventivo errato per {reference}")
        return row

    client.headers["Origin"] = "http://localhost:3000"
    identity = post("/auth/login", email="admin@hotel.test", password=password)
    client.headers["X-CSRF-Token"] = identity["csrf"]
    hotels = get("/hotels")
    check(len(hotels) == 2, "Seed incompleto")
    client.headers["X-Hotel-ID"] = hotels[0]["id"]
    skill = next(x for x in get("/skills") if x["intent"] == "late_checkout")
    path = "/skills/" + skill["id"]
    versions = get(path + "/versions")
    if phase == "teach":
        check(len(versions) == 1 and not get("/tasks"), "Serve un database di collaudo vuoto")
        task = quote("HA101", 30)
        client.headers["X-Hotel-ID"] = hotels[1]["id"]
        check(client.get("/api/v1/tasks/" + task["id"]).status_code == 404, "Isolamento assente")
        client.headers["X-Hotel-ID"] = hotels[0]["id"]
        demo = post("/demonstrations", reference="HA101", department="reception",
                    goal="Premio fedeltà", skill_id=skill["id"])
        session = "/demonstrations/" + demo["id"]
        for step in json.loads(versions[0]["spec"])["steps"]:
            post(session + "/steps", action=step, params={"reference": "HA101"},
                 reason="Verifica soggiorno", token=str(uuid4()))
        post(session + "/finish", trigger="Late check-out", rule={"free_until": 14, "reason": "Fedeltà"})

        def evaluated():
            advance()
            return get("/evaluations")
        evaluation = wait_for(evaluated)[0]
        check(evaluation["score"] == 1 and evaluation["score"] > evaluation["previous"],
              "Miglioramento non dimostrato")
        check(get(path + "/versions")[0]["state"] == "pending_approval", "Approvazione mancante")
        quote("HA101", 30)
        post(path + "/activate", version_id=evaluation["version_id"])
        quote("HA103", 0)
        result = {"baseline": evaluation["previous"], "score": evaluation["score"],
                  "cases": len(json.loads(evaluation["report"]))}
    else:
        check(phase == "restart" and len(versions) == 2 and versions[0]["state"] == "active"
              and versions[0]["version"] == 2, "v2 assente dopo riavvio")
        check(len(get("/experiences")) == 3 and get("/memories?q=HA103"), "Memoria assente")
        quote("HA101", 0)
        quote("HA102", 30)
        post(path + "/rollback", version_id=versions[1]["id"])
        quote("HA101", 30)
        submit("Richiesta ospite", "HA101", body="Due asciugamani")
        check(len(get("/pms/housekeeping")) == 1, "Nessuna attività PMS")
        metrics = get("/analytics")
        check(metrics["states"]["completed"] == 7, "Metriche incoerenti")
        result = {"tasks": metrics["states"]["completed"], "rollback": True}
    post("/auth/logout")
    return result


def main(phase):
    with httpx.Client(base_url="http://web:3000", timeout=10, trust_env=False) as client:
        status = online(client)
        if phase == "status":
            return
        check(os.getenv("HOS_ACCEPTANCE") == "1" and cfg.db.name == "acceptance.db"
              and phase in {"teach", "restart"} and status["provider"] == "demo" and status["fts5"],
              "Collaudo consentito solo nel progetto temporaneo dedicato con FTS5")
        password = (cfg.db.parent / "initial-password").read_text().strip()
        print(json.dumps(exercise(client, password, phase)))


if __name__ == "__main__":
    main(sys.argv[1])
