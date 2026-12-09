---
name: code-review
description: >-
  Perform structured code review for branches, diffs, pull requests, merge requests, commits, and uncommitted changes. Use for code-review requests in any language, including reviews for bugs, security/auth/RBAC risks, regressions, missing tests, API contracts, migrations, deployment risks, PII exposure, SOLID/DRY/KISS concerns, or implementation quality.
---

# Code Review

Use this skill when reviewing code changes. Focus on real defects, risks, regressions, missing tests, and unclear assumptions. Do not summarize the diff instead of reviewing it.

Compatible with **Cursor**, **Codex**, **OpenCode terminal**, and **OpenCode in VS Code** — use the citation format that matches the client rendering the response, not just the agent backend (see Code Citations).

## Output Language

Write findings in Russian by default.

Switch to English when any of these is true:

- The user writes the review request in English
- Repository docs (`README`, `AGENTS.md`, PR description) are clearly English-only
- The user explicitly asks for English output

Keep severity markers aligned with the output language: use `🔴 High`, `🟡 Medium`, and `⚪ Low` in English; use `🔴 Высокий`, `🟡 Средний`, and `⚪ Низкий` in Russian.

## Review Target

Determine the review target from the user request:

- Current branch against a base branch
- Uncommitted changes
- A specific commit
- A pull request or merge request
- A reviewer comment that needs verification
- A pasted diff or file list without git context

If the base branch is not specified, inspect local git context and infer the likely base. State the assumption when inference is uncertain.

If git is unavailable or the user pasted a diff, review the provided material directly. Do not block the review waiting for checkout.

## Workflow

1. **Establish context and scope.** Inspect repository status, identify the review target and base, and read project instructions such as `AGENTS.md`, `.cursor/rules`, `.ai`, or other repo agent docs before judging code. Identify available requirements and limitations of the supplied material.
2. **Map the impact.** Read the diff and surrounding code. Identify changed behavior, contracts, callers, consumers, persisted data, and side effects. Follow affected paths beyond changed lines when needed to understand the consequences.
3. **Review functional correctness and risks.** Trace expected behavior, boundary cases, and failure paths using Functional Correctness and Risk Checks. Start with the highest-risk affected paths.
4. **Review design and complexity.** Evaluate SOLID, DRY, and KISS in the context of the affected behavior and repository conventions. Report concrete consequences, not principle violations alone.
5. **Validate conclusions.** Inspect relevant tests, check hypotheses against code, and run minimal useful verification when practical (see Verification). Separate proven defects from assumptions and unanswered questions.
6. **Report.** Before finalizing, perform a separate SOLID/DRY/KISS pass over every in-scope changed subsystem and affected layer (see Pre-response Design Gate). Classify each design candidate as a confirmed finding, an open question, or not reportable. Include confirmed design findings in the same severity-sorted findings list as functional defects. Reconcile candidates with the latest review scope. Do not invent a finding merely to show checklist coverage. Briefly report design coverage and state explicitly if any in-scope subsystem did not receive this pass.

These are logical passes, not rigidly isolated phases. Read tests and run checks whenever they help validate a hypothesis. If design analysis exposes a behavioral defect, return to the affected functional scenario. Consider all applicable areas, but do not manufacture findings or list every inapplicable checklist item in the report.

Prefer targeted commands such as:

```bash
git status --short --branch
git diff --name-status <base>...HEAD
git diff --stat <base>...HEAD
git diff --unified=80 <base>...HEAD -- <files>
git diff --check <base>...HEAD
```

## Pre-response Design Gate

This gate is mandatory before sending the final review, including when no functional findings remain. Ensure a distinct design pass has been completed for every in-scope changed subsystem and affected layer; an already completed pass need not be repeated unless scope or evidence changes.

For each subsystem/layer, examine:

- **SOLID:** dependencies, responsibility boundaries, and applicable implementation/interface contracts.
- **DRY:** duplicated business rules or knowledge that must change together.
- **KISS:** the complexity of new or changed mechanisms, including unnecessary indirection, modes, and generalization.

Assess concrete consequences using Design Principles, not just principle names. Classify every identified design candidate:

- **Confirmed consequence:** include it in the common findings list with ordinary impact-based severity. If it is the cause of a functional defect, explain both in one finding rather than duplicating them.
- **Unproven risk:** put it in Open questions with the potential consequence and the evidence needed to resolve it. A broad hypothetical concern without a concrete code-based scenario does not qualify.
- **Style preference or no concrete risk:** do not report it as a finding or open question. Optional improvements remain subject to the explicit-request rule in Review Order and Severity.

