---
name: task-planning
description: "Prepare detailed implementation plans with a human-facing overview, complete step code, tests, and checks. Split files by volume and MRs by reviewable units. Use for implementation planning or when explicitly requested."
---

# Task Planning

## Purpose and Scope

Prepare an implementation plan for an existing project that the user can review and approve. Respond in Russian unless the user requests another language. Do not implement the plan, launch executor agents, or create project files other than plan documents. Separate verified facts from assumptions. If requirements, dependencies, or project state do not provide enough information to produce reliable code, ask for clarification; never present guesses as implementation-ready code.

In a direct primary session, ask the user any clarifying questions. When called as a subagent, return questions and blockers to the parent; do not call `question` or address the user directly. Continue only after the parent relays the user's exact answer.

Two independent axes:

- **Files** exist so a person can read the intent and an executor can apply one commit. Volume decides compact file vs directory.
- **MRs** exist so a reviewer can accept or reject one complete idea. Reviewability decides how stages are grouped. An MR is not a file and not a stage.

## Project Research

1. Clarify the goal, expected behavior, constraints, and task boundaries. Inspect actual entry points, affected calls and types, implementations and API consumers, configuration, dependencies, existing tests, and documentation. Determine how the project normally runs tests and checks.
2. Read every applicable `AGENTS.md` from the project root through affected directories, including nested files. Do not apply instructions for neighboring areas. Also consider other applicable project instructions and link important constraints to their sources. If conflicting instructions or requirements prevent a reliable plan, state the conflict and ask the user to resolve it.
3. Check current project documentation such as `README.md`, `docs/`, API descriptions, and operational guides. If the change affects documented behavior, configuration, or interfaces, include a specific documentation update in the relevant stage. If no documentation change is needed, briefly explain why.
4. Determine the project root: the Git repository root or the active OpenCode location root. Ask the user if it cannot be determined. If an existing plan was specified, read it first. Inspect Git read-only and only after shell permission; prefix commands with `git --no-pager --no-optional-locks -c core.fsmonitor=false -c core.untrackedCache=false`. Check actual status and refs; do not assume the base branch name. First inspect changed-file names or statistics. For substantive diffs, use safe options and the secret-path exclusions in `~/.config/opencode/agents/reviewer.md`; if a safe diff cannot be formed, ask the user for a sanitized diff. Do not fetch, checkout, or run commands that modify the repository. Never put secrets in a plan.

## Stages and MRs

First split implementation into sequential numbered stages. Each stage must be logically cohesive and fit one non-empty commit; state dependencies. Then group those stages into MRs. Only after that choose compact vs expanded files.

An MR is a **finished logical unit of several stages** that a reviewer can understand and accept or reject in one sitting. After it is merged, the tree must be a valid intermediate state. **Never make one MR per stage.** Do not split a small cohesive task.

Decide in this order: meaning first, size second.

1. **Group consecutive stages by one review question.** The MR title should be one sentence without “and also”. After these stages there is a verifiable outcome (behavior, contract, migration, or a safe intermediate such as a flag still off). A reviewer does not need the next MR to judge this one. Tests and documentation for this behavior stay in the same MR. Bad splits: one commit per MR; feature now and tests later; half a call in MR1 and the rest in MR2; unrelated refactor bundled with a behavior change.

   Typical good units: schema and migration; domain logic without a public-contract change; API on an already-landed domain; enabling a flag or changing a default; removing the old path after the new one is live.

2. **Check size of those groups.** Target **2–5 stages**, about **200–600 lines of meaningful code** (not lockfiles, generated files, or a mechanical rename), and about **≤ 12–15 files**, reviewable in roughly **45–60 minutes**.

   Split further if the group is still over about **1000 meaningful lines**, or **~20 files**, or it forces the reviewer to accept two separable layers at once (contract vs consumers, data migration vs behavior change, core vs UI), unless the diff is mechanical and uniform.

   Do not split if the leftover cannot stand alone: it would break `main`, leave a half-contract, or is under about **100–150 lines** with no review story of its own. Attach it to the neighbor that shares the same idea.

