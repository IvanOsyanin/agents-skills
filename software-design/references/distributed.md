# Distributed operations

Draw the commit boundaries first. At each boundary trace a crash before the next step, timeout with unknown outcome, duplicate delivery and late results. Identify durable evidence of progress and who resumes or reconciles the operation.

## SAGA

Prefer one local transaction when it covers all effects. Otherwise map each step to an owner, correlation ID, durable state, retry policy and compensation or forward recovery. Follow either the orchestrator or the event handlers. Check what happens if compensation fails or runs twice, and who reconciles irreversible effects.

Example: release reserved stock on definitive payment failure. After a timeout, reconcile the payment outcome before compensating. Test a late success and a restart during compensation.

## Transactional Outbox

Check whether existing infrastructure already guarantees publication. For required events, commit the business change and durable event record atomically. Verify rollback leaves neither, and a committed event survives a publisher crash. Track pending events, retries and ordering where required. A crash after publish but before marking delivery can still cause duplicates.

## Idempotent Consumer

Identify a stable operation key and deduplication scope across retries. Prefer a naturally idempotent operation; otherwise commit the processed marker and local effect atomically. Acknowledge after durable success. For external effects use downstream idempotency or reconciliation: a local marker alone cannot cover a remote call. Test concurrent duplicates and a crash after success before acknowledgement.
