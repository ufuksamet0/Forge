# SRS — Forge (traceable)
- REQ-IN-01 import records immutable baseline commit; rejects non-git/non-dir (422).
- REQ-PL-01 DAG topo order, cycle → 422 listing cycle; budget estimate per-kind.
- REQ-PL-02 execution requires approved (409 otherwise); idempotency key dedups.
- REQ-RN-01 typed tools only; bounded (16 args, sizes); unknown → 422, never executed.
- REQ-SB-01 scrub HOST_/keys/secrets; block traversal + host-secret paths; timeout kills; cancel kills Popen.
- REQ-GT-01 merge requires passing tests for run (409 otherwise); conflict → conflicted + run paused.
- REQ-RP-01 ordered events + checkpoints; resume skips succeeded (no duplicate side effects).
- REQ-AU-01 keys hashed, reveal-once, revoke; owner/admin manage; member projects; viewer read.
