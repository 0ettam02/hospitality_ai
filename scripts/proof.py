"""A disposable two-process acceptance test. Never targets the configured hotel database."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def phase(which):
    if os.getenv("PROOF_ADAPTERS") == "offline":
        import offline_check
        suite = offline_check.suite
    else:
        sys.path.insert(0, "apps/api/tests")
        import test_system as suite
    from app.core.config import cfg
    from app.core.common import uid
    from app.services.seed import seed
    from database import snapshot
    case = suite.System()
    if which == "teach":
        suite.migrate()
    seed()
    case.password = (cfg.db.parent/"initial-password").read_text().strip()
    case.login()
    skill = next(x for x in case.get("/skills") if x["intent"] == "late_checkout")
    path = "/skills/"+skill["id"]
    versions = case.get(path+"/versions")
    if which == "teach":
        before = case.fee()
        case.assertEqual(before, 30)
        demo = case.post("/demonstrations", dict(reference="HA101", department="reception", goal="Fedeltà", skill_id=skill["id"]))
        session = "/demonstrations/"+demo["id"]
        for step in json.loads(versions[0]["spec"])["steps"]:
            case.post(session+"/steps", dict(action=step, params={"reference": "HA101"}, reason="Verifica", token=uid()))
        case.post(session+"/finish", dict(trigger="Late check-out", rule=dict(free_until=14, reason="Fedeltà")))
        case.drain()
        evaluation = case.get("/evaluations")[0]
        case.post(path+"/activate", {"version_id": evaluation["version_id"]})
        after = case.fee("HA103")
        case.assertEqual(after, 0)
        print(json.dumps({"pid": os.getpid(), "before": before, "after": after, "baseline": evaluation["previous"],
                          "score": evaluation["score"], "cases": len(json.loads(evaluation["report"]))}))
        snapshot(cfg.db, cfg.db.parent/"copy.db")
    else:
        case.assertEqual(versions[0]["state"], "active")
        case.assertEqual(versions[0]["version"], 2)
        case.assertEqual(len(case.get("/experiences")), 2)
        case.assertTrue(case.get("/memories?q=HA103"))
        case.assertEqual(case.fee(), 0)
        case.assertEqual(case.fee("HA102"), 30)
        case.post(path+"/rollback", {"version_id": versions[1]["id"]})
        case.assertEqual(case.fee(), 30)
        print(json.dumps({"pid": os.getpid(), "reopened": which, "version": 2, "loyal": 0, "regular": 30, "rollback": 30}))


if __name__ == "__main__":
    if len(sys.argv) > 1:
        if not os.getenv("PROOF_SANDBOX") or Path(os.environ["DATABASE_URL"].removeprefix("sqlite:///")).parent != Path(os.environ["PROOF_SANDBOX"]):
            raise SystemExit("Run without arguments")
        phase(sys.argv[1])
    else:
        with tempfile.TemporaryDirectory() as folder:
            for mode in ("teach", "restart", "snapshot"):
                path = Path(folder)/("copy.db" if mode == "snapshot" else "proof.db")
                env = dict(os.environ, DATABASE_URL="sqlite:///"+str(path), ADMIN_PASSWORD="", AI_PROVIDER="demo",
                         LEARNING_ENABLED="true", LEARNING_AUTO_PROMOTION="false", PROOF_SANDBOX=folder)
                subprocess.run([sys.executable, __file__, mode], env=env, check=True)
