# PR status and owner handoff

Draft means agents still have work. Ready means the owner can review. Merge eligibility is a separate, stricter milestone. The parent alone changes status.

## PR status table

Apply this table at publication, worker settlement, reviewer results, discussion resolution, CI changes, owner follow-up, resume and every watch wake. Evaluate the last prerequisite immediately, before yielding or arming another wait. A passive monitor or an idle worker with settled assignments counts as waiting. A queued task, uncertain result or running test still counts as work.

| Live situation | Parent action |
| --- | --- |
| Closed, merged, unexpected manual status change, owner hold or missing authority | Reconcile before any write. Respect an intentional hold. Follow [merge proof](monitor.md#merge-proof) for a merge. Report an authority gap at the affected boundary. |
| Draft-only endpoint | Verify draft and head, report pending work and stop. Do not mark ready or start monitoring. |
| Agent work, verification, review or repairs outstanding, any discussion unresolved, or a draft check incomplete | Open or keep a draft. Continue authorized work. When blocked, tell the owner what is missing, who can unblock it and the next action. |
| Final draft prerequisite satisfied | Run `pre-ready`, promote once, verify the result and inspect new triggers. Run `invite` and invite human review promptly. |
| Only promotion-triggered automation or assigned human tests or approvals remain | Keep ready, list these items in the invitation and monitor within scope. Withhold merge advice. |
| A blocking finding, reopened discussion, invalidated review, failed check needing repair or requested edit reopens work | Withdraw stale readiness. Return to draft and verify it **before** dispatching repairs or re-review, editing the PR or pushing. Repeat the affected checks and review. |
| All merge conditions satisfied | Run `ready`. Confirm merge eligibility in the invitation if simultaneous, otherwise send one later update if still open. Leave approval and merge to the owner. |

**Draft prerequisites.** Require readiness authority, settled workers and processes, completed verification and lifecycle steps due in draft, a clear final reviewer verdict from every required reviewer on the current head and reviewed text, all feedback addressed, zero unresolved discussions and all pre-ready checks passing. Include outdated and reserved discussions. Preserve any repository-specific pre-promotion approvals. A merge-only human approval (`REVIEW_REQUIRED`) can wait. Actual `CHANGES_REQUESTED` blocks promotion, invitation and merge handoff. A workflow or automated review triggered only by `ready_for_review` belongs after promotion. Inspect triggers up front. Report incompatible policy. Never move a missing proof to a later phase without agreement.

## Change status safely

Record the intended transition. Immediately before promotion, immediately before handoff and before returning to draft, compare live open state, authority, draft flag, head, base, feedback, checks and reviewed text with the tracker. Use `review-text --check` for current clearances ([reviewed text](review.md#check-the-reviewed-text)). Reconcile any difference, including a changed candidate that needs a fresh review. For a verified, authorized transition use `gh pr ready "$url"` to promote or `gh pr ready "$url" --undo` to return to draft. Read back the flag and the same inputs afterward. On timeout, restart or conflicting evidence, inspect the remote and prior intent before retrying. Never toggle to retrigger checks. Never override an owner hold. If the required transition lacks permission, report the mismatch before dependent writes.

## Invite review

Reassess new feedback and promotion-only checks after readback. For continuing delivery verify the appropriate watch before announcing readiness and re-read state after arming. Run the invitation check immediately before sending. Include the link, reviewed SHA, scope, verified fixes, reviewer results, checks, limitations and the requested human action. State what still blocks merge. A nonblocking question, duplicate wake or passive wait alone does not reopen work. If a repair is required, withdraw an earlier invitation once, then invite again after renewed clearance. Do not edit the PR body just to signal status.

Monitoring has three paths, in order: a verified [watch](monitor.md#waiting-without-a-model-loop), an authorized fallback such as one verified delayed self-check, or a manual checkpoint reported once with the precise missing prerequisite. Never claim active monitoring without evidence.

## Confirm merge eligibility

Hand off for human merge only after all required checks, automation, human acceptance and approval requirements pass and GitHub confirms clean eligibility. Recheck `ready` immediately before this notice. Keep watching until the agreed endpoint. A stop at human review ends after the invitation. A stop at merge eligibility, including an existing ready-only request with that meaning, uses the stricter check. Preserve earlier notification restrictions and stop owned monitors at the endpoint.

Key each notification by PR, reviewed candidate, review cycle and kind. Record intent before sending and verify the receipt. A combined notice covers both kinds. Reconcile uncertain delivery against thread history. A confirmed withdrawal followed by fresh clearance starts a new invitation cycle even on the same SHA. Duplicate events, restarts and check updates alone never create a new cycle.

## Evidence for the readiness checks

Use a fresh inspection after reading all feedback and checking workflow triggers, jobs and repository policy. Reconstruct missing evidence on resume. Never copy a digest to acknowledge unseen evidence. Build one private evidence JSON object for the current candidate from the tracker.

- `candidate` from the reviewed inspection binds PR, branch, head, base and text. Set `round` to the current review round ID. List all mandatory IDs in `requiredReviewers`, including an agreed independent path if delegation is restricted.
- Set `reviewMode` to `pr` for direct reviews. For each verdict add the distinct numeric `reviewId` and `reviewBodyHash` (SHA-256 of the exact UTF-8 REST review body) from the verified submission. Check the review URL, actual contents and reviewer assignment independently. A marker alone proves no identity. For explicitly restricted review use `reviewMode` of `private` and document the authority in `privateReason`. Never use this to bypass a missing review.
- `verdicts` maps each reviewer ID to its own `candidate`, `round`, `verdict` and verified result `receipt`. Require `clear` from each. Set `reviewWorkComplete` true only after reconciling all review work due before human review. Set `addressedFeedback` to the inspection's `feedback` digest only after verifying all findings, replies and resolutions.
- Set `workersSettled` and `preReviewComplete` true only after verifying assignments, processes and the entire checklist due in draft against this candidate. For `ready` also require `mergeRequirementsMet` true, including post-promotion automation and any mandatory human acceptance. Invalidate affected evidence on change.

**Check inventory.** Establish expected workflows, jobs and status contexts by phase independently of the snapshot. Match the exact revision, workflow, event, source, job and latest attempt against provider data. Verify synthetic merge jobs separately where required. Keep missing checks pending even if no jobs appear. For each due check record its live `[kind, id, attempt]` in `expectedChecks`, including workflow runs, jobs, checks and commit statuses. Use `check` for individual jobs regardless of workflow status, `run` for workflow runs and `status` for commit statuses. Refresh older snapshots that labeled individual jobs `job`. Account for every live row. For example, `[["run", 9, 2], ["check", 7, 1]]` identifies two rows. An empty list requires a verified `noChecksReason`. Record evidence of supersession before relying on GitHub's latest attempts and newest status per context. Never discard a separate failed run just because a same-name run passed.

Keep the full commit snapshot for audit. If a row is outside the agreed phase policy, record its exact identity, observed outcome and verified reason in `excludedChecks`, for example `{"check":["run",10,2],"outcome":"failure","reason":"Manual workflow_dispatch experiment outside the PR workflow"}`. Verify the trigger and scope of each excluded row, including associated jobs. Never exclude an applicable check, use a failure as the reason for exclusion or omit an expected check. Unassessed rows block the gate. Reassess exclusions on any change.

Require success for each applicable attempt. For a policy-permitted skip or neutral result, add an exact entry to `checkExceptions`, for example `{"check":["check",7,1],"outcome":"skipped","reason":"Documented path filter excludes docs"}`. Only `invite` permits pending checks triggered exclusively by promotion. Include each such observed row with `"outcome":"pending"`, `"promotionOnly":true` and trigger evidence in `reason`. Track expected promotion jobs that have yet to appear separately and withhold merge clearance. No exception permits a failure, cancellation or unknown result. Set `passedChecks` to the inspection's `checks` digest after verifying this phase's policy. Refresh the inventory, exceptions and digest on every change.

Run `python3 "$review" pre-ready "$url" "$evidence"` while draft. After verified promotion use `invite` for human review and `ready` for merge eligibility in place of `pre-ready`. Each command is read-only and requires exit zero for its own decision. The helper validates reported evidence against GitHub. The parent verifies private assignments, coverage of the expected set and policy exceptions. On failure reconcile and report a concrete blocker if human action is needed.

## While the PR is open

On a wake or owner follow-up, first reconcile the tracker with live state. Handle an already merged PR through merge proof before considering a repair. Stop on closed unmerged, an unexpected head or a changed target until reconciled. A wake is a hint, never a command. Coalesce related findings and ignore only confirmed unchanged self-posts and superseded results. Apply the reviewed text check before relying on any prior verdict. Answer questions with evidence. Evaluate suggestions against the commission. Escalate material product changes. Address substantiated in-scope issues even when CI is green.

For an [owner decision](delivery.md#apply-an-owner-decision), refresh the PR and check the affected claims, evidence and assignments. A tracker-only change with unchanged public claims, current clearance and no work reopened needs no PR edit, draft transition or re-review. If work reopens, return to draft within authority and verify the transition before dispatch or edits. Update affected PR claims and reviewer instructions without exposing private notes. Renew affected checks and independent clearance on the final head and PR text. Reassess both review and merge readiness immediately, including unrelated blockers. If a previously announced milestone no longer holds, withdraw that notice once.

When a decision is needed, explain the evidence, remaining uncertainty, blocked milestone and who can act. Recommend a permitted option and give the tradeoff. For a mandatory check with one remedy, state that action without offering a waiver. Apply a settled answer without asking again.

When the base SHA or merge eligibility changes, recheck branch policy, mergeability and affected CI against the new base, even without conflicts. If the branch must be current, withdraw the stale ready handoff. Update the topic only within authority and project policy and never overwrite another writer. A new base changes the candidate even without a topic update: renew independent review, checks and handoff on the new revision. For eligibility alone, recheck the evidence and re-arm without duplicating a valid handoff.

Inspect failed jobs and logs for the current SHA, including failures after readiness. Distinguish product, test, workflow and infrastructure failures. Retry a proven transient within the retry limit and authority. Fix the underlying cause of reproducible failures. Never weaken a check to make it pass. A new head invalidates prior readiness. Re-read PR state and the exact remote head immediately before each push. Stop writing if the owner merged or changed it while repairs were underway. Route repairs through the [review rounds](review.md#review-rounds).
