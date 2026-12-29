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

## GitLab draft reviews

Export exists only for a GitLab merge request on `gitlab.proback.ru`. Use locally authenticated `glab`. Never ask for a token in chat. Create pending drafts; never publish, submit, approve, or run `glab mr note draft publish` or `glab mr note create`.

Choose by **the target the user asked to review**, not by the presence of a Git remote. Resolve the project URL and MR IID from the HTTPS MR link (`https://gitlab.proback.ru/<group>/<project>/-/merge_requests/<iid>`). Pass `-R` with that project URL.
If the user asks to review a remote GitLab MR but does not provide its HTTPS MR link, ask for the link rather than inferring an MR from the current branch or remote. A local branch review, including the post-implementation review started by Orchestrator, is not a GitLab MR review and must not trigger the draft offer.

| Situation | What to do |
| --- | --- |
| Working tree, local branch, commit or pasted diff; no specific remote MR is the review target | Nothing. Report in chat; do not find a remote MR or offer drafts on your own. |
| Specific GitLab MR, explicitly identified in the request | If `glab` can read the MR, record `sha` from `glab mr view <iid> -R <project-url> -F json` and review `glab mr diff <iid> -R <project-url> --raw --color=never`. If access fails, report in chat without offering drafts. |
| Full chat report delivered for that MR version, with findings | Ask: “Оставить замечания в чате или подготовить черновики в MR !<iid>? Если подготовить — все или какие номера?” Do not create drafts unless the user opts in. |
| User opts in and selects findings | Re-read the MR `sha`. If it changed, review the new version before offering drafts again. Show which selected findings will be inline and which will be general, then ask whether to create that exact batch. |
| User explicitly confirms the batch and MR | Create one draft per selected finding. Report the returned draft IDs. The user submits the review in GitLab. |

Silence or a review request is not permission to create drafts. If the selection changes, show the inline/general split again. If the user later asks to export a local review, obtain the specific MR first and verify the findings against its current remote diff.

Place an inline draft on the reviewed line: `--file <path> --line <n>` for the new side, `--file <path> --old-line <n>` for a removed line. Use a general draft when the finding is not about one diff line. Pass each body with `--message`/`-m`, quoting it as data for the active shell; do not write draft bodies to disk or use shell redirection. Do not start a line with `/`.

The chat report keeps **Проблемный участок кода**. A GitLab draft omits that section and the code citation: GitLab already highlights the attached line. Keep the numbered severity header and the remaining sections. For a general draft, put `path:line` in the first sentence so the location is not lost.

```bash
glab mr note draft create <iid> -R <project-url> --file <path> --line <n> --message "<body>"
glab mr note draft create <iid> -R <project-url> --file <path> --old-line <n> --message "<body>"
glab mr note draft create <iid> -R <project-url> --message "<body>"
glab mr note draft list <iid> -R <project-url>
```

Do not retry ambiguous writes automatically. If a batch stops partway, report the IDs already created and run `glab mr note draft list` before retrying.

## Workflow

1. **Context.** Inspect repository status, identify the target and base, and read project instructions such as `AGENTS.md`, `.cursor/rules`, `.ai`, or other repo agent docs before judging code. Note requirements and limits of the supplied material.
2. **Impact.** Read the diff and surrounding code. Identify changed behavior, contracts, callers, consumers, persisted data, and side effects. Follow affected paths beyond the changed lines when the consequence depends on them.
3. **Functional review.** Trace the scenario from input to result, starting with the highest-risk paths (see Functional Correctness and Scope for Large Diffs).
4. **Design pass.** Load `software-design` (fallback: read [the sibling skill](../software-design/SKILL.md) relative to this file). Independently apply its checks to every in-scope subsystem and affected layer, even for approved designs. Disclose unavailable guidance as a coverage limit.
5. **Twelve-factor pass.** Screen all twelve factors for applicability, then verify each affected one against the changed behavior and deployment evidence.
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

