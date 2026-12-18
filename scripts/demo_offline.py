"""Interactive, disconnected demo over the FastAPI ASGI interface with synthetic data."""
import fcntl
import json
import os
import sys
from pathlib import Path
from uuid import uuid4
from lab_report import SCENARIOS, render


def pick(items, title, display):
    if not items:
        raise ValueError("Nessuna voce disponibile")
    for number, item in enumerate(items, start=1):
        print(f"  {number}. {display(item)}")
    value = int(input(title + "  "))
    if value not in range(1, len(items) + 1):
        raise ValueError("Selezione non valida")
    return items[value - 1]


def ask(label, default):
    return input(f"{label} [{default}]  ").strip() or default


class Console:
    def __init__(self, client, folder):
        self.client = client
        self.folder = folder
        me = self.post("/auth/login", {
            "email": "admin@hotel.test",
            "password": (folder / "initial-password").read_text().strip(),
        })
        client.headers["X-CSRF-Token"] = me["csrf"]
        self.hotels = self.get("/hotels")
        self.select_hotel(self.hotels[0])

    def select_hotel(self, hotel):
        self.client.headers["X-Hotel-ID"] = hotel["id"]
        self.hotel = hotel["name"]

    def request(self, method, path, body=None):
        response = self.client.request(method, "/api/v1" + path, json=body)
        if response.is_error:
            raise ValueError(response.json()["detail"])
        return response.json()

    def get(self, path):
        return self.request("GET", path)

    def post(self, path, body=None):
        return self.request("POST", path, body or {})

    def process(self):
        from app.workers.runner import tick
        for _ in range(100):
            if not tick():
                return
        raise RuntimeError("Coda oltre il limite della demo")

    def summary(self):
        metrics = self.get("/analytics")
        print(f"\n{self.hotel}   ·   {metrics['skills']} competenze   ·   {metrics['pending']} approvazioni")
        print(f"{metrics['states'].get('completed', 0)} task completati   ·   {metrics['cycles']} cicli")
        for version in self.get("/versions"):
            if version["state"] == "active":
                spec = json.loads(version["spec"])
                benefit = f" · gratuità fino alle {spec['rule']['free_until']}" if spec.get("rule") else ""
                learned = " · ".join(spec.get("expressions", []))
                print(f"  v{version['version']}  {spec['trigger']}{benefit}" + (" · " + learned if learned else ""))

    def submit(self):
        text = ask("Richiesta", "Late check-out")
        ref = ask("Prenotazione (HA101 e HA103 fidelizzati, HA102 standard)", "HA101").upper()
        from app.agents.provider import Deterministic
        from app.agents.routing import ALIASES, learned_intent
        from app.schemas.actions import Procedure

        procedures = [Procedure.model_validate_json(v["spec"]) for v in self.get("/versions?limit=500")
                      if v["state"] == "active"]
        known = learned_intent(text, {spec.intent: spec for spec in procedures})
        intent = known or Deterministic().classify(text, ALIASES)
        extra = {}
        if intent == "change_booking":
            extra["departure"] = input("Nuova partenza (AAAA-MM-GG) o Invio  ").strip() or None
            extra["room"] = input("Nuova camera o Invio  ").strip() or None
        hour = int(ask("Ora di uscita", "14")) if intent == "late_checkout" else 14
        task = self.post("/tasks", {
            "request": text, "reference": ref, "body": text,
            "hour": hour, "token": str(uuid4()), **extra,
        })
        self.process()
        row = self.get("/tasks/" + task["id"])
        checkpoint = json.loads(row["execution"]["checkpoint"])
        if row["error"]:
            print("Esito ·", row["error"])
            if row["error"] == "Nessuna competenza per la richiesta":
                print("Usa 3 per associare la frase a una procedura.")
            return
        print(row["state"], "·", checkpoint.get("skill"), "· v", checkpoint.get("version"), sep=" ")
        for action in row["calls"]:
            print("  ✓", action["tool"])
        if checkpoint.get("routing") == "approved_expression":
            print("Frase appresa da una correzione dell’operatore.")
        result = json.loads(row["result"] or "{}")
        if result.get("decision") == "quote":
            print(f"Preventivo per {ref} fino alle {hour} · {result['fee']} €")
        elif result.get("decision") == "escalate":
            print("Disponibilità da verificare con un operatore.")
        elif result:
            if result.get("created") == "create_housekeeping_task":
                print("Richiesta e attività di pulizia registrate.")
            elif result.get("created") == "create_maintenance_ticket":
                print("Richiesta e ticket di manutenzione registrati.")
            else:
                print("Risultato ·", result)

    def teach(self):
        skill = next(x for x in self.get("/skills") if x["intent"] == "late_checkout")
        versions = self.get("/skills/" + skill["id"] + "/versions")
        if any(v["state"] == "pending_approval" for v in versions):
            raise ValueError("Decidi prima sulla versione in attesa con 4.")
        current = next(v for v in versions if v["state"] == "active")
        spec = json.loads(current["spec"])
        print("Teach Mode · Le quattro verifiche operano sul PMS simulato per HA101.")
        hour = int(ask("Gratuità per ospiti fidelizzati fino alle (12–16)", "14"))
        if hour not in range(12, 17) or hour == (spec.get("rule") or {}).get("free_until"):
            raise ValueError("Scegli una soglia valida e diversa da quella attiva")
        reason = ask("Motivazione", "Vantaggio fedeltà")
        demo = self.post("/demonstrations", {
            "reference": "HA101", "department": "reception", "goal": "Beneficio fedeltà", "skill_id": skill["id"],
        })
        path = "/demonstrations/" + demo["id"]
        for step in spec["steps"]:
            result = self.post(path + "/steps", {
                "action": step, "params": {"reference": "HA101", "hour": hour},
                "reason": reason, "token": str(uuid4()),
            })
            print("  ✓", step["tool"], "·", result["result"])
        self.post(path + "/finish", {"trigger": spec["trigger"], "rule": {"free_until": hour, "reason": reason}})
        self.process()
        self.status()

    def classify(self):
        missing = [row for row in self.get("/learning/missing") if not row["pending"]]
        group = pick(missing, "Quale frase vuoi insegnare?", lambda x: f"{x['phrase']} ({x['occurrences']})")
        skills = sorted(self.get("/skills"), key=lambda x: x["name"])
        skill = pick(skills, "Quale procedura deve usare?", lambda x: x["name"])
        reason = ask("Motivazione", "Classificazione verificata dall’operatore")
        self.post("/feedback/intent", {"task_id": group["task_id"], "skill_id": skill["id"], "reason": reason})
        self.post("/learning/cycles")
        self.process()
        self.status()

    def status(self):
        jobs = self.get("/jobs?limit=5")
        for job in jobs:
            if job["error"] and job["kind"] != "task":
                print("Errore", job["kind"], "·", job["error"])
        for test in self.get("/evaluations?limit=3"):
            rows = json.loads(test["report"])
            before = sum(r["before"] is True for r in rows)
            score = sum(r["passed"] for r in rows)
            print(f"  {test['created_at'][:19]} · Test {before}/{len(rows)} → {score}/{len(rows)}")
        print("Usa 4 per esaminare le proposte.")

    def decide(self):
        pending = [row for row in self.get("/approvals") if row["state"] == "pending"]
        approval = pick(pending, "Quale proposta vuoi esaminare?", lambda x: x["reason"])
        if approval["version_id"]:
            version = next(v for v in self.get("/versions?limit=500") if v["id"] == approval["version_id"])
            spec = json.loads(version["spec"])
            print("Strumenti ·", " → ".join(step["tool"] for step in spec["steps"]))
            if spec.get("rule"):
                print("Regola fedeltà ·", spec["rule"])
            if spec.get("expressions"):
                print("Frasi ·", " / ".join(spec["expressions"]))
            metric = next(x for x in self.get("/evaluations?limit=500") if x["version_id"] == version["id"])
            for test in json.loads(metric["report"]):
                sample = test["case"]
                print("  ✓" if test["passed"] else "  ×", SCENARIOS.get(sample.get("source"), "Scenario PMS"), sample.get("prompt", ""))
        else:
            print(self.get("/tasks/" + approval["task_id"])["context"])
        response = input("Scrivi APPROVA o RIFIUTA, oppure premi Invio per rimandare  ").strip().upper()
        if response in ("APPROVA", "RIFIUTA"):
            self.post("/approvals/" + approval["id"], {"accept": response == "APPROVA"})
            self.process()
            print("Decisione registrata.")

    def history(self):
        for row in self.get("/tasks?limit=10"):
            print(row["created_at"][:19], row["reference"], row["request"], "·", row["state"])
        for row in self.get("/pms/housekeeping?limit=5"):
            print("  Pulizie ·", row["body"], row["state"])
        self.status()

    def rollback(self):
        previous = [v for v in self.get("/versions?limit=500") if v["state"] == "deprecated"]
        version = pick(previous, "Versione da ripristinare", lambda v: json.loads(v["spec"])["trigger"] + f" v{v['version']}")
        if input("Scrivi RIPRISTINA per confermare  ").strip().upper() == "RIPRISTINA":
            self.post("/skills/" + version["skill_id"] + "/rollback", {"version_id": version["id"]})
            print("Ripristino completato.")

    def run(self):
        self.process()
        while True:
            self.summary()
            print("\n  1  Invia richiesta          2  Insegna late check-out")
            print("  3  Correggi una frase      4  Esamina e approva")
            print("  5  Storico e test          6  Ripristina versione")
            print("  7  Cambia hotel            8  Esporta report HTML")
            print("  0  Salva ed esci")
            choice = input("Scelta  ").strip()
            try:
                if choice == "0":
                    return
                if choice == "8":
                    print("Report salvato in", render(self, self.folder))
                    continue
                if choice == "7":
                    self.select_hotel(pick(self.hotels, "Hotel", lambda x: x["name"]))
                    continue
                actions = {"1": self.submit, "2": self.teach, "3": self.classify,
                           "4": self.decide, "5": self.history, "6": self.rollback}
                if choice in actions:
                    actions[choice]()
            except ValueError as exc:
                print("Controlla la richiesta ·", exc)


