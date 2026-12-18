import hashlib
import secrets
from collections import defaultdict, deque
from threading import Lock
from time import monotonic
from typing import Annotated, Literal

from fastapi import Depends, Request, Response, Header
from pydantic import BaseModel, Field, SecretStr

from app.core.config import cfg
from app.core.common import require, now, uid
from app.repositories import db
from app.repositories.db import Repo, Store

Role = Literal["platform_admin", "hotel_admin", "operator", "viewer"]
ADMIN = ("platform_admin", "hotel_admin")
WRITE = (*ADMIN, "operator")
COOKIE = "hospitality_session"
hits = defaultdict(deque)
lock = Lock()


class Credentials(BaseModel):
    email: str = Field(pattern=r"^[\w.+-]+@[\w.-]+$", max_length=150)
    password: SecretStr = Field(min_length=12, max_length=128)


class Member(Credentials):
    role: Role


class Identity(BaseModel):
    id: str
    email: str
    csrf: str


def hasher():
    from argon2 import PasswordHasher, Type
    return PasswordHasher(type=Type.ID, time_cost=3, memory_cost=65536, parallelism=2)


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def throttle(key, limit):
    with lock:
        t = monotonic()
        q = hits[key]
        while q and q[0] <= t - 60:
            q.popleft()
        require(len(q) < limit, "Troppe richieste", 429)
        q.append(t)


def connection(request: Request):
    if request.method not in ("GET", "HEAD"):
        origin = request.headers.get("origin")
        require(not origin or origin == cfg.web_origin, "Origine non valida")
        require(request.headers.get("content-type", "").split(";")[0] == "application/json",
                "È richiesto JSON", 415)
    with db.transaction(request.method not in ("GET", "HEAD")) as store:
        yield store


Database = Annotated[Store, Depends(connection)]


def login(body: Credentials, response: Response, request: Request, store: Store):
    throttle(("login", request.client.host if request.client else "-"), cfg.login_limit)
    user = store.first("SELECT * FROM users WHERE email=?", body.email.lower())
    try:
        valid = user and hasher().verify(user["password_hash"], body.password.get_secret_value())
    except (ValueError, RuntimeError):
        valid = False
    except Exception as exc:
        if type(exc).__name__ not in {"VerifyMismatchError", "VerificationError", "InvalidHashError"}:
            raise
        valid = False
    require(valid, "Credenziali non valide", 401)
    token, csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
    store.execute("DELETE FROM sessions WHERE expires<=?", (now(),))
    store.execute("INSERT INTO sessions VALUES (?,?,?,?)",
                  (digest(token), user["id"], csrf, now(cfg.session_hours * 3600)))
    response.set_cookie(COOKIE, token, max_age=cfg.session_hours * 3600, httponly=True,
                        secure=cfg.cookie_secure or cfg.app_env == "production", samesite="strict", path="/")
    for item in store.rows("SELECT hotel_id FROM hotel_memberships WHERE user_id=?", user["id"]):
        store.tenant(item["hotel_id"], user["id"]).audit("auth.login", user["id"])
    return Identity(id=user["id"], email=user["email"], csrf=csrf)


def identity(request: Request, store: Database,
             csrf: Annotated[str, Header(alias="X-CSRF-Token", description="Per le mutazioni")] = ""):
    user = store.first("SELECT u.id,email,csrf FROM sessions s JOIN users u ON u.id=s.user_id "
                       "WHERE s.id=? AND expires>?", digest(request.cookies.get(COOKIE, "")), now())
    require(user, "Accedi per continuare", 401)
    throttle(("user", user["id"]), 600)
    if request.method not in ("GET", "HEAD"):
        require(secrets.compare_digest(user["csrf"], csrf), "CSRF")
    return Identity(**user)


Current = Annotated[Identity, Depends(identity)]


def access(*roles):
    def tenant(user: Current, store: Database, hotel: Annotated[str, Header(alias="X-Hotel-ID")]):
        repo = store.tenant(hotel, user.id)
        member = repo.one("hotel_memberships", user_id=user.id)
        require(member and (not roles or member["role"] in roles))
        return repo
    return tenant


Read = Annotated[Repo, Depends(access())]
Write = Annotated[Repo, Depends(access(*WRITE))]
Admin = Annotated[Repo, Depends(access(*ADMIN))]


def create_member(repo: Repo, body: Member):
    require(body.role != "platform_admin")
    require(not repo.db.first("SELECT id FROM users WHERE email=?", body.email.lower()), "Email già usata", 409)
    key = uid()
    repo.db.execute("INSERT INTO users VALUES (?,?,?,?)",
                    (key, body.email.lower(), hasher().hash(body.password.get_secret_value()), now()))
    repo.audit("user.created", key)
    return repo.add("hotel_memberships", user_id=key, role=body.role)
