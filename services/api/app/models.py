"""SQLAlchemy models — mirrors migrations/001_init.sql + DATA_MODEL.md."""
from __future__ import annotations
import uuid, datetime
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy import String, Text, Integer, Boolean, DateTime, Float, JSON

def nid(p: str) -> str:
    return f"{p}_{uuid.uuid4().hex[:12]}"

def now():
    return datetime.datetime.now(datetime.timezone.utc)

class Base(DeclarativeBase):
    pass

class Project(Base):
    __tablename__ = "projects"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: nid("proj"))
    name: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), default=now)

class Repository(Base):
    __tablename__ = "repositories"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: nid("repo"))
    project_id: Mapped[str] = mapped_column(String, nullable=False)
    url: Mapped[str] = mapped_column(String, nullable=False, default="")
    baseline_commit: Mapped[str] = mapped_column(String, nullable=False, default="")
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), default=now)

class Requirement(Base):
    __tablename__ = "requirements"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: nid("req"))
    project_id: Mapped[str] = mapped_column(String, nullable=False)
    title: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), default=now)

class Plan(Base):
    __tablename__ = "plans"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: nid("plan"))
    project_id: Mapped[str] = mapped_column(String, nullable=False)
    status: Mapped[str] = mapped_column(String, nullable=False, default="draft")  # draft|approved|rejected
    est_cost: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), default=now)

class Task(Base):
    __tablename__ = "tasks"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: nid("task"))
    plan_id: Mapped[str] = mapped_column(String, nullable=False)
    name: Mapped[str] = mapped_column(String, nullable=False)
    kind: Mapped[str] = mapped_column(String, nullable=False, default="echo")  # echo|write|run
    payload: Mapped[dict] = mapped_column(JSON, default=dict)
    status: Mapped[str] = mapped_column(String, nullable=False, default="queued")
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), default=now)

class TaskDep(Base):
    __tablename__ = "task_dependencies"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: nid("dep"))
    plan_id: Mapped[str] = mapped_column(String, nullable=False)
    before_id: Mapped[str] = mapped_column(String, nullable=False)
    after_id: Mapped[str] = mapped_column(String, nullable=False)

class Agent(Base):
    __tablename__ = "agents"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: nid("agent"))
    role: Mapped[str] = mapped_column(String, nullable=False)  # architect|backend|qa|reviewer...
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), default=now)

class Run(Base):
    __tablename__ = "runs"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: nid("run"))
    plan_id: Mapped[str] = mapped_column(String, nullable=False)
    status: Mapped[str] = mapped_column(String, nullable=False, default="queued")  # queued|running|succeeded|failed|cancelled|paused
    idempotency_key: Mapped[str] = mapped_column(String, nullable=False, default="")
    failure: Mapped[str] = mapped_column(String, nullable=False, default="")
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), default=now)

class RunStep(Base):
    __tablename__ = "run_steps"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: nid("step"))
    run_id: Mapped[str] = mapped_column(String, nullable=False)
    task_id: Mapped[str] = mapped_column(String, nullable=False)
    status: Mapped[str] = mapped_column(String, nullable=False, default="queued")
    output: Mapped[str] = mapped_column(Text, default="")
    attempt: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), default=now)

class ToolCall(Base):
    __tablename__ = "tool_calls"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: nid("tool"))
    run_id: Mapped[str] = mapped_column(String, nullable=False)
    step_id: Mapped[str] = mapped_column(String, nullable=False)
    tool: Mapped[str] = mapped_column(String, nullable=False)
    args: Mapped[dict] = mapped_column(JSON, default=dict)
    result: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), default=now)

class Sandbox(Base):
    __tablename__ = "sandboxes"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: nid("sbx"))
    run_id: Mapped[str] = mapped_column(String, nullable=False)
    task_id: Mapped[str] = mapped_column(String, nullable=False)
    backend: Mapped[str] = mapped_column(String, nullable=False, default="subprocess")  # docker|subprocess
    workdir: Mapped[str] = mapped_column(String, nullable=False, default="")
    status: Mapped[str] = mapped_column(String, nullable=False, default="running")
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), default=now)

