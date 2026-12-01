from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from .config import Cfg
from .models import Base

def make_engine():
    url = Cfg.DATABASE_URL
    if url:
        return create_engine(url, pool_pre_ping=True)
    eng = create_engine(f"sqlite:///{Cfg.SQLITE_PATH}", connect_args={"check_same_thread": False, "timeout": 30})
    @event.listens_for(eng, "connect")
    def _pragma(dbapi_conn, _):
        cur = dbapi_conn.cursor()
        cur.execute("PRAGMA journal_mode=WAL")
        cur.execute("PRAGMA busy_timeout=30000")
        cur.execute("PRAGMA synchronous=NORMAL")
        cur.close()
    return eng

engine = make_engine()
Session = sessionmaker(bind=engine, expire_on_commit=False)

def init_db():
    Base.metadata.create_all(engine)
    from sqlalchemy import inspect, text
    if "revision" not in {column["name"] for column in inspect(engine).get_columns("test_runs")}:
        with engine.begin() as connection:
            connection.execute(text("ALTER TABLE test_runs ADD COLUMN revision VARCHAR NOT NULL DEFAULT ''"))