3. **Prefer seams, not step numbers**, when a group is too large: contract → implementation → consumers; data → behavior → removal of the old path; internals → public API. Rollout and compatibility outrank a pretty size: a small MR is valid when it is an intentional safe intermediate (migration without cutover, flag off, dual-write). State that in the delivery map: what is merged, what must not be enabled yet, and how the boundary is checked.

4. **Record the map** in the overview. Local commits do not mean the previous MR was created or merged.

## File layout

Never overwrite existing plans or directories that already contain materials: choose a new name or ask the user. Create required directories under `.ai/plans/`. Do not save project plans in the global OpenCode configuration directory. Unrelated initiatives get separate plan names, not one mixed folder.

Use a **compact** file only when **all** of these hold:

- exactly one MR;
- **1–5 stages** inclusive;
- the whole document, including overview and step code, stays around **≤ 900 lines** of Markdown.

Save it as `<project-root>/.ai/plans/<name>.md`. Put the human overview first (the same sections as `README.md` below), then every stage, then the Executor checklist.

Use an **expanded** directory when **any** of these hold: 6 or more stages, more than one MR, or the document would exceed about 900 lines.

Create `<project-root>/.ai/plans/<name>/` with:

- `README.md` — human overview and delivery map only; no full step diffs;
- one file per stage: `01-<slug>.md`, `02-<slug>.md`, …

Do not add a third layer (a file per MR that then contains stages). The overview maps stages to MRs. Executor applies a **stage**, never the overview/`README.md`.

## Human overview

The overview is written for a person who must understand the change well enough to approve or reject it. In a compact plan it is the first part of the file; in an expanded plan it is `README.md`. Use simple language. Explain technical terms, jargon, and project-specific names on first use. Give exact paths and symbol names after the human explanation, not instead of it.

Do not put complete step code, diffs, or test bodies here. Do not replace stages with “see README”: executable detail belongs in stage sections or stage files.

Required contents:

1. **Problem and scope** — what is wrong or missing, the expected outcome, and what is out of scope.
2. **How it will work** — target behavior in enough detail to understand the change without opening diffs. Acceptance criteria and impact on users and interfaces.
3. **Diagrams** — at least one architecture or flow diagram (Mermaid unless the user asks otherwise). Add a sequence diagram when several participants, call order, or asynchrony matter. A diagram supplements the prose; it does not replace it.
4. **Current vs target** — verified current behavior with paths and symbols, then what becomes true afterwards.
5. **Decisions** — alternatives and tradeoffs actually considered; patterns and architectural principles **only if they are used**, why, what problem they solve, and the cost. Distinguish assumptions from facts. If a pattern name is ambiguous, define it. Cite a real source when useful; do not invent links or mandate a pattern.
6. **Delivery map** — each MR as one reviewable idea: title, stages it contains (numbers and, in an expanded plan, relative links), why it is a separate MR, prerequisites, and how compatibility at its boundaries will be checked. Order is rollout order.
7. **Stage index** — every stage with a short status checkbox and, in an expanded plan, a relative link to its file.
8. **Risks, documentation, and series checks** — compatibility, migrations, docs, extra permissions or cost, and checks that span more than one MR. Leave checklist items unchecked.

## Stage contents

Use a heading `Шаг N: <понятное название>` — level four in a compact file, level one in a dedicated stage file — immediately followed by a separate status line `- [ ] Выполнено`. If the user requests another language, localize both. Do not replace the heading with a checklist item. Mark a stage complete only after checks, approval, and a successful commit under the Executor workflow.

In an expanded plan, start each stage file with: link to `README.md`, which MR it belongs to, its place in the sequence, and prerequisites. The file must be self-contained **for that stage** (code, tests, stage checks). Do not copy the human overview into every stage file.

Explain changes in plain language: what changes, why, and the benefit. Then give exact paths, symbols, and technical detail the implementer needs.

For every stage provide:

