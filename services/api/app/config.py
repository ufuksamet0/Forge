import os

def env(k: str, d: str = "") -> str:
    return os.environ.get(k, d)

class Cfg:
    ADDR = env("ADDR", ":8090")
    DATABASE_URL = env("DATABASE_URL", "")  # postgres when set, else sqlite file
    SQLITE_PATH = env("SQLITE_PATH", "forge.db")
    ALLOW_ANON = env("ALLOW_ANON", "true") == "true"
    ADMIN_TOKEN = env("ADMIN_TOKEN", "")
    WORK_ROOT = env("WORK_ROOT", "/tmp/forge-work")
    DOCKER_OK = env("FORGE_DOCKER", "auto")  # auto|on|off
    MAX_TASK_SECS = int(env("MAX_TASK_SECS", "120"))
    RATE_LIMIT_RPM = int(env("RATE_LIMIT_RPM", "300"))
