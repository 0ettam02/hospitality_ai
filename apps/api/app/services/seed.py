import os
import secrets
from datetime import date, timedelta
from app.auth import security
from app.core.common import uid, now, encode, require
from app.core.config import cfg
from app.memory.store import init_fts, SQLiteMemory
from app.policies.tools import GRANTS, TOOLS, LATE, risk
from app.schemas.actions import Procedure, Step
from app.repositories import db

AGENTS = {
    "master":("Master","Classifica le richieste e assegna procedure attive"),
    "reception":("Reception","Controlla soggiorni, arrivi e partenze"),
    "reservation":("Reservation","Verifica la disponibilità e modifica le prenotazioni"),
    "guest":("Guest Experience","Registra richieste e coordina le attività in camera"),
    "learning":("Learning","Analizza le esperienze e genera procedure candidate"),
    "evaluation":("Evaluation","Misura risultati e regressioni in isolamento")
}
SKILLS = [
    ("late_checkout","Late check-out","reception",LATE),
    ("change_booking","Modifica prenotazione","reservation",["get_reservation","update_reservation"]),
    ("guest_request","Richiesta ospite","guest",["create_guest_request","create_housekeeping_task"]),
    ("maintenance","Segnala guasto","guest",["create_guest_request","create_maintenance_ticket"])
]


def provision(repo, admin):
    repo.add("hotel_memberships",user_id=admin,role="platform_admin")
    repo.add("policies",next_cycle=now(cfg.learning_interval_seconds))
    for code,(name,goal) in AGENTS.items():
        agent = repo.add("agents",code=code,name=name+" Agent",goal=goal,enabled=1,implemented=1,
                         autonomy=4 if code in ("evaluation","learning") else 3,instructions=goal+". Usa solo i permessi assegnati.")
        for tool in GRANTS.get(code,()):
            repo.add("agent_tool_permissions",agent_id=agent["id"],tool=tool)
    for name in ("Housekeeping","Revenue Management","Administration","Maintenance","Supervisor"):
        repo.add("agents",code=name.lower().replace(" ","_"),name=name+" Agent",goal="Modulo futuro",
                 instructions="Disabilitato",enabled=0,implemented=0,autonomy=0)
    for intent,name,code,tools in SKILLS:
        skill = repo.add("skills",agent_id=repo.one("agents",code=code)["id"],intent=intent,name=name,autonomy=3)
        spec = Procedure(trigger=name,intent=intent,steps=[Step(tool=t) for t in tools],expected=name,
                         inputs=["reference",{"late_checkout":"hour","change_booking":"departure"}.get(intent,"body")],
                         success="quote_or_escalation" if intent=="late_checkout" else "all_executed",risk=risk(tools))
        version = repo.add("skill_versions",skill_id=skill["id"],version=1,state="active",spec=encode(spec.model_dump()))
        SQLiteMemory(repo).save("procedural",name+" v1",version["id"])
    for name in ("PMS locale","Messaggistica","Mews","Cloudbeds","Oracle OPERA Cloud","Gmail","Microsoft Graph",
                 "WhatsApp Business","Channel Manager","Browser Playwright"):
        repo.add("integrations",name=name,state="simulated" if name in ("PMS locale","Messaggistica") else "planned")
    for floor,category,rate in [(1,"Classic",135),(2,"Deluxe",210),(3,"Suite",340)]:
        kind = repo.add("room_types",name=category,rate=rate)
        for n in range(1,5):
            repo.add("rooms",type_id=kind["id"],number=str(100*floor+n),state="ready")
    for n,name in enumerate(["Alba Demo","Elio Demo","Iris Demo","Luca Demo"],1):
        guest = repo.add("guests",name=name,loyal=int(n%2))
        room = repo.one("rooms",number=str(100+n))
        repo.add("reservations",reference=f"HA10{n}",room_id=room["id"],guest_id=guest["id"],
                 arrival=str(date.today()-timedelta(days=1)),departure=str(date.today()+timedelta(days=n)),
                 state="checked_in" if n<3 else "confirmed")
    repo.audit("hotel.initialized",repo.hotel)


def seed():
    with db.transaction() as store:
        init_fts(store)
        for name in TOOLS:
            store.execute("INSERT OR IGNORE INTO tools VALUES (?,?)",(name,risk([name])))
        user = store.first("SELECT id FROM users WHERE email='admin@hotel.test'")
        if not user:
            password = cfg.admin_password.get_secret_value()
            if not password:
                path = cfg.db.parent/"initial-password"
                if not path.exists():
                    with os.fdopen(os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),"w") as out:
                        out.write(secrets.token_urlsafe(20)+"\n")
                password = path.read_text().strip()
            require(12<=len(password)<=128,"Password iniziale non valida",422)
            user = {"id":uid()}
            store.execute("INSERT INTO users VALUES (?,?,?,?)",
                          (user["id"],"admin@hotel.test",security.hasher().hash(password),now()))
        for i,name in enumerate(["Palazzo Aurora","Villa Levante"],1):
            hotel = f"00000000-0000-4000-8000-{i:012d}"
            if not store.first("SELECT id FROM hotels WHERE id=?",hotel):
                store.execute("INSERT INTO hotels VALUES (?,?,?)",(hotel,name,now()))
                provision(store.tenant(hotel),user["id"])


if __name__=="__main__":
    seed()
