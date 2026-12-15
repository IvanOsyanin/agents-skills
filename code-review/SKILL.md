---
name: code-review
description: >-
  Perform structured code review for branches, diffs, pull requests, merge requests, commits, and uncommitted changes. Use for code-review requests in any language, including reviews for bugs, security/auth/RBAC risks, regressions, missing tests, API contracts, migrations, deployment risks, PII exposure, SOLID/DRY/KISS, design patterns, twelve-factor concerns, or implementation quality.
---

# Code Review

Use this skill when reviewing code changes. Look for defects, risks, regressions, missing tests, and unclear assumptions. The report shape is Final Response. Cite code in the format of the client that renders the response (see Code Citations), not the agent backend.

Compatible with **Cursor**, **Codex**, **OpenCode terminal**, and **OpenCode in VS Code**.

## Output Language

Write findings in Russian by default. Switch to English when the user writes the request in English, repository docs (`README`, `AGENTS.md`, PR description) are clearly English-only, or the user asks for English.

Severity labels are in Finding Header Format. Match them to the output language.

## Review Target

Determine the review target from the user request:

- Current branch against a base branch
- Uncommitted changes
- A specific commit
- A pull request or merge request
- A reviewer comment that needs verification
- A pasted diff or file list without git context

If the base branch is not specified, infer it from local git context and state the assumption when inference is uncertain. If git is unavailable or the user pasted a diff, review that material. Do not wait for a checkout.

## Workflow

1. **Context.** Inspect repository status, identify the target and base, and read project instructions such as `AGENTS.md`, `.cursor/rules`, `.ai`, or other repo agent docs before judging code. Note requirements and limits of the supplied material.
2. **Impact.** Read the diff and surrounding code. Identify changed behavior, contracts, callers, consumers, persisted data, and side effects. Follow affected paths beyond the changed lines when the consequence depends on them.
3. **Functional review.** Trace the scenario from input to result, starting with the highest-risk paths (see Functional Correctness and Scope for Large Diffs).
4. **Design pass.** Apply Design Principles and the Pre-response Design Gate to every in-scope subsystem and affected layer.
5. **Twelve-factor pass.** When the diff touches build, config, processes, logging, or operations, check the implicated factors.
6. **Validate.** Compare risks with tests and run a minimal useful check when practical (see Verification). Separate proven defects from assumptions.
7. **Report.** Run the design gate, then write Final Response. The gate is mandatory even when no functional findings remain.

Passes can interleave. If design analysis exposes a defect, return to that scenario. Do not manufacture findings or recommendations, and do not list inapplicable checklist items.

Prefer targeted commands:

```bash
git status --short --branch
git diff --name-status <base>...HEAD
git diff --stat <base>...HEAD
git diff --unified=80 <base>...HEAD -- <files>
git diff --check <base>...HEAD
```

## Pre-response Design Gate

Before sending, classify every design candidate for each in-scope subsystem. Repeat a pass only if scope or evidence changed.

- **Finding:** a current failure of correctness, security, operations, or testability. Use Finding Header severity. If the design causes a functional defect, one finding explains both.
- **Recommendation:** the evidence bar in Design Principles is met, current behavior holds, and the cost is the next change (repeated edits, drift, or an abstraction that serves one case). Put it in Design recommendations even when the user did not ask for a refactor. Do not promote it to a severity finding.
- **Open question:** a plausible risk the code does not prove. State the consequence and the missing evidence. A hypothetical with no code scenario does not qualify.
- **Omit:** style, naming, taste, or no concrete next-change cost, unless the user asked for nits. A conditional, a concrete dependency, or a missing interface is not enough on its own.

If the user narrows scope, reassess the candidates that remain and any cross-layer assumptions. A risk still in scope does not disappear with an excluded layer; state the evidence limit and do not review the excluded layer.

## Scope for Large Diffs

1. Start where harm is greatest: auth, permissions, data writes, migrations, public contracts, transactions, background jobs, external integrations, deployment. A job may outrank a handler.
2. Skim `git diff --stat` and `git diff --name-status` before deep reading.
3. Deprioritize lockfiles, generated or vendored code, and format or rename churn unless they hide risk.
4. State what was deep-reviewed and what was spot-checked.