def main():
    os.umask(0o077)
    folder = Path("data/laboratorio")
    if folder.is_symlink() or folder.parent.is_symlink():
        raise SystemExit("Per il laboratorio serve una directory dati locale")
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    database = folder.resolve() / "demo.db"
    if database.is_symlink() or (folder / "initial-password").is_symlink():
        raise SystemExit("File del laboratorio non validi")
    os.environ.update(
        DATABASE_URL="sqlite:///" + str(database), ADMIN_PASSWORD="", AI_PROVIDER="demo",
        APP_ENV="development", COOKIE_SECURE="false", LEARNING_ENABLED="true",
        LEARNING_AUTO_PROMOTION="false", EMBEDDING_BASE_URL="",
    )
    from fastapi.testclient import TestClient
    import offline_runtime
    from app.main import app
    from app.services.seed import seed

    print("Hospitality AI OS  /  Laboratorio offline · IA e PMS simulati")
    print("FastAPI in processo, SQLite nativo, Argon2id libsodium, nodi sequenziali.")
    print("Solo dati fittizi. Lo storico resta in data/laboratorio/.")
    with (folder / "lab.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        offline_runtime.install()
        if not database.exists():
            offline_runtime.migrate()
        with offline_runtime.transaction(False) as store:
            if store.first("PRAGMA user_version")["user_version"] != 1:
                raise SystemExit("Versione del laboratorio non supportata")
        seed()
        with TestClient(app) as client:
            console = Console(client, folder)
            try:
                console.run()
            finally:
                console.post("/auth/logout")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nSessione chiusa.")
    except BlockingIOError:
        sys.exit("Laboratorio già aperto in un altro terminale.")
