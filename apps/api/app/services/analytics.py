from datetime import datetime, timezone, timedelta
from app.api.contracts import Analytics


def analytics(repo, days):
    def count(table, clause=""):
        return repo.db.first(f"SELECT count(*) AS n FROM {table} WHERE hotel_id=? "+clause, repo.hotel)["n"]
    states = {x["state"]: x["n"] for x in repo.db.rows(
        "SELECT state,count(*) AS n FROM tasks WHERE hotel_id=? GROUP BY state", repo.hotel)}
    total = sum(states.get(s, 0) for s in ("completed", "failed", "escalated"))
    today = datetime.now(timezone.utc).date()
    dates = [str(today-timedelta(days=i)) for i in reversed(range(days))]
    records = repo.db.rows("SELECT substr(created_at,1,10) AS day, sum(state='completed') AS completed,"
                            "sum(state='failed') AS failed FROM tasks WHERE hotel_id=? AND created_at>=? "
                            "GROUP BY day", repo.hotel, dates[0])
    trend = {r["day"]: r for r in records}
    return Analytics(active_agents=count("agents", "AND enabled=1 AND implemented=1") if not repo.one("policies")["stopped"] else 0,
                     skills=count("skill_versions", "AND state='active'"), cycles=count("learning_cycles", "AND state='completed'"),
                     pending=count("approvals", "AND state='pending'"), states=states,
                     success=states.get("completed", 0)/total if total else None,
                     trend=[trend.get(day, {"day": day, "completed": 0, "failed": 0}) for day in dates])