Checklist order is not a severity ranking. Severity follows consequences, scope, and trigger conditions (Finding Header Format). An unproven risk stays an open question (Confidence Rules).

## Functional Brief

Every report opens with **Суть изменений** (English: **Functional brief**), before findings.

In a few sentences, state the behavior a caller, user, or operator gains, changes, or loses, and the boundary that moved when the diff shows it (API, job, UI, schema, integration, config). Mention unchanged behavior only when a finding needs that boundary. Base this on traced behavior, not a file list. If intent is unclear or the diff is too large, state what is visible and what you could not establish. Do not omit the brief, and do not walk the diff file by file.

## Functional Correctness and Risk Checks

Apply the checks the change can actually break:

- **Requirements and behavior:** does the implementation satisfy available requirements and existing contracts? Separate intended changes from accidental regressions. If requirements are unknown, ask rather than invent them.
- **Boundaries and input:** missing, empty, invalid, and extreme values; defaults, validation, and boundary conditions.
- **State and data integrity:** invariants, allowed transitions, schema consistency, and data preservation across migrations or transformations.
- **Failure handling:** exceptions, timeouts, cancellation, and partial success. Check cleanup, rollback or compensation, and error propagation.
- **Concurrency and retries:** races, atomicity, transaction boundaries, duplicate side effects, idempotency, and retry behavior.
- **Security and privacy:** authentication, authorization at affected entry points, tenant or user isolation, untrusted input, and exposure of secrets or PII.
- **Compatibility:** callers and consumers, API and serialization contracts, stored formats, and rolling deploys or migrations.
- **Operations and resources:** configuration assumptions, resource lifecycle, unbounded work, and material performance regressions. Failures should be diagnosable without leaking sensitive data.

A checklist item is a prompt for investigation, not proof of a defect. Use repository evidence and a realistic triggering scenario.

## Design Principles (SOLID, DRY, KISS, patterns)

Judge problems the change introduces or worsens. Every finding and recommendation needs specific code, the mechanism, a realistic consequence, and a minimal fix. A consequence is a current failure or a concrete cost on the next change of that code. A principle or pattern name is not evidence. Do not propose a broad redesign when a local correction is enough, and do not drop a recommendation that meets this bar because it is not a merge blocker.

Stay silent when duplication is justified, the abstraction pays for itself, or a pattern would only add structure. Speak when a case below is visible in the diff.

**SOLID**

- **SRP:** independent reasons to change are coupled, so editing one can break the other.
- **OCP:** extending behavior takes repeated risky edits in unrelated places, and a small extension point would remove that risk.
- **LSP:** an implementation breaks caller expectations about preconditions, results, or errors.
- **ISP:** a consumer must depend on operations it does not use, or an implementation supplies dummy behavior.
- **DIP:** a business rule is tied to infrastructure so it cannot be tested or swapped on its own.

**DRY.** The same business rule, validation, mapping, or orchestration now exists in more than one place that must stay in sync, and the change touches one of them. Drift between copies counts. Do not merge code that looks similar but differs in business meaning, boundary shape (DTO vs ORM), test fixtures, or trivial one-liners.

**KISS.** A new layer, mode, flag, or generic mechanism serves one current scenario and obscures it, or a SOLID/DRY abstraction hides behavior. Required complexity is fine. Simplicity is not the fewest lines.

**Patterns.** Name a pattern only when the diff already shows the problem and a small use of it helps:

- Diverging type or mode switches — polymorphism or Strategy.
- Business logic bound to one SDK, client, or storage API so a test or a replacement is blocked — a narrow port or adapter at that boundary.
- A multi-step flow whose order and failure handling are scattered — make the sequence explicit.
- The change bypasses an existing project pattern, so the same job has two paths.

Do not recommend a catalog pattern, or a new type, interface, or package, when a local simplification is enough.

