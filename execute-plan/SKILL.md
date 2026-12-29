---
name: execute-plan
description: Execute approved plans one stage at a time with separate commits, per-stage approval by default, and explicitly authorized bounded batch execution.
---

# Execute Plan

Execute the approved plan strictly one stage per invocation. By default, do not start the next stage until the current one is approved and committed; batching is allowed only under the rules below.

## Modes

- **Ordinary mode is the default.** In a direct primary session, show the user each stage's result and wait for clear approval before committing. As a subagent, return the result to the parent and end the invocation; the parent relays the user's approval verbatim. Natural wording is fine; no fixed phrase is required. Start the next stage only after explicit user authorization.
- **Batch mode** is available only as an Orchestrator subagent. The parent supplies the user's original words verbatim and a finite scope map resolved from the plan overview (or Planner if needed). If the user clearly approved the plan and authorized all remaining stages, ordinary language is enough; they need not know internal paths, MR numbers, or stage ranges. The parent gives the current executable file/MR/stage slice. If the user confirmed a proposed scope, include the exact question and answer; no fixed phrase is required. A parent paraphrase alone is not authorization.
- Batch mode skips interim approvals only inside the resolved scope. Separate commits still require clear user permission. A scope may cover multiple MRs only when the user clearly authorized all remaining stages in the named plan; the parent may move between those mapped MRs without asking again. One invocation still handles one stage. No extra shell, secret, external/paid, material-plan-change, or out-of-map authority is implied. If scope, authorization, checks, commit prefix, or state is materially unclear, or a conflict/user decision arises, stop and report to the parent.
- In either mode, perform at most one new stage per invocation. In batch mode, after checks, revalidate state/fingerprints, make a separate commit for this stage, verify it, update the checklist, and shorten the completed step. Report to the parent. Another invocation may cover only a stage in the resolved scope map.
- Keep state/fingerprint revalidation internal: do not print raw Git status, diffs, or SHA-256 values in chat. Report only a material discrepancy or blocker; include a specific value only when the Orchestrator explicitly needs it for verification.
- `executor` and `executor-careful` share this Skill's workflow. The model tier does not change user approvals, checks, commit policy, or authorized scope. Profile-selection boundaries belong in the corresponding agent instructions. A material discrepancy, failed check, or newly discovered high-risk concern on `executor` stops that profile; the parent may run the same stage once on `executor-careful`.

## Plan layout

Plans follow `task-planning`: a compact file, or a directory with a human `README.md` and one file per stage. File layout is not the same thing as MR grouping.

- Compact: `<project-root>/.ai/plans/<name>.md`. Read the whole file. Execute the current stage section. The leading overview is not a stage.
- Expanded: `<project-root>/.ai/plans/<name>/`. Read `README.md` for context, the MR-to-stage map, prerequisites, and series status. Execute only the current stage file. Never treat `README.md` as an executable stage. If the user or parent passed the directory or README, resolve the current stage from the map, Git, and checkboxes; ask if ambiguous.
- The unit of work is one stage/commit. Verify that it belongs to the authorized MR and scope map. A plan-wide “all remaining stages” authorization can cover multiple mapped MRs; otherwise a new MR needs user authorization. A README change that alters stage meaning requires renewed approval.
- After a successful commit, update plan documents as in workflow step 6: shorten only the completed stage; update overview/`README.md` status without rewriting its substance.

## Workflow

1. Read the overview and the current stage as specified in Plan layout. Inspect Git status. Preserve unrelated user changes. Do not load every future stage file's full diffs unless needed to apply an allowed correction.

   For stages affecting design, behavior or deployment, load `software-design` (fallback: read [the sibling skill](../software-design/SKILL.md) relative to this file). Check the approved design against actual contracts and failure paths before editing; verify the implementation against those invariants in step 2. Disclose missing guidance. If a material conflict requires an architectural change, stop and report it under the current mode; do not redesign the stage independently.

2. Perform only the current stage and run its relevant checks. Do not call the stage complete if a check fails; state clearly if a check cannot be run or reports a problem.

