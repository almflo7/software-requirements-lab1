import hashlib
import hmac
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.db import connect, transaction
from .config import BOOTSTRAP_TOKEN, DATABASE
from .errors import APIError
from .permissions import require

Bearer = Annotated[HTTPAuthorizationCredentials | None, Depends(HTTPBearer(auto_error=False))]
PROFILE = """SELECT a.id, p.username, p.display_name AS displayName, a.role, a.status
             FROM accounts a JOIN api_profiles p ON a.id = p.account_id"""


def bootstrap_auth(token):
    if not token or not BOOTSTRAP_TOKEN or not hmac.compare_digest(
        token.credentials.encode(), BOOTSTRAP_TOKEN.encode()
    ):
        raise APIError("UNAUTHENTICATED")


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


@contextmanager
def authorized(token, action, *, write=False):
    if not token:
        raise APIError("UNAUTHENTICATED")
    with connect(DATABASE) as db, transaction(db, immediate=write):
        actor = db.execute(PROFILE + """
            JOIN login_sessions s ON a.id = s.account_id
            WHERE s.token_hash = ? AND a.status = 'active' AND s.expires_at > ?""",
            (digest(token.credentials), datetime.now(timezone.utc).isoformat())).fetchone()
        if not actor:
            raise APIError("UNAUTHENTICATED")
        require(actor["role"], action)
        yield db, actor