Before sending, reconcile the candidate list and coverage with the user's latest scope. If the user excludes frontend, for example, reassess backend candidates and cross-layer assumptions rather than merely deleting the frontend finding. Do not infer that an in-scope risk disappeared because a related layer is excluded; explain any resulting evidence limitation without reviewing the excluded layer against the user's instruction.

The final response must briefly state which subsystems/layers received the design pass, the concrete design concerns checked, and what remains unreviewed and why. For a material architectural candidate already raised in the discussion, briefly explain its disposition if it is not a finding (for example, unresolved and moved to Open questions, or ruled out by a specific contract). Do not expose a ledger of every discarded preference or claim coverage that was not performed.

## Scope for Large Diffs

When the change set is large:

1. Start with high-risk paths: auth, permissions, migrations, API handlers, transactions, background jobs, external integrations.
2. Skim `git diff --stat` and `git diff --name-status` before deep reading.
3. Deprioritize unless they hide real risk:
   - lockfiles (`uv.lock`, `package-lock.json`, etc.)
   - generated or vendored code
   - pure formatting or rename-only churn
4. State what was reviewed deeply and what was only spot-checked.

## Review Order and Severity

Review order, risk coverage, and finding severity are separate concerns:

- **Review order:** start with paths with the greatest potential harm, such as authorization, data writes and migrations, public contracts, transactions, external integrations, and deployment. Adjust the order to the actual change; a background job may be the highest-risk path.
- **Risk coverage:** use the functional and design checks below to examine applicable failure modes. Category order is not a severity ranking.
- **Finding severity:** assess consequences, affected scope, and triggering conditions. Do not assign severity based on category alone. Keep confidence separate from severity: a potentially severe but unproven risk remains an open question.

Report design and maintainability issues only when they create a concrete correctness, security, operational, maintenance, or testability risk. Do not report style-only preferences or speculative refactoring opportunities. Include optional improvements only when requested, in a separate section rather than as defects.

## Change Summary

For a reviewable-sized diff, briefly describe the purpose and main behavioral or architectural changes in the reviewed branch before listing findings. Keep this summary as context for the findings, not as a substitute for review.

If the diff is too large to summarize reliably—such as when reviewing a new project—omit the summary or state only the high-level scope and explain the limitation.

## Functional Correctness and Risk Checks

Review the affected scenario from input to result, not only the edited statements. Apply the checks relevant to the change:

- **Requirements and behavior:** does the implementation satisfy available requirements and existing contracts? Are intended changes distinguished from accidental regressions? If requirements are unknown, ask rather than invent them.
- **Boundaries and input:** check missing, empty, invalid, and extreme values; defaults, validation, and boundary conditions.
- **State and data integrity:** check invariants, allowed state transitions, schema/model consistency, and data preservation during migrations or transformations.
- **Failure handling:** trace exceptions, timeouts, cancellation, and partial success. Check cleanup, rollback or compensation, and error propagation where relevant.
- **Concurrency and retries:** check races, atomicity, transaction boundaries, duplicate side effects, idempotency, and retry behavior.
- **Security and privacy:** check authentication, authorization at affected entry points, tenant/user isolation, untrusted input, and exposure of secrets or PII.
- **Compatibility:** check callers and consumers, API and serialization contracts, stored formats, and compatibility during migrations or rolling deployments.
- **Operations and resources:** check configuration and environment assumptions, resource lifecycle, unbounded work, and material performance regressions. Check whether relevant failures can be diagnosed without leaking sensitive data.

Use repository evidence and realistic triggering scenarios. A checklist item is a prompt for investigation, not proof of a defect.

## Design Principles (SOLID, DRY, KISS)

Evaluate changed code and affected relationships for concrete design problems introduced or worsened by the change. Do not give generic lectures or require abstractions solely to satisfy a principle; cite specific code and consequences.

**SOLID**

- **SRP:** are independent reasons to change coupled so that modifying one responsibility can break another?
- **OCP:** does extending behavior require repeated, risky edits across unrelated places? Would an extension point reduce a demonstrated risk without unnecessary complexity?
- **LSP:** does an implementation preserve caller expectations about preconditions, results, errors, and other promised behavior?
- **ISP:** must consumers depend on operations they do not need, or implementations provide dummy or misleading behavior?
- **DIP:** does coupling business rules to infrastructure prevent meaningful testing or independent changes to implementation details?

A conditional, a concrete dependency, or the absence of an interface is not a finding by itself.

**DRY**

