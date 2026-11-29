import hashlib, secrets

def new_key() -> tuple[str, str, str]:
    raw = "fr_" + secrets.token_hex(24)
    return raw, raw[:8], hashlib.sha256(raw.encode()).hexdigest()

def hash_of(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()

ROLE_SCOPES = {
    "owner": ["projects", "manage"],
    "admin": ["projects", "manage"],
    "member": ["projects"],
    "viewer": [],
}

def scopes_for(role: str) -> list[str]:
    return ROLE_SCOPES.get(role, [])