**Recommendation format.** No severity marker. Title like **DRY — duplicated refund rule**. Principle and pattern names stay in Latin letters. Then the citation for this environment, then one paragraph: what is strained, what the next change gets wrong, and the smallest fix.

## Twelve-Factor Check

Check only factors the diff implicates. A confirmed operational consequence is a finding and names the factor. A missing deploy fact is an open question.

In **Проверка по 12 факторам** (English: **Twelve-factor check**), write one line per implicated factor: satisfied, finding number, or open question. If none apply, say in one sentence that the change does not touch build, config, processes, or operations. Do not list all twelve.

1. **Codebase** — one codebase, many deploys. Flag a second divergent copy of the app, or an environment-specific fork of logic that should be config.
2. **Dependencies** — declare and isolate dependencies. Flag an undeclared runtime or tool, or a copy that can drift from the declared dependency.
3. **Config** — deploy-varying config lives in the environment. Flag committed secrets, credentials, hostnames, or other environment-specific values. Leave non-secret defaults the project already treats as code.
4. **Backing services** — databases, queues, caches, and external APIs are attached resources. Flag a hardcoded location or credential, or a local-only resource production cannot attach the same way.
5. **Build, release, run** — keep the stages separate. Flag runtime code that builds assets, mutates its own deploy, or depends on a step missing from the release artifact.
6. **Processes** — processes are stateless. Flag process-local state that must survive restart or be shared across instances, such as in-memory sessions or local disk as the system of record, unless the repo already accepts that.
7. **Port binding** — a service exports itself by binding a port. Flag a new network service that assumes a fixed machine layout. Skip libraries, CLIs, and jobs that are not services.
8. **Concurrency** — scale out by adding processes. Flag a load-bearing path that can scale only by enlarging one process, such as unbounded in-process work or a singleton worker with no horizontal path.
9. **Disposability** — fast start, graceful stop. Flag a new long-running worker or server that drops in-flight work on shutdown, or startup that needs manual steps, when that path is in the diff.
10. **Dev/prod parity** — keep environments similar. Flag a behavior branch that exists only outside production, or a substituted backing service the change does not keep compatible.
11. **Logs** — logs are an event stream on stdout or stderr. Flag a logger that writes only to a local file, swallows operational failures, or writes secrets.
12. **Admin processes** — one-off admin tasks run in the same release, with the same config and dependencies. Flag a migration, repair, or management command on a different config or dependency set, or a manual procedure that will drift from the app.

## Verification

Map risks to existing tests before deciding what to run or report:

- An assertion must be able to catch the suspected failure, not merely execute the changed lines.
- Include boundary and failure scenarios, not only the happy path.
- A missing test file is not a defect. A test-gap finding names the uncovered scenario and its concrete risk.
- When a confirmed defect needs a regression test, put that in the defect finding. Do not file the same issue again as a missing test.

Run a check when it is likely to add signal and the environment allows it. Prefer a targeted test, linter, or type check for the touched area. Do not run the full suite by default on a large change. If a check cannot run, say what was skipped and why.

## Confidence Rules

A finding requires the code to prove the problem. An open question is a plausible risk that depends on deployment, requirements, configuration, reviewer intent, or data not in the repo. State the potential consequence and the evidence that would resolve it. Do not assign a severity. Missing access, unknown requirements, and checks that could not run are verification limits, not defects.

## Code Citations

Always include a file path and line numbers. Pick one format for the whole review.

Select by the client that renders the response. OpenCode in a VS Code chat extension is not the OpenCode terminal. If the client is unknown, do not infer it only from IDE tools; use the known environment's format, and ask which client is used when navigation fails.

### Cursor

Repository-relative paths. The opening fence is on its own line, with no list marker or text before it:

````markdown
```12:15:app/services/foo.py
def risky_call():
    ...
```
````

Use an absolute filesystem path only when the user explicitly needs it.

### Codex

A navigable markdown link plus a fenced block. Prefer an absolute path when the workspace root is known:

````markdown
**Problematic code**

[file.py](/absolute/path/to/file.py:42):