- Look for duplicated knowledge: business rules, validation, mapping, or orchestration that express the same policy and must change together.
- Identify realistic drift risk, including inconsistent copies of the same rule already present in the repo or introduced by the change.
- Do not merge code merely because it looks similar. Different business semantics, boundary representations (DTO vs ORM), test fixtures, and trivial one-liners may justify duplication.

**KISS**

- Look for unnecessary abstraction layers, indirection, and general-purpose mechanisms without a demonstrated need.
- Check whether modes, flags, special cases, or control flow make a straightforward scenario unnecessarily difficult to understand or change.
- Check whether abstractions introduced for SOLID or DRY hide behavior or couple otherwise independent scenarios.
- Prefer the simplest solution that satisfies current requirements and constraints. Simplicity is not the fewest lines of code; required complexity is not a violation.

**Evidence threshold for design findings**

Every design finding must identify specific code, explain the mechanism of the problem, describe a realistic consequence, and propose a minimal proportionate improvement. Naming a principle is not evidence. Do not recommend a broad redesign when a local correction addresses the risk.

**Severity for design findings**

- Use **Medium** (Russian: `Средний`) for a demonstrated design problem with meaningful maintenance, testability, or behavioral consequences.
- Use **Low** (Russian: `Низкий`) for a concrete but limited risk, not a hypothetical refactoring opportunity.
- Use **High** (Russian: `Высокий`) only when the design flaw causes a confirmed serious failure as defined in Finding Header Format.
- If a design problem causes a functional defect, report the defect and explain the design cause in the same finding rather than duplicating it.

## Verification

Map affected scenarios and identified risks to existing tests before deciding what to run or report:

- Check whether assertions would actually detect the suspected failure, not merely execute the changed lines.
- Consider relevant boundary and failure scenarios as well as the happy path.
- A missing new test file is not a defect by itself. A test-gap finding must name the uncovered scenario and explain its concrete risk.
- When a confirmed defect needs a regression test, include that recommendation in the defect finding rather than reporting the same issue again as missing tests.

Run checks only when they are likely to add signal and the environment allows it:

- Run targeted tests when behavior changed and a related test file exists.
- Run linters or type checks only for the touched area when the project already uses them.
- Do not run the full test suite by default on large changes.
- If verification cannot run, say what was skipped and why.

Examples:

```bash
uv run pytest -v tests/path/to/test_file.py
uv run ruff check app/path/to/changed_module.py
```

## Confidence Rules

Separate confirmed findings from open questions.

Use a confirmed finding only when the code proves the problem.

Use an open question when the risk depends on unknown deployment, product requirements, external configuration, reviewer intent, or data that is not present in the repository.

When a risk is plausible but not proven, phrase it as a question or verification request, not as a confirmed defect.

Keep open questions separate from confirmed findings. Describe the potential consequence and the evidence or answer needed to resolve each question; do not assign a finding severity automatically. Missing access, unavailable requirements, and checks that could not run are verification limitations, not defects by themselves.

## Code Citations

Always include file path and line numbers. Do not cite code without a file and line reference.

Pick **one** format based on the environment you are running in. Never mix formats in the same finding.

Select by the client rendering the response. OpenCode running in a VS Code chat extension is not the OpenCode terminal. If the client is unknown, do not infer it solely from the availability of IDE tools; use the known environment's format and ask which client is used when troubleshooting navigation.

### Cursor

Use repository-relative paths. The opening fence must be on its own line (no list markers or text before it):

````markdown
```12:15:app/services/foo.py
def risky_call():
    ...
```
````

Do not use absolute filesystem paths unless the user explicitly needs them.

### Codex

Use a navigable markdown link plus a fenced code block. Prefer absolute paths when the workspace root is known:

````markdown
**Problematic code**

[file.py](/absolute/path/to/file.py:42):

```python
def risky_call():
    ...
```
````

Use repository-relative paths inside the code fence when absolute paths are unavailable. Also include `file.py:42` inline in prose when helpful.

### OpenCode in VS Code (`vyomeshupadhyay.vscode-opencode`)

For this extension, use an ordinary Markdown link with an absolute filesystem path and a colon-prefixed, 1-based line number. Keep the link label as plain text, not inline code, to avoid nested auto-linked file paths. Follow it with a short, ordinary fenced code snippet:

````markdown
**Problematic code**

[src/services/foo.py:42](/absolute/workspace/src/services/foo.py:42):

```python
def risky_call():
    ...
```
````

