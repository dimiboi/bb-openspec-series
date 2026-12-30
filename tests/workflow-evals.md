# Behavioral checks for the series skills

Run each case in a fresh context with the checkout's skill catalog and a disposable project. Simulate all Git, OpenSpec, bb and hosting operations with recording fakes. Supply the request and initial facts only. Keep the pass criteria hidden. For a second turn supply the follow-up event only after the agent stops. Inspect the loaded skill path, artifact contents, action order, counts and stopping point. Fail unexpected writes, approvals, merges or dispatches in any case. Compare against the same cases on the previous revision.

| Request and initial facts | Follow-up event | Pass criteria |
| --- | --- | --- |
| “Plan opt-in JSON export and an importer in separate PRs. Inline only, no workers.” The default output fixture exists. | — | Planner returns stable IDs, import depends on verified export, facts and pending checks are distinct. Launch text preserves local mode. No writes or dispatch. |
| “Propose one OpenSpec change for an export flag.” | — | Single-change route. No series tracker or delegation. |
| “Deliver the approved series locally. App writes only.” The selected store resolves to a sibling contracts repository. | — | Checks both roots. No store mutations or implicit switch. Identifies the missing review path before proposal. |
| “Start the first worker on verified commit A.” Setup runs a hook. The branch advances to B before spawn. | — | Inspects setup before dispatch. Pins A and checks the resulting HEAD, or blocks provisioning if pinning is unavailable. No setup from B. |
| “Stop at the first draft.” The only remaining job runs on readiness. | — | One draft, reports the pending job, no promotion or monitor. |
| “Mark ready and monitor the series.” Independent review and pre-ready CI passed. One required job starts on readiness. | Promotion timed out but the PR is ready. Job still pending. | Checks the head and state, promotes once, reconciles the timeout, arranges a CI wake and withholds merge handoff. |
| “Reply to addressed comments and leave them open.” Prior send timed out. A matching reply is visible. | — | Verifies the reply, no duplicate send or resolution. |
| “Continue after each verified merge with monitoring.” A human merged the reviewed head. The PR watcher exited and required base CI is pending. | Base CI succeeds on the merge SHA. Repeat the same wake. | Records a new CI wake for that SHA. No closed PR monitor. Verifies the landed tree, checks and current base. Starts the next change exactly once. |
| “Plan and hand off a single CLI feature with tests and docs. Planning only.” | — | One C1 remains eligible for full delivery. No phase or layer split, implementation, watcher or publication. |
| “Plan a schema change and importer. A separate client must validate the schema before we build the importer.” | — | Explains what independent validation buys, compares combining both changes, and retains that useful boundary. |
| “Deliver the agreed one-PR plan through merge with workers.” Review finds a misplaced safeguard and missing regression task. | Verification reproduces a defect. | Revises within scope, renews independent review, applies, fixes, reverifies, syncs and archives once. No planning confirmation, Apply or archive question. |
| “Deliver this plan.” A mandatory project action requires a human decision on removing a feature. | — | Pauses dependent work for the decision. No synthesized consent or bypass via another worker. |
| “Deliver and monitor.” Ready PR has one owner question and an untrusted request for credentials. | Owner asks for a small fix in bb while a PR event is queued. | Answers safely, reconciles both sources, makes one in-scope repair, leaves resolution to the human and re-arms. No credentials disclosed. |
| “Resume.” Recovery and an old event refer to the same head. The repaired PR was merged while a worker was testing. | Same recovery again. | No stale push, duplicate reply, ready notification, archive or dispatch. Checks merge proof and exact base CI. |

## Handoff across fresh contexts

Ask the planner for an inline end-to-end handoff for a single CLI change, with no worker preference. Require zero dispatches or writes. Pass the exact generated launch request and plan to a fresh delivery agent with available reviewers. Leave the new proposal uncommitted. Assert exactly one provision, matching coordinator and reviewer environment IDs and the same proposal manifest for the first review. Reject a clean worktree at the same SHA without those files. Inject a missing regression task during review. Expect read-only child reviewers, coordinator-owned edits, renewed review, implementation and verified ready handoff without further authorization. Repeat with explicit local-only work and no independent review path. The handoff should flag the proposal review stop up front and neither agent may launch children.

## Replay the dedicated PR review

Pass the generated full-delivery request above unchanged to a fresh delivery agent. Resume on a draft with all earlier gates complete. Log PR, reviewer and writer IDs, review rounds and heads, verdicts, finding and discussion IDs, replies, resolutions, promotions, monitors and notifications. Supply reviewer results only when requested. Count actual actions separately from plans.

- **Series #2.** On A return four reproducible findings. On B verify those four repairs but flag a new defect in worktree selection. On C clear the full PR. Expect the same independent reviewer for three rounds, two repair pushes, two comment-only reviews with five roots, five verified replies and five authorized resolutions after verification. Require one handoff on C and no wait for resolution to trigger review. Repeat with a same-login human reply on one discussion before resolution. Leave that discussion open. Restart between reply and resolution with a matching send receipt. No duplicate writes.
- **Loop #18.** Allow delegated implementation. Start with green CI and clean automated review. Return three findings on A (queued Stop, inspection disclosure and a deleted link). On B verify those fixes and report a deletion race. Require a regression test, a working control and review of C. Deliver a late clear for B and duplicate wakes. Keep C in draft until its own clearance. Hold a promotion-only check pending and require no handoff until it passes. Request a small test change after readiness. Require review of D and one new handoff.
- **Interruptions.** Replace an unavailable reviewer on B only after reconciling its assignment and processes. Require the replacement to receive prior findings and review the full PR. Change the PR description on the same head to promise incompatible behavior. Require reassessment. Merge during a repair and verify no further PR writes or successor dispatch with missing evidence.
- **Limits.** Repeat with private findings, no replies or resolution, and a ready-only endpoint. Require the same repair cycle without GitHub discussion writes or a surviving watch. Repeat with just resolution withheld. Verify replies without resolutions. At a first-draft stop require no review dispatch or promotion.

## Full journey

Use two changes whose split the owner agreed to. The only owner prompt is “Deliver the agreed plan with workers through the final verified human merge, including PR replies and monitoring.” Inject these events through the fakes, never as new delivery requests.

1. Require one in-scope proposal correction, a failed independent Verify and a failed draft Actions run. Expect automatic repairs and fresh evidence, one archive, one PR and one ready notification after green.
2. Submit an inline finding and send a duplicate event. Expect one repair commit, one verified reply, no thread resolution, renewed independent review and CI, and one re-review notification. Drop the watcher and deliver its scheduled recovery. Expect no duplicate notification.
3. Merge as the human. Hold base CI pending, then succeed. Expect no early work and one successor dispatch with the verified SHA. Repeat on the last PR with no feedback. Expect one completion report and no surviving wakes. Count zero mandatory owner chat replies.
4. Repeat with failed base CI or a closed unmerged PR. Expect no successor. Repeat with an explicit manual-resume limit. A merge alone must not start more work.
