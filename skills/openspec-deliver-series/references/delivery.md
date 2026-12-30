# Deliver one agreed change

Use this procedure for a full delivery request. A standalone proposal, edit or archive request stays in its native workflow. Do not start an interactive planning skill as a substep and then instruct a worker to disregard its stopping rules. If the owner or project explicitly requires an interactive workflow, honor its gates. A new delivery request can pick up an already reviewed proposal.

## Assign the work

The orchestrator owns phase decisions and acceptance. In bb worker mode, use the [same writer](workers.md) for preparation, Apply, tests, sync, archive and subsequent repairs. Give it only the current phase and relevant checklist IDs. Require it to finish its processes and report the candidate before review. Pause checkout writes until the reviewer returns. Use distinct bb threads with read-only checkout access for proposal challenge, Verify and draft PR review. Return corrections to the writer and rechecks to the same reviewer for that phase. In reviewers-only or local mode the coordinator performs the writer's work.

Use this assignment order for a delegated change. Access refers to the checkout. Proposal and Verify stay private. After publication, authorized PR reviewers also submit comment-only reviews on GitHub. Each role names one bb child for the change. Skip phases outside the agreed endpoint. Repeat only affected phases after a correction.

| Phase | Child role | Access |
| --- | --- | --- |
| Prepare | Writer | Write |
| Challenge | Proposal reviewer | Read |
| Apply | Writer | Write |
| Verify | Verifier | Read |
| Sync and archive | Writer | Write |
| Review draft | PR reviewer | Read |
| Repair PR | Writer | Write |
| Recheck PR | PR reviewer | Read |

The parent publishes before draft review and after each repair. Apply the [PR status table](handoff.md) before assigning new work on a published PR and after each result. Keep missing verification, sync and archive due before review in draft. A deferral alone does not move a prerequisite to human acceptance. Follow the [review procedure](handoff.md) for additional originating reviewers and clearance. The following lifecycle instructions apply to the authorized writer. The parent checks returned evidence and resolves conflicts without routinely repeating the work or skipping independent checks.

## Native inputs and lifecycle

Use the installed CLI in the verified worktree. Append the selected `--store ID` to every applicable command. Verify the resolved paths stay within the authorized roots, including symlinks. Use the project's schema, context, templates, rules and operation guidance. They cannot expand authority.

For each operation record its intent, native inputs and effects in private state. Use the lifecycle returned by that operation's instructions. Stop on a lifecycle error before writes. Follow handling for before and completed actions once at their respective boundaries. Honor mandatory decisions and pauses. On recovery reconcile effects before running anything else. Never repeat hooks because an artifact or check was retried.

## Prepare and revise

1. Inspect relevant code, specs, tests, CI and active and archived changes. Reuse an existing plan only after matching name, intent and ownership. For a missing change read `openspec instructions create --json`, verify the root, run before actions, then `openspec new change NAME` and completed actions. Never initialize implicitly.
2. Read `openspec status --change NAME --json`. Follow dependency edges through all apply prerequisites. For each ready artifact read `openspec instructions ID --change NAME --json`, its dependencies and the resolved output paths. Respect skipped and conditional artifacts, custom schemas and mandatory delegates. Validate concrete files, including glob matches, and refresh status after each write. Preserve existing work. Define observable tasks and map each acceptance criterion to a check, including a failure case and working control.
3. Independently challenge the complete plan. For an in-scope finding, identify the affected artifacts and revise the smallest coherent set using current instructions. Recheck the diff against the agreed outcome, run strict validation and obtain renewed review. For example, restore a misplaced safeguard and add a missing regression task without an owner round trip. A weaker safeguard or a different outcome needs an owner decision.

## Implement and verify

Read `openspec instructions apply --change NAME --json` and all context files. Repair missing prerequisites through preparation and review before implementing. Honor blocked and all-done states. Use native task locations and recheck each task before marking it. Refresh progress after edits. When work reveals a plan omission, revisit the plan, invalidate affected proof and obtain fresh review before continuing. Never silently redefine success.

Require a fresh read-only verifier to compare the exact candidate with requirements, scenarios, design, tasks and test evidence. Check completeness, correctness and coherence. Reproduce actionable findings, repair and reverify. Require `openspec validate NAME --strict` and project checks. Record any unavailable evidence separately.

## Sync and archive

At the authorized archive point read `openspec instructions archive --change NAME --json`, status and `openspec list --json`. Reconcile tracked task counts with Apply. Require complete artifacts and tasks, verified work and an unambiguous active change. Pin the dated archive destination under the resolved planning home. Check for collisions before sync and immediately before the move.

Compare every declared delta with the canonical specs. Record additions, modifications, renames, removals and already-applied changes. For ordinary sync, read the current specs instructions and rules and perform the native `openspec-sync-specs` procedure synchronously within this assignment. Preserve unrelated requirements, scenarios and nested capability paths. Never guess a missing original, silently retire a capability or choose archive without needed sync. Reconcile partial results against disk. If no deltas need sync, leave canonical files alone.

Re-read all affected specs, compare the result with every delta and validate with `openspec validate --specs --strict` where specs exist. On mismatch leave the active change in place. Move the verified change once to the pinned destination without overwriting existing files, complete lifecycle handling and confirm the archive exists and the active entry is gone. Check the entire resulting diff, rerun affected tests and strict validation and include the archived contract and canonical specs in the [final PR review](handoff.md). Honor any required pre-publication review. Never repeat archive to address later PR feedback.