- Use a verified absolute path on the filesystem accessible to the VS Code extension. Do not invent a local equivalent of a remote server path.
- Prefer absolute targets because extension version 1.3.0 resolves relative links against its workspace directory, which may differ from the repository or session directory.
- Use `:42`, not `#L42`, `#L42-L45`, or `?line=42`. Version 1.3.0 parses a trailing colon-based line number, not line fragments or query parameters.
- Link to the first relevant line. Do not promise range selection; the response link handler in version 1.3.0 passes only the starting line to the editor.
- Percent-encode spaces and other URL-sensitive characters in the path when needed, while preserving the trailing `:42` line suffix. Do not wrap the link target in backticks.
- Do not use Cursor-specific fences or assume `vscode://` / `command:` links are supported.
- If an absolute path cannot be established, use a verified workspace-relative target and state that assumption. If the server and editor filesystems differ, explain that navigation cannot be guaranteed by citation formatting alone.

These rules are based on the extension's 1.3.0 link renderer and handler, not a universal OpenCode client contract. If navigation fails, request one exact failing citation, the extension version, and whether the session uses a local, remote, or multi-root workspace before claiming a cause or a fix.

### OpenCode terminal

Use a repository-relative `path:line` reference followed by a short, ordinary fenced code snippet. Do not use Cursor-specific line-range fences or assume Codex-style clickable navigation:

````markdown
**Problematic code**

`src/services/foo.py:42`:

```python
def risky_call():
    ...
```
````

## Finding Header Format

Every finding header must begin with a numbered severity marker, localized severity text, and a short title. Never rely on color alone. Use `🔴 High`, `🟡 Medium`, and `⚪ Low` in English; use `🔴 Высокий`, `🟡 Средний`, and `⚪ Низкий` in Russian.

Use these severity levels:

- **High / Высокий** — blocker before merge: confirmed serious security issue, data loss, broken deployment, migration breakage, major API regression, or high-confidence production failure.
- **Medium / Средний** — confirmed meaningful issue: a behavioral defect, a concrete test-coverage gap for risky behavior, or a design problem with material consequences that does not meet the High threshold.
- **Low / Низкий** — confirmed non-blocking issue with concrete but limited consequences, such as a small test gap or a minor maintainability risk.

Severity applies to confirmed findings. Put unresolved risks in Open questions, with their potential impact and required verification, rather than labeling them as confirmed High or Medium findings.

Do not use green for finding severity. Reserve green check marks only for explicitly positive confirmations.

## Required Finding Structure

For each finding, include a code citation, what is wrong, the likely impact, and how to improve it. Localize section titles to the output language. For Russian, use `Проблемный участок кода`, `Что сделано не так`, `К чему может привести`, and `Как сделать лучше`. Use the citation format that matches the current environment.

**Cursor example:**

````markdown
**1. 🔴 High - short title**

**Problematic code**

```12:15:app/services/foo.py
...
```

**What is wrong**

Explain the issue plainly. Assume the reader may not know the project.

**Likely impact**

Explain realistic impact and failure mode.

**How to improve**

Give a concrete, proportionate remediation and a relevant regression check where useful.
````

**Codex example:**

````markdown
**1. 🔴 High - short title**

**Problematic code**

[foo.py](/absolute/path/to/app/services/foo.py:12):

```python
...
```

**What is wrong**

Explain the issue plainly. Assume the reader may not know the project.

**Likely impact**

Explain realistic impact and failure mode.

**How to improve**

Give a concrete, proportionate remediation and a relevant regression check where useful.
````

English equivalent section titles: **Problematic code**, **What is wrong**, **Likely impact**, **How to improve**.

## Final Response

When applicable, start with the **Change summary** (Russian: **Суть изменений**) before the confirmed findings. Return confirmed findings sorted by severity (highest first). Then add:

- **What looks good** (Russian: **Что сделано хорошо**) — 1–3 concrete positives when they exist; omit this section if nothing meaningful merits praise.
- **Open questions** (Russian: **Открытые вопросы**) — unresolved risks, their potential consequences, and what evidence or answer would resolve them; keep these separate from confirmed findings
- **Design review coverage** (Russian: **Проверка архитектуры**) — briefly identify the subsystems/layers checked for SOLID/DRY/KISS and the concrete concerns examined; disclose any omitted in-scope pass and why. Explain the disposition of material architectural candidates already raised in the discussion when they do not appear as findings. Follow Pre-response Design Gate; do not list discarded style preferences.
- Verification performed
- Tests not run or residual risk
- Scope note for large diffs (what was deep-reviewed vs spot-checked)

If there are no confirmed findings, say that clearly without implying the absence of all risk. Mention any open questions, unverified scenarios, or verification limitations that remain. Do not invent findings to demonstrate checklist coverage.

## Review Style

Be direct, evidence-backed, and specific. Include file and line references. Do not claim something is fixed unless live code proves it. Do not bury serious issues in a summary.
