from .errors import APIError

COMMON = {"me", "logout", "item.read"}
PERMISSIONS = {
    "customer": COMMON,
    "admin": COMMON | {"account.list", "account.update", "item.create", "item.update", "item.delete"},
}


def require(role, action):
    if action not in PERMISSIONS.get(role, ()):
        raise APIError("FORBIDDEN")