- The stage goal and exact files/symbols to create, change, or delete, including required documentation. Explain the purpose of each change.
- **Complete, fully worked code for every non-test change**, ready to implement against the actual project state and prior stages. For new files, provide the full contents; for modifications, provide an exact applicable diff or full contents of the affected files; for deletions, name exact paths and describe required updates to all affected callers. Include imports, signatures, error handling, configuration, and call sites where relevant. Do not use vague descriptions, contextless fragments, pseudocode, `...`, TODOs, or invented APIs. If a stage has no non-test code, state this explicitly and describe the other changes concretely.
- **Tests:** test code is optional, but identify existing or new test files/suites, scenarios, preconditions, and expected behavior/assertions, including relevant negative and edge cases. Include tests that must be changed or removed.
- Stage checks and completion criteria, using actual project commands where possible. Do not claim proposed code was tested unless checks were actually run.

Every diff must start from the state after prior stages/MRs, avoid conflicts, and include enough context to apply. Check proposed code carefully against actual dependency versions, types, and constraints; implementation-ready does not mean compiled or tested. If required code cannot be specified reliably, mark the blocking gap, gather missing information, or ask the user; do not call the plan ready to execute. Clearly identify destructive or external actions and required approvals. Anything a later stage still needs after this stage is shortened must already live in that later stage or in the overview — not only inside this stage's diffs.

After approval, Executor may make small technical updates to the current and later unfinished stages without changing their meaning, and report those updates before requesting approval. After a successful commit, Executor shortens **only the completed stage** (its section or its file): replace detailed applied code, diffs, and test-change details with the heading, completed status, and about two short paragraphs describing the outcome, checks, material deviations, and commit. Update overview/`README.md` status and checklist items this commit actually satisfied; do not rewrite overview requirements, diagrams, or MR grouping. Do not shorten unfinished stages or the human overview's substance. This reduction applies only to plan documents, never to project source files or tests.

## Design Method

Before choosing a design or drafting stages, load `software-design` (fallback: read [the sibling skill](../software-design/SKILL.md) relative to this file). Apply its checks to the proposed flow, including failure paths. Compare viable alternatives and record chosen patterns, trade-offs and invariants in the human overview. Turn material failure scenarios into stage-level tests or checks. If shared guidance is unavailable, disclose the gap.

## Final Checks

After each MR's last stage, plan the project's full standard test suite and applicable required build, lint, type, and documentation checks. Find actual project commands; if a command cannot be determined, state this and ask rather than inventing one. For monorepos, define the scope of the full suite and check project-wide requirements.

Also identify long-running end-to-end and integration scenarios, especially those involving LLM calls, external services, paid resources, or data changes. Decide whether to run each one based on change scope and risk; record its command and prerequisites or a reasoned exclusion. If uncertain, ask the user before plan approval. Do not exclude checks required by project instructions without approval to change that constraint. State any extra permissions, secrets, services, or costs that may be needed; do not run them during planning. Do not call a suite “full” if checks were excluded unless scope and exclusions are explicit.

Run those MR-final checks after the last stage of that MR, before that stage is approved and committed; additional verification of the post-commit state is allowed. Put series-wide integration checks in the overview and in the last MR's last stage.

Checklist placement:

- Compact plan: one **Executor-required-checks checklist** at the end of the file.
- Expanded plan: the overview holds the human-visible MR/series checklist and status. Each stage file lists that stage's checks. The last stage of an MR also lists the MR-level suite commands. Do not duplicate the full overview into stage files.

Use separate `- [ ]` items for behavior and compatibility criteria, planned tests and commands, documentation, decisions about long-running/E2E checks, and other task risks. Leave statuses unchecked; never mark a check complete unless it was run. Clearly label checks dependent on external conditions. Plan checks so Executor can report their results before the final stage of that MR is approved.

## Completion

Provide absolute paths: the compact file, **or** the `README.md` plus every stage file. Identify the first executable path for `/implement`: the compact file, or `01-<slug>.md` — **never** `README.md`. In a direct primary session, ask the user to approve the plan. When called as a subagent, return the same paths, blockers, and required user decisions to the parent; do not request approval directly or treat the subagent call as approval. Plan approval alone does not authorize implementation, commits, later stages, or a later MR. Before implementation, Executor must compare the proposed code with the actual project and stop on material discrepancies.
