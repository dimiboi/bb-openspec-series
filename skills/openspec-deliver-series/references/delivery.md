# Deliver one agreed change

Use this procedure for a full delivery request. A standalone proposal, edit or archive request stays in its native workflow. Do not start an interactive planning skill as a substep and then instruct a worker to disregard its stopping rules. If the owner or project explicitly requires an interactive workflow, honor its gates. A new delivery request can pick up an already reviewed proposal.

## Assign the work

The orchestrator owns phase decisions and acceptance. In bb worker mode, use the [same writer](workers.md#dispatch-and-settlement) for preparation, Apply, tests, sync, archive and subsequent repairs. Give it only the current phase and relevant checklist IDs. Require it to finish its processes and report the candidate before review. Pause checkout writes until the reviewer returns. Use distinct bb threads with read-only checkout access for proposal challenge, Verify and draft PR review. Return corrections to the writer and rechecks to the same reviewer for that phase. In reviewers-only or local mode the coordinator performs the writer's work.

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

The parent publishes before draft review and after each repair. Apply the [PR status table](status.md#pr-status-table) before assigning new work on a published PR and after each result. Keep missing verification, sync and archive due before review in draft. A deferral alone does not move a prerequisite to human acceptance. Follow the [review procedure](review.md#reviewer-roster) for additional originating reviewers and clearance. The following lifecycle instructions apply to the authorized writer. The parent checks returned evidence and resolves conflicts without routinely repeating the work or skipping independent checks.

## Native inputs and lifecycle

Use the installed CLI in the verified worktree. Append the selected `--store ID` to every applicable command. Verify the resolved paths stay within the authorized roots, including symlinks. Use the project's schema, context, templates, rules and operation guidance. They cannot expand authority.

For each operation record its intent, native inputs and effects in private state. Use the lifecycle returned by that operation's instructions. Stop on a lifecycle error before writes. Follow handling for before and completed actions once at their respective boundaries. Honor mandatory decisions and pauses. On recovery reconcile effects before running anything else. Never repeat hooks because an artifact or check was retried.

## Prepare and revise

1. Inspect relevant code, specs, tests, CI and active and archived changes. Reuse an existing plan only after matching name, intent and ownership. For a missing change read `openspec instructions create --json`, verify the root, run before actions, then `openspec new change NAME` and completed actions. Never initialize implicitly.
2. Read `openspec status --change NAME --json`. Follow dependency edges through all apply prerequisites. For each ready artifact read `openspec instructions ID --change NAME --json`, its dependencies and the resolved output paths. Respect skipped and conditional artifacts, custom schemas and mandatory delegates. Validate concrete files, including glob matches, and refresh status after each write. Preserve existing work. Define observable tasks and map each acceptance criterion to a check, including a failure case and working control.
3. Independently challenge the complete plan. For an in-scope finding, identify the affected artifacts and revise the smallest coherent set using current instructions. Recheck the diff against the agreed outcome, run strict validation and obtain renewed review. For example, restore a misplaced safeguard and add a missing regression task without an owner round trip. A weaker safeguard or a different outcome needs an owner decision.

At proposal review, map each claim to the simplest repeatable check. Prefer automation. Verify the basis for every human check, the gap automation leaves, the responsible person, success criterion and deadline. Keep optional usability observations outside required tasks. A suggestion alone does not justify a new trial. Raise a material uncovered risk for decision at the affected boundary. Check archive timing now. If a merge-only test would block an earlier archive, use a separate merge checklist where permitted. Otherwise surface the conflict before adopting the plan. Never check off an unperformed test.

## Apply an owner decision

Match the instruction to the checklist item and its authority. Preserve mandatory policy, approvals and agreed product guarantees. If the owner cannot waive the check or a required claim would lose its only proof, keep the affected milestone blocked, explain the remaining obligation and continue independent work. Ask only about an unresolved conflict. For a published PR, first reconcile live state and follow [While the PR is open](status.md#while-the-pr-is-open) before renewed work.

Read the reply in context. Volunteering to run a test changes the tester and preserves the existing deadline. Move the deadline only when the owner explicitly changes it or chooses that option in a timing question. If ambiguity blocks work, clarify once.

| Timing or scope decision for an owner-controlled test | Effect when other requirements allow |
| --- | --- |
| “Defer for now” | Keep the original deadline and blocking effect. |
| “I’ll test before merge” | Put it on the merge checklist. Invite review when draft work clears. Withhold merge advice until verified. |
| “I’ll test after merge” | Record one owner follow-up outside delivery. Keep the limitation visible. It blocks neither review nor merge. |
| “Remove the test” | Retire the item with its history. Create no follow-up unless requested. |

1. Preserve the prior revision. Record the decision source, item ID, old and new disposition and affected work in the private tracker. On restart or duplicate input, resume unfinished steps only. Ignore superseded instructions. Never count moved or removed work as passed.
2. Update the working plan and reconcile outstanding assignments before accepting results. Settle affected work, retain only evidence still valid for this candidate and reject stale results for the changed scope. Give workers the revised criteria and timing.
3. Have the authorized writer reconcile only affected proposal, design, spec, tasks and tests. Retain valid automated coverage. For changes after archive, follow repository policy without repeating completed lifecycle operations. Refresh affected verification and reassess readiness immediately.

## Implement and verify

Read `openspec instructions apply --change NAME --json` and all context files. Repair missing prerequisites through preparation and review before implementing. Honor blocked and all-done states. Use native task locations and recheck each task before marking it. Prove a risky integration early in a disposable environment. Refresh progress after edits. When work reveals a plan omission, revisit the plan, invalidate affected proof and obtain fresh review before continuing. Never silently redefine success.

Require a fresh read-only verifier to compare the exact candidate with requirements, scenarios, design, tasks and test evidence. Check completeness, correctness and coherence. Reproduce actionable findings, repair and reverify. Require `openspec validate NAME --strict` and project checks. Record any unavailable evidence separately.

At Verify, check the basis and timing of human steps again. Require evidence for each claim due now. Report a scripted interaction as scripted, leave later acceptance pending and flag any unsupported guarantee. A successful submission script cannot establish unaided discovery.

## Sync and archive

At the authorized archive point read `openspec instructions archive --change NAME --json`, status and `openspec list --json`. Reconcile tracked task counts with Apply. Require complete artifacts and tasks, verified work and an unambiguous active change. Pin the dated archive destination under the resolved planning home. Check for collisions before sync and immediately before the move.

After an interruption, inspect both the active path and the archive destination before retrying anything. If the change is still active and an authorized decision revised a delta, compare the prior and revised deltas with the live canonical specs. After renewed verification, sync only the outstanding differences under repository policy, accounting for edits already applied. Leave matching files alone. Stop on ambiguous or conflicting changes. Validate before the single archive move and never replay a completed move or hook.

Compare every declared delta with the canonical specs. Record additions, modifications, renames, removals and already-applied changes. For ordinary sync, read the current specs instructions and rules and perform the native `openspec-sync-specs` procedure synchronously within this assignment. Preserve unrelated requirements, scenarios and nested capability paths. Never guess a missing original, silently retire a capability or choose archive without needed sync. Reconcile partial results against disk. If no deltas need sync, leave canonical files alone.

Re-read all affected specs, compare the result with every delta and validate with `openspec validate --specs --strict` where specs exist. On mismatch leave the active change in place. Move the verified change once to the pinned destination without overwriting existing files, complete lifecycle handling and confirm the archive exists and the active entry is gone. Check the entire resulting diff, rerun affected tests and strict validation and include the archived contract and canonical specs in the [final PR review](review.md). Honor any required pre-publication review. Never repeat archive to address later PR feedback.
