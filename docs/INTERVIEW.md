# Interview Q bank — Forge

1. How do DAG validation and execution interact? (dag.order Kahn + cycle error; run_ordered seam: local or LangGraph StateGraph; _do_task terminal/no-dup guards.)
2. Cancellation semantics? (flag poll in _cancellable_run Popen loop; kill; no changeset on cancel; resume skips succeeded.)
3. Secret isolation? (scrubbed_env allowlist, blocked paths, no docker socket mount, network=none on docker backend.)
4. Why do failed tests block merge, not run completion? (Separation: run succeeds = tools ran; merge requires passing gate — checked in approve_changeset with 409.)
5. Merge conflicts? (try_merge --no-commit; abort on conflict → status conflicted + run paused.)
6. Idempotency? ((plan,key) unique; duplicate returns existing; resume skips done steps.)
7. pgvector role? (Mechanism verified: storage + cosine ordering; synthetic vectors carry no semantics — real embedding adapter queued.)
8. Temporal/LangGraph split? (Graph runner seam; LangGraph verified where installed; Temporal server queued — no fake.)