```python
def risky_call():
    ...
```
````

If the absolute path is unknown, use a repository-relative path inside the fence and `file.py:42` in prose.

### OpenCode in VS Code (`vyomeshupadhyay.vscode-opencode`)

An ordinary Markdown link with an absolute filesystem path and a colon-prefixed, 1-based line number. The link label is plain text, not inline code. Then a short ordinary fence:

````markdown
**Problematic code**

[src/services/foo.py:42](/absolute/workspace/src/services/foo.py:42):

```python
def risky_call():
    ...
```
````

These constraints match extension 1.3.0:

- Use an absolute path on a filesystem the extension can read. It resolves relative links against its own workspace, which may not be the repo. Do not invent a local path for a remote file.
- The target ends in `:42`. Do not use `#L42`, `#L42-L45`, `?line=42`, or backticks around the target. Percent-encode spaces and other URL-sensitive characters, and keep the `:42` suffix. The handler opens only that first line.
- Do not use Cursor fences or `vscode://` / `command:` links.
- If no absolute path exists, use a verified workspace-relative target and say so. If the server and editor filesystems differ, navigation is not guaranteed by formatting. When it fails, ask for one exact citation, the extension version, and whether the workspace is local, remote, or multi-root before naming a cause.

### OpenCode terminal

A repository-relative `` `path:line` `` reference, then a short ordinary fence. Do not use Cursor line-range fences or assume Codex links work:

````markdown
**Problematic code**

`src/services/foo.py:42`:

```python
def risky_call():
    ...
```
````

## Finding Header Format

Every finding header starts with a numbered severity marker, the localized severity word, and a short title. Do not rely on color alone.

- English: `🔴 High`, `🟡 Medium`, `⚪ Low`
- Russian: `🔴 Высокий`, `🟡 Средний`, `⚪ Низкий`

Severity levels:

- **High / Высокий** — blocker before merge: confirmed serious security issue, data loss, broken deployment, migration breakage, major API regression, or a high-confidence production failure.
- **Medium / Средний** — a confirmed behavioral defect, a risky test gap, or a design problem with a current-path consequence, short of High.
- **Low / Низкий** — a confirmed limited consequence, such as a small test gap. Next-change cost without a current failure is a design recommendation, not a Low finding.

Do not use green for severity. A green check is only for an explicit positive confirmation.

## Required Finding Structure

For each finding: a citation, what is wrong, the likely impact, and how to improve it. Assume the reader may not know the project. Give a proportionate fix and a regression check when it would catch the defect.

Russian section titles: `Проблемный участок кода`, `Что сделано не так`, `К чему может привести`, `Как сделать лучше`. English: **Problematic code**, **What is wrong**, **Likely impact**, **How to improve**.

````markdown
**1. 🔴 Высокий — short title**

**Проблемный участок кода**

<citation for this client>

**Что сделано не так**

...

**К чему может привести**

...

**Как сделать лучше**

...
````

## Final Response

1. **Суть изменений** / **Functional brief**.
2. Findings, highest severity first. If there are none, say so. That is not a claim that no risk remains.
3. **Рекомендации по проектированию** / **Design recommendations** — items that meet the evidence bar and are not defects. Omit the section when there are none.
4. **Что сделано хорошо** / **What looks good** — 1–3 concrete positives, or omit.
5. **Открытые вопросы** / **Open questions**.
6. **Проверка архитектуры** / **Design review coverage** — subsystems that received the design pass, the concerns examined, and any omitted in-scope pass with the reason. If a material candidate from the discussion is neither a finding nor a recommendation, say how it was classified. Coverage does not replace recommendations. Do not list discarded style preferences or claim a pass that did not happen.
7. **Проверка по 12 факторам** / **Twelve-factor check**.
8. Verification performed, checks skipped, and residual risk.
9. On a large diff, what was deep-reviewed and what was spot-checked.

Do not invent findings or recommendations to show checklist coverage. Do not bury a serious issue in the brief. Be direct, and do not claim something is fixed unless the current code proves it.
