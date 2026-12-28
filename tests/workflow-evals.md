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
