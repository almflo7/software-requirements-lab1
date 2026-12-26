import secrets
from datetime import datetime, timedelta, timezone
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, Request, Response

from app.audit import write_audit_log
from app.db import connect, transaction
from app.identity import create_credentials, password_matches
from .auth import PROFILE, Bearer, authorized, bootstrap_auth, digest
from .config import DATABASE
from .errors import APIError
from .schemas import Access, Credentials, Registration, body_docs, identifier, parse, raw_body

router = APIRouter(prefix="/v1", tags=["账号"])
BodyBytes = Annotated[bytes, Depends(raw_body)]


def initial_admin(db):
    row = db.execute("SELECT admin_id FROM api_bootstrap WHERE singleton=1").fetchone()
    return row[0] if row else None


def create_account(db, data, role, display):
    account_id = uuid4().hex
    db.execute("INSERT INTO accounts(id,role,status,phone) VALUES (?,?,'active','')",
               (account_id, role))
    create_credentials(db, account_id, data.password)
    db.execute("INSERT INTO api_profiles(account_id,username,display_name) VALUES (?,?,?)",
               (account_id, data.username, display))
    write_audit_log(db, account_id, None, "register", "success", role)
    return dict(db.execute(PROFILE + " WHERE a.id=?", (account_id,)).fetchone())


@router.get("/ready")
def ready():
    with connect(DATABASE) as db:
        initialized = initial_admin(db) is not None
    return {"ready": True, "contract": "common-v1", "project": "food", "initialized": initialized}


@router.post("/bootstrap", status_code=201, openapi_extra=body_docs(Credentials))
def bootstrap(request: Request, token: Bearer, raw: BodyBytes):
    bootstrap_auth(token)
    with connect(DATABASE) as db, transaction(db):
        if initial_admin(db) or db.execute("SELECT 1 FROM accounts LIMIT 1").fetchone():
            raise APIError("ALREADY_INITIALIZED")
        data = parse(request, raw, Credentials)
        admin = create_account(db, data, "admin", "课程业务管理员")
        db.execute("INSERT INTO api_bootstrap(singleton,admin_id) VALUES (1,?)", (admin["id"],))
        return admin


@router.post("/accounts", status_code=201, openapi_extra=body_docs(Registration))
def register(request: Request, raw: BodyBytes):
    with connect(DATABASE) as db, transaction(db):
        if not initial_admin(db):
            raise APIError("NOT_INITIALIZED")
        data = parse(request, raw, Registration)
        if db.execute("SELECT 1 FROM api_profiles WHERE username=?", (data.username,)).fetchone():
            raise APIError("USERNAME_TAKEN")
        return create_account(db, data, "customer", data.displayName or data.username)


@router.post("/auth/login", openapi_extra=body_docs(Credentials))
def login(request: Request, raw: BodyBytes):
    data = parse(request, raw, Credentials)
    with connect(DATABASE) as db, transaction(db):
        user = db.execute(PROFILE + " WHERE p.username=?", (data.username,)).fetchone()
        if not user or user["status"] != "active":
            raise APIError("INVALID_CREDENTIALS")
        credentials = db.execute("SELECT salt,password_hash FROM credentials WHERE account_id=?",
                                 (user["id"],)).fetchone()
        if not credentials or not password_matches(credentials, data.password):
            raise APIError("INVALID_CREDENTIALS")
        token = secrets.token_urlsafe(32)
        expiry = datetime.now(timezone.utc) + timedelta(hours=12)
        db.execute("INSERT INTO login_sessions(token_hash,account_id,expires_at) VALUES (?,?,?)",
                   (digest(token), user["id"], expiry.isoformat()))
        return {"accessToken": token, "tokenType": "Bearer", "user": dict(user)}


@router.get("/me")
def me(token: Bearer):
    with authorized(token, "me") as (_, actor):
        return dict(actor)


@router.post("/auth/logout", status_code=204, response_class=Response)
def logout(token: Bearer):
    with authorized(token, "logout", write=True) as (db, _):
        db.execute("DELETE FROM login_sessions WHERE token_hash=?", (digest(token.credentials),))
    return Response(status_code=204)


@router.get("/accounts")
def list_accounts(token: Bearer):
    with authorized(token, "account.list") as (db, _):
        return {"items": [dict(row) for row in db.execute(PROFILE + " ORDER BY a.id COLLATE BINARY")]}


@router.put("/accounts/{accountId}/access", openapi_extra=body_docs(Access))
def update_access(accountId: str, request: Request, token: Bearer, raw: BodyBytes):
    with authorized(token, "account.update", write=True) as (db, actor):
        target = identifier(accountId)
        if target in (initial_admin(db), actor["id"]):
            raise APIError("FORBIDDEN")
        data = parse(request, raw, Access)
        if not db.execute(PROFILE + " WHERE a.id=?", (target,)).fetchone():
            raise APIError("NOT_FOUND")
        # 数据库触发器仅在取值实际变化时撤销该账号的全部会话。
        db.execute("UPDATE accounts SET role=?, status=? WHERE id=?", (data.role, data.status, target))
        write_audit_log(db, actor["id"], None, "update_access", "success", target)
        return dict(db.execute(PROFILE + " WHERE a.id=?", (target,)).fetchone())
