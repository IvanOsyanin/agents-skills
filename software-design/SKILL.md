---
name: software-design
description: Evaluate software design decisions, SOLID, DRY, KISS, pattern choices, distributed consistency and Twelve-Factor concerns during architecture work, planning, implementation and review.
---

# Software Design

Use the calling workflow's scope, permissions and output format. For each affected subsystem, trace a concrete scenario through its callers, contracts, state changes and side effects. Identify what must remain true on success and failure. Compare the existing project approach and the simplest local solution before adding a pattern. Prefer today's requirements over hypothetical extension points (YAGNI).

## Independent checks

Apply each check separately. Test concerns against actual callers, sibling implementations or a comparable flow. A principle name, class size or missing interface is not evidence.

- **SRP:** can transport formatting change independently of eligibility rules? Extract entangled decisions; coordinating multiple steps alone is fine.
- **OCP:** trace one added variant across dispatch sites. Would central registration prevent inconsistent edits? A single exhaustive switch can be clearer.
- **LSP:** substitute each affected implementation at a real call site. Compare preconditions, results, errors and side effects, including misses and retries.
- **ISP:** map operations to consumers. Do read-only providers or test doubles have to implement unsupported writes? Split by capability when that removes the burden.
- **DIP:** who owns the types and errors used in business decisions? Injecting an SDK still leaks its contract if policy switches on vendor errors. Direct use of a stable helper can be fine.
- **DRY:** find copies of a rule, validation, mapping or sequence that must change together. Check for drift. Similar syntax in independent business rules, DTOs, persistence models or fixtures does not imply shared ownership.
- **KISS:** follow one path through flags, layers and callbacks. Try guards, one explicit mode or removing a wrapper. Show which branches or invalid states disappear while preserving ordering, contracts and failure handling. Apply this test to proposed abstractions too.

## Pattern signals

Check for these problems even when the code names no pattern. When a pattern improves on the simpler option, name it, map its roles to project symbols and explain the benefit and cost. Reuse an existing mechanism when it fits.

- **Strategy:** parallel switches select algorithms by provider. Group the rules behind one selection point; a map of functions can suffice.
- **State:** commands disagree on legal transitions. Start with one transition table; use handlers when behavior varies by state.
- **Adapter:** callers repeatedly translate SDK payloads or failures. Translate once at the boundary into a caller-owned contract.
- **Factory:** several callers pair clients, credentials and options. Centralize valid combinations in one construction function.
- **Builder:** callers assemble objects in multiple steps with interdependent options. Validate combinations at build time; prefer named arguments for simple defaults.
- **Facade:** clients repeat the same sequence of subsystem calls. Expose one use-case operation while preserving failure details callers need.
- **Decorator:** implementations repeat tracing or metrics around a shared operation. Wrap once, preserving errors and cancellation.
- **Chain of Responsibility:** entry points combine overlapping checks with inconsistent stop rules. Compose ordered handlers; keep a fixed sequence direct.
- **Observer:** a producer knows every independent subscriber. Publish a notification with explicit failure semantics; keep required ordered steps visible.
- **Command:** operations need queuing, replay or audit. Capture the request and its identity separately from the handler; check replay safety.
- **Template Method:** related implementations duplicate a fixed algorithm with varying steps. Centralize ordering and expose only those steps; prefer callbacks if inheritance adds no value.
- **Specification:** the same eligibility predicates recur in different combinations. Compose named rules and check that query and in-memory interpretations agree.
- **Value Object:** primitives carry repeated validation, units or equality rules. Enforce invariants at construction and compare by value.
- **Repository:** persistence details spread through business rules. Isolate domain-specific reads and writes; avoid duplicating an adequate ORM API.
- **Unit of Work:** related writes commit separately despite a shared invariant. Use one local commit and rollback boundary, reusing the ORM session where possible.
- **Optimistic Locking:** concurrent read-modify-write operations can overwrite changes. Check the expected version atomically on write and handle conflicts explicitly.
- **Cache-Aside:** repeated expensive reads tolerate bounded staleness. Load on misses; check expiry, invalidation after commit and stale refills racing with writes.
- **Circuit Breaker:** a failing dependency exhausts caller resources. Bound call duration, fail fast during outages and limit recovery probes.
- **Retry with Backoff:** transient failures warrant safe retries. Limit attempts within a deadline, add jitter and avoid multiplying retries across layers.
- **SAGA:** independent commits can leave a business operation partially complete.
- **Transactional Outbox:** a database change and a required event can succeed separately.
- **Idempotent Consumer:** a retry or redelivery can repeat a business effect.

For SAGA, Transactional Outbox or Idempotent Consumer signals, read [Distributed operations](references/distributed.md) before deciding how to handle failure. Check all matching signals; one mechanism need not cover the others.

## Twelve-Factor screen

Screen all twelve for applicability. Investigate only affected paths, including deployment effects of application code. Verify against project requirements and deployment evidence; a signal alone is not a violation.

1. **Codebase** — divergent app copies or environment-specific forks instead of one codebase across deploys.
2. **Dependencies** — undeclared tools, implicit host packages or drifting copies.
3. **Config** — committed secrets or hardcoded deploy-specific values instead of environment configuration.
4. **Backing services** — databases, queues, caches or APIs that cannot be reattached through configuration.
5. **Build, release, run** — runtime builds, self-modifying releases or missing artifact steps.
6. **Processes** — local state required across restarts or replicas.
7. **Port binding** — network services tied to a fixed host layout; skip non-service jobs, CLIs and libraries.
8. **Concurrency** — load-bearing work that cannot scale across processes.
9. **Disposability** — manual startup or lost in-flight work on shutdown.
10. **Dev/prod parity** — incompatible environment branches or substitute services.
11. **Logs** — local-file-only logging instead of event streams, hidden operational failures or leaked secrets.
12. **Admin processes** — migrations or repair tasks using different releases, config or dependencies.
