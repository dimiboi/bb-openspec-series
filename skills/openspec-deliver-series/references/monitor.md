# Monitoring and merge proof

Read this when waiting for checks, review or a human merge, on every wake and after any merge notice.

## Waiting for CI

Record the pending phase, exact SHA and required runs. For automatic continuation use one monitor for the current phase and re-read checks after arming to catch races. Check expected triggers, required check identities and actual workflow attempts, including any synthetic merge revision. Missing required checks stay pending. A monitor does not adjudicate policy. Use a repository-specific listener or a single delayed check for checks the monitor cannot see. If the host cannot continue automatically, report the limitation once with a manual checkpoint and the precise missing prerequisite.

## Waiting without a model loop

Use the private [watcher](../scripts/watch.py) on a POSIX host with Python 3, authenticated GitHub.com CLI, and permission to queue this thread's wakes. Check `gh event listen --help` for check suite events and `bb thread queue update --help` for scheduled updates. Use the actual installed script, a trusted absolute path outside unreviewed PR changes. Use one private directory for all generations. Never pass PR text to a shell. Avoid recurring model goals. Respect existing goals and never silently clear or replace one.

Choose a new generation (up to 64 letters, digits, underscores or hyphens). Set `url` to the canonical PR URL and `base` to its target branch. Capture **before** checking feedback and CI. Select exactly one mode.

- Open PR, waiting for checks before or after readiness: set `sha` to the topic head and `mode=(--pending)`.
- Open PR, waiting for review or merge: same topic head, `mode=()`.
- Post-merge checks: retain the PR URL for repository identity, set `sha` to the exact landed revision and `mode=(--base-ci)`. This polls the commit and push workflow runs without subscribing to the closed PR. Repeat on a newer starting revision if necessary.

```bash
baseline="$BB_THREAD_STORAGE/pr-$generation.json"
(umask 077; set -C; python3 "$watcher" capture "$url" "$sha" "$base" \
  --generation "$generation" "${mode[@]}" > "$baseline")
```

On refusal reconcile first, including unresolved mergeability or conflict. Compare the capture with the tracker, previous baselines and live findings. Handle outstanding changes, recapture after repairs and skip waiting if the gate is already met. Record the intent and generation before launching once.

```sh
bb terminal create --thread "$BB_THREAD_ID" --title "Series watch $generation" --json -- \
  python3 "$watcher" watch "$baseline" "$BB_THREAD_ID" "$BB_PROJECT_ID" --recover
```

Verify terminal liveness via `bb terminal list --thread "$BB_THREAD_ID" --json`, the matching `pr-<generation>.status.json` in state `watching` and its exact scheduled queue ID and due time via `bb thread queue list "$BB_THREAD_ID" --json`. Record both IDs. A status file alone cannot prove liveness. Wait through startup or reconnect. Check the queue and live state immediately on fast completion or error.

The watcher reserves one delayed bb message before listening. Healthy reads periodically defer it. Match both queue ID and confirmed due time before renewal, release or cleanup. Preserve edited or grouped rows for reconciliation. On a difference or error it releases that same row and exits. A lost process leaves a recovery wake due within 15 minutes, subject to bb and host availability. PR snapshots refresh on attachment, after events and every two idle minutes for comments, title and description edits and review thread resolution. Each observed CI change wakes the parent, including an individual job finishing while its workflow is pending. Reassess the phase immediately. A sibling job may be outside the applicable policy. Pending checks have an hourly backstop. Base checks refresh every 45 seconds. No model is needed for these reads.

## Consumption and recovery

- Match series, generation, phase, URL and SHA with the tracker. Discard stale or duplicate messages even on the same head. A recovery wake means inspect liveness and live state. Never treat it as merge proof or new authority.
- On interruption, schedule or delivery uncertainty, inspect queue, history, status and terminal before retrying. Never stack watches. On stop, replacement or completion close only the matching terminal via `bb terminal close ID`, verify exit and remove only its verified obsolete row via `bb thread queue delete THREAD QUEUE_ID`. Preserve user messages and unrelated schedules.
- Process all live differences. After every nonterminal wake, including a comment requiring no edit or CI still pending, capture and arm a fresh generation before yielding. If unsupported use an authorized equivalent or one verified delayed self-check via `bb thread tell THREAD --send-at 5m --mode queue --json MESSAGE` and reconcile on dispatch. Never claim active monitoring without proof.

## Merge proof

Re-read the exact PR after any notice, including a user saying “merged”. Confirm repository, base, topic, final head, merge actor, policy-required human approval, manual merge and merge commit. A maintainer merge counts as approval only when policy allows. Check the reviewed content against the resulting tree. For a squash, rebase or concurrent base update compare the affected paths, modes and deletions and inspect any divergence. A changed head invalidates prior review. Closed unmerged, unauthorized changes, ambiguous approval or missing checks require reconciliation before advancing. Never rewrite a merged PR.

A human merge can race a repair or review. Stop PR writes, settle the writer and tests, preserve dirty work, fetch the verified remote, confirm the merge is in the target history and reconcile the final reviewer result before advancing or completing. Require a clear verdict from every required reviewer covering the merged PR head, reviewed claims and landed changes, with every blocker accounted for. If the verdict is missing, stale or contested, recover the evidence or obtain read-only independent review using the [landed revision assignment](#landed-revision-assignment). Require a clear result naming the exact landed SHA. Green base CI cannot override a changes-requested verdict. If clearance cannot be established, report the remaining blocker and hold the successor or completion for a corrective decision.

Check required post-merge runs on the landed revision. If base checks are pending, retire the consumed PR monitor and follow [Waiting for CI](#waiting-for-ci) for the merged SHA. Never rearm a closed PR. If the branch advanced, also verify the new starting revision. Do not advance or finish until both revisions pass their required checks. Fast-forward only a clean matching coordination branch when authorized. Never reset local work. Settle the PR reviewer and record exact SHAs, checks, evidence and monitor cleanup before a fresh worktree or final completion.

On failed base CI investigate the exact revision and retry only a verified transient within authority. Do not start the next change on red, rewrite history or silently add a repair PR. Report a blocker if a new corrective change is needed outside the plan. On success record the completed change and next dispatch intent before starting its successor. Reconcile that intent on duplicate wakes. At the final verified merge or an earlier agreed endpoint, retire the watch, reconcile workers and report completion once with PRs, evidence, remaining risks and follow-ups.

## Landed revision assignment

After an early merge, settle the writer and all test processes first. Preserve uncommitted repairs. Keep the same environment for access to Git objects. Replace the pre-merge checkout and manifest checks of the [reviewer brief](review.md#reviewer-brief) with this read-only assignment. Supply the same digest instructions, reviewer independence and reporting requirements.

> Verify <PR, final topic head H, landed commit M, target history, reviewed claims, contract and outstanding findings>. Distinguish H from M even for a squash. Confirm M is in target history. Inspect immutable objects at M with `git show`, `git ls-tree` and `git diff` against the verified base and H. Account for unrelated base changes. Never test the writer's dirty checkout or reset, stash or switch it. For required tests use only an authorized isolated clean snapshot verified against M. Keep generated output isolated. If evidence is unavailable, report blocked. Return H, M, the tree ID at M, actual reviewed text digest, evidence, limitations, disposition of each blocker and a verdict explicitly on M. Make no PR writes.