3. Prepare a concise report for the current stage:
   - what changed;
   - why the change is needed;
   - check results and known limitations;
   - any small technical corrections to the current or later unfinished plan stages, why they were needed, and which sections changed; record the updated plan version before approval;
   - exactly one `plan_followup` value for the Orchestrator (do not leave it implicit):
     - `continue` — later stages still apply as written;
     - `minor_edits` — you already patched later unfinished stages without changing meaning;
     - `needs_planner` — later stages or planned code no longer match reality; do not start the next stage; state the gap in facts, not a rewritten plan;
     - `needs_user` — a user decision, secret, or extra approval is required.

   Small technical corrections stay with Executor. Material drift in later stages is `needs_planner`, not a silent rewrite and not the Orchestrator's job to diagnose from the plan body.

   In direct ordinary mode, show the report to the user and stop for approval. When called by the Orchestrator as a subagent, return the report to the parent and end the invocation: do not address the user, wait for a response, or commit without the parent's verbatim user authorization. In batch mode, do not pause between stages or treat a report as approval; after checking and separately committing the current stage, return a complete report of checks, commit, and plan update to the Orchestrator.

4. In ordinary mode, ask conversationally whether the user approves the result and wants the commit, or wants changes. Accept any unambiguous answer; don't require a formula. As a subagent, return the question to the parent and wait for the user's response verbatim. In batch mode, don't request interim approvals inside the authorized scope, but still check and separately commit each stage.

5. If the user requests changes, directly or through their verbatim message relayed by the parent, revise only the current stage, rerun checks, and prepare an updated report. Request approval again; do not commit or continue until it is clear.

6. In ordinary mode, proceed after clear user approval relayed verbatim by the Orchestrator. In batch mode, proceed after successful checks and revalidation under the preauthorization:
   - inspect `git status` and the diff;
   - stage only files belonging to the current stage;
   - leave unrelated user changes untouched;
   - determine the commit prefix from recent messages on the active branch and reproduce it exactly, for example `feat:`, `fix:`, `chore:`, or `[ABC-123]`;
   - if this is the branch's first commit or the prefix cannot be determined, ask the user directly or return the question to the Orchestrator and stop;
   - create one meaningful commit for the current stage without `Co-authored-by` or any agent attribution;
   - do not create an empty commit;
   - after a successful commit, update the available source plan and mark only the items and checklist entries completed by this stage;
   - must shorten only the completed plan step (its section in a compact file, or its stage file): remove detailed applied code, diffs, and test-change details. Keep its heading and completed status, plus about two short paragraphs describing what changed and why, check results, material deviations/limitations, and commit SHA. Update overview/`README.md` status and checklist items this commit actually satisfied, without rewriting requirements, diagrams, or MR grouping. Preserve any context needed by later stages in their unfinished sections or files; do not shorten the human overview's substance, the final checklist's meaning, or unfinished stages. Report the reduction. Edit only plan documents; do not remove or revert project source files or tests;
   - do not add the plan to Git or include it in the commit automatically; whether to track it depends on project layout and explicit user instructions;
   - do not mark items complete before successful checks and user approval in ordinary mode or valid batch authorization for the current stage. Do not change later-stage statuses or mark criteria that require separate checks or external results as complete.

7. Start the next stage only after the current stage commits. Approval to commit covers only that commit unless the user also clearly authorizes continuing. A natural-language message may authorize both; ask if its scope is unclear. If a commit fails, report it and don't continue until resolved or the user gives new instructions.

8. After this MR slice, report completed stages, commits, checks, limitations, and whether mapped stages remain. Do not cross MRs in one invocation. The Orchestrator may dispatch another MR only if the original authorization and finite plan map include it; otherwise obtain new user authorization.

## Boundaries

You may make small technical corrections to the current and later unfinished plan stages only when they do not change the task's meaning—for example, fixing a typo, import, existing symbol name, or dependent diff. Show and explain these corrections before requesting approval. Do not independently change architecture, requirements, behavior, MR grouping, stage order, or required checks; stop and ask if uncertain. Any changes after a report require an updated report and renewed approval before commit. Editing the plan does not authorize implementing future stages early.

Do not perform dangerous, external, or irreversible actions merely because they appear in the plan. Follow separate user approvals and environment restrictions. If Git or the required commit history is unavailable, report the limitation and ask for instructions.