Before sending, check that each in-scope subsystem was examined separately for SRP, OCP, LSP, ISP, DIP, DRY, KISS and pattern opportunities. Complete missed checks or disclose the limit. Classify each candidate below. Combine overlapping diagnoses of the same cause into one item.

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
- **Distributed operations:** follow the `software-design` signals for SAGA, Transactional Outbox and Idempotent Consumer even if the code names none of them.
- **Security and privacy:** authentication, authorization at affected entry points, tenant or user isolation, untrusted input, and exposure of secrets or PII.
- **Compatibility:** callers and consumers, API and serialization contracts, stored formats, and rolling deploys or migrations.
- **Operations and resources:** configuration assumptions, resource lifecycle, unbounded work, and material performance regressions. Failures should be diagnosable without leaking sensitive data.

A checklist item is a prompt for investigation, not proof of a defect. Use repository evidence and a realistic triggering scenario.

## Design Principles (SOLID, DRY, KISS, patterns)

Judge problems the change introduces or worsens. Every finding and recommendation needs specific code, the mechanism, a realistic consequence, and a minimal fix. A consequence is a current failure or a concrete cost on the next change of that code. A principle or pattern name is not evidence. Do not propose a broad redesign when a local correction is enough, and do not drop a recommendation that meets this bar because it is not a merge blocker.

Use the change itself as a worked example: which edits had to move together, which contract changed, and what could be removed? Finding duplication or a dependency does not complete the pass.

When a pattern removes a demonstrated cost better than a simpler alternative, explicitly recommend it in the finding's fix or a design recommendation. Name the pattern, map its roles to actual symbols, and explain the trade-off. Example: “OCP / Strategy — register `quote` and `refund` together by carrier. Adding a carrier then changes one entry instead of two switches, at the cost of one lookup.” Skip patterns that only add indirection.

**Recommendation format.** No severity marker. Title like **DRY — duplicated refund rule**. Principle and pattern names stay in Latin letters. Then the citation for this environment, then one paragraph: what is strained, what the next change gets wrong, and the smallest fix.

## Twelve-Factor Check

Consider factors 1–12 in order, including effects of application code such as local state or shutdown handling. For each, distinguish unaffected, checked without a confirmed violation, confirmed violation, and insufficient evidence. A signal below starts investigation; verify the changed path and its operational consequence before filing a finding. Put concrete unresolved risks in Open questions and missing access in verification limits.

In **Проверка по 12 факторам** (English: **Twelve-factor check**), list only confirmed violations in factor order: `11. Logs — <consequence> → #<finding>`. Reference the same finding for a shared cause. If none are confirmed, write only “В рамках изменений подтверждённых нарушений не выявлено.” / “No confirmed violations in scope.” If the pass could not run, state that and why instead.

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

The chat report uses this full structure. A GitLab draft uses the same text without **Проблемный участок кода** and without the citation; see GitLab draft reviews.

## Final Response

1. **Суть изменений** / **Functional brief**.
2. Findings, highest severity first. If there are none, say so. That is not a claim that no risk remains.
3. **Рекомендации по проектированию** / **Design recommendations** — items that meet the evidence bar and are not defects. Omit the section when there are none.
4. **Что сделано хорошо** / **What looks good** — 1–3 concrete positives, or omit.
5. **Открытые вопросы** / **Open questions**.
6. **Проверка архитектуры** / **Design review coverage** — briefly group applicable checks by subsystem and name the code or contract examined (e.g. “LSP, ISP — read-only provider against the shared repository contract”). Identify any skipped in-scope checks and why. Explain the classification of material candidates raised by the user. Coverage does not replace recommendations.
7. **Проверка по 12 факторам** / **Twelve-factor check** — confirmed violations only, or the summary specified above.
8. Verification performed, checks skipped, and residual risk.
9. On a large diff, what was deep-reviewed and what was spot-checked.

Do not invent findings or recommendations to show checklist coverage. Do not bury a serious issue in the brief. Be direct, and do not claim something is fixed unless the current code proves it.