class ExecEvent(Base):
    __tablename__ = "execution_events"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: nid("ev"))
    sandbox_id: Mapped[str] = mapped_column(String, nullable=False)
    stream: Mapped[str] = mapped_column(String, nullable=False, default="stdout")
    data: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), default=now)

class Branch(Base):
    __tablename__ = "branches"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: nid("br"))
    project_id: Mapped[str] = mapped_column(String, nullable=False)
    name: Mapped[str] = mapped_column(String, nullable=False)
    base: Mapped[str] = mapped_column(String, nullable=False, default="")
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), default=now)

class Changeset(Base):
    __tablename__ = "changesets"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: nid("cs"))
    run_id: Mapped[str] = mapped_column(String, nullable=False)
    diff: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String, nullable=False, default="pending")  # pending|approved|merged|conflicted
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), default=now)

class Approval(Base):
    __tablename__ = "approvals"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: nid("appr"))
    target_type: Mapped[str] = mapped_column(String, nullable=False)  # plan|changeset
    target_id: Mapped[str] = mapped_column(String, nullable=False)
    actor: Mapped[str] = mapped_column(String, nullable=False, default="owner")
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), default=now)

class CodeChunk(Base):
    __tablename__ = "code_chunks"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: nid("chk"))
    project_id: Mapped[str] = mapped_column(String, nullable=False)
    path: Mapped[str] = mapped_column(String, nullable=False)
    commit: Mapped[str] = mapped_column(String, nullable=False, default="")
    lang: Mapped[str] = mapped_column(String, nullable=False, default="")
    text: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), default=now)

class IndexJob(Base):
    __tablename__ = "index_jobs"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: nid("idx"))
    project_id: Mapped[str] = mapped_column(String, nullable=False)
    status: Mapped[str] = mapped_column(String, nullable=False, default="queued")
    chunks: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), default=now)

class TestRun(Base):
    __tablename__ = "test_runs"
    revision: Mapped[str] = mapped_column(String, default="")
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: nid("tst"))
    run_id: Mapped[str] = mapped_column(String, nullable=False)
    status: Mapped[str] = mapped_column(String, nullable=False, default="queued")  # queued|passed|failed
    summary: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), default=now)

class Finding(Base):
    __tablename__ = "findings"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: nid("fnd"))
    test_run_id: Mapped[str] = mapped_column(String, nullable=False)
    severity: Mapped[str] = mapped_column(String, nullable=False, default="info")
    message: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), default=now)

class Checkpoint(Base):
    __tablename__ = "checkpoints"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: nid("chkpt"))
    run_id: Mapped[str] = mapped_column(String, nullable=False)
    state: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), default=now)

class RunEvent(Base):
    __tablename__ = "run_events"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: nid("rev"))
    run_id: Mapped[str] = mapped_column(String, nullable=False)
    seq: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    kind: Mapped[str] = mapped_column(String, nullable=False)
    data: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), default=now)

class ApiKey(Base):
    __tablename__ = "api_keys"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: nid("key"))
    name: Mapped[str] = mapped_column(String, nullable=False)
    hash: Mapped[str] = mapped_column(String, nullable=False, unique=True)
    prefix: Mapped[str] = mapped_column(String, nullable=False)
    scopes: Mapped[dict] = mapped_column(JSON, default=list)
    role: Mapped[str] = mapped_column(String, nullable=False, default="member")
    revoked: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), default=now)

class AuditEvent(Base):
    __tablename__ = "audit_events"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: nid("aud"))
    actor: Mapped[str] = mapped_column(String, nullable=False, default="system")
    action: Mapped[str] = mapped_column(String, nullable=False)
    target: Mapped[str] = mapped_column(String, nullable=False, default="")
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), default=now)
