# Select and direct bb workers

Keep the current capable orchestrator unless the user requests another. For an authorized handoff, transfer the private plan and tracker explicitly, verify the receiving thread and retire the former owner before granting write authority. Never fork a long history by default.

## Choose a model

The orchestrator chooses the model and reasoning effort for each assignment from the available catalog. Use your judgment. Prefer efficient models for routine work and reserve stronger models for tasks that warrant them. Respect explicit pins, provider and data boundaries, and other owner limits. Do not research pricing or calculate costs.

Confirm the model supports the tools and capabilities the task needs. Keep related tasks with the same capable worker. Independent reviewers can use the same model as the writer in separate threads. Record the choice and reason. If a required model is unavailable, report the constraint without silently substituting another.

Use the current provider unless another is authorized. The coordination catalog is preliminary. Providers can vary by directory even on the same host. Before dispatch, verify support in the worker's actual environment with `bb provider list --environment "$env_id" --json` and `bb provider models "$provider" --environment "$env_id" --json`. For uncertain reasoning options, add `--selected-model "$model"`. Recheck after an environment change or model error. Omit unsupported optional settings. Withhold the assignment if a required model or effort is unavailable or unconfirmed.

For optional suggestions, run `python3 <skill-dir>/scripts/roles.py --environment "$env_id"` with the worker's environment ID. The helper reads bb metadata and suggests roles from catalog descriptions. Its suggestions are advisory. Keep the output private.

Read `bb concurrency-limit status --json` and active/queued threads. Global and host limits are ceilings, not free slots. Count the parent, other workloads, CPU/RAM and CI capacity. A zero limit pauses launches. Never raise limits. Parallelize only independent reads or isolated tests. Serialize edits. Don't block the last available slot waiting for a queued child. Preserve the assignment and yield to a verified completion notice or permitted recovery wake. If neither can make progress, report the capacity blocker once.

## Dispatch and settlement

Use bb children only when requested. Record the assignment and dispatch intent first. Use one writer per change and a distinct thread for each independent review role. A native subagent ID or summary cannot satisfy a bb assignment. Children may not delegate, publish branches, edit PRs or monitor. Only a designated PR review assignment with explicit posting rights permits a comment-only GitHub review. Keep the tracker and owner communication in the parent. Check current flags with `bb thread spawn --help`. Supply the resolved IDs and a small prompt file outside the repo.

Before provisioning, confirm the host, repository and target branch. Record the verified full commit ID as `base_sha` and check that the host has that commit. Inspect `.bb-env-setup.sh` at that revision and the effective `.worktreeinclude` in the source checkout, including any other folders bb will provision. Check the effective copy sources, hooks and their side effects against the authorized scope. Copying and setup can run before the worker starts, even for a read-only assignment.

Choose the provisioner before dispatch. Prefer parent provisioning so the environment can be verified before sending any assignment. Reuse an existing verified change environment on resume. Check the tracker and live environments after an uncertain creation before retrying.

- **Coordinator provisions.** Use this path when the coordinator writes or provisions for a child writer. Provision the change worktree once before writing. Check the provider schema with `bb environment providers --json`, then use `bb environment create` with the project, host and git-worktree provider, specifying the named branch input as the full `base_sha`. Record the returned ID as `env_id`. Wait for ready, verify the path and work there. Keep the coordination checkout clean.
- **Child provisions.** Use this option only when provider settings are known to be independent of the checkout and verified on the target host. Otherwise provision from the parent first. Only a child assigned to provision the change worktree may use `--new-environment worktree --base-branch "$base_sha"` instead of the attachment flag below. Record the resulting environment ID and verify its catalog before releasing the real brief. For either path verify immutable ref support first. If pinning or setup is uncertain, use an authorized preverified environment or stop before provisioning. Never fall back to a moving branch.

Require the provisioner to compare `git rev-parse HEAD` with the recorded SHA, check setup results and dirty paths, and recheck OpenSpec write targets before edits. On mismatch, stop and reconcile.

### Start with setup only

Before spawning, resolve a supported permission mode within the owner's, project's and host's limits. Set it explicitly on spawn and every follow-up. Never let inheritance broaden access. Do not select `full` without explicit authorization. A read-only brief limits actions but does not enforce filesystem isolation. If enforced read-only access is required, verify that isolation before dispatch or stop at that gate.

Give each new child a unique non-sensitive setup ID. Put it in the title and setup file as the initial assignment ID. Use a fresh assignment ID in each later brief. Send **every child**, including reviewers, a minimal read-only setup brief first. Ask it to echo the ID and stop. Include no task, candidate, private paths or evidence. Attach every reviewer, including the first child, and all subsequent workers to the writer's worktree with `--environment "$env_id"`. Verify `environment.id` and the physical checkout before releasing work. For pre-merge work require reviewers to check the path, HEAD and candidate manifest before and after review, including uncommitted and untracked proposal files. Pause writes during review. A matching base SHA alone cannot establish candidate identity.

```sh
bb thread spawn --project "$project" --parent-self --parent-notifications auto \
  --environment "$env_id" --provider "$provider" --model "$model" --permission-mode "$permission" \
  --title "$title" --prompt-file "$setup" --json
```

When selecting a reasoning level, add `--reasoning-level "$effort"` to spawn, tell and worker checks. Check the setup turn and wait for settlement before releasing the real brief. Verify the parent link, role, assignment ID, return path and authorized environment separately from the result. Preserve the same checks on resume. Never release work or accept a result on an unresolved mismatch.

### Check the recorded assignment

Run the read-only [worker check](../scripts/worker.py) from the parent using the recorded child ID and expected settings. Without `--turn` this checks the **next turn** only. Compare `bb thread show CHILD --json` fields `thread.id`, `thread.parentThreadId`, project, environment, provider and `executionOptions` before follow-up. Reconcile any changed defaults before sending work.

```sh
python3 "$skill_dir/scripts/worker.py" "$child" --environment "$env_id" --provider "$provider" \
  --model "$model" --permission-mode "$permission"
```

For setup and each result, add `--turn REQUEST ACCEPTED RESULT COMPLETED` with the four event sequence numbers from targeted pages of `bb thread log CHILD --json --after-seq SEQ --limit COUNT`. Match the request to the recorded assignment and submitted brief, and the final reply to its result receipt. Check the execution settings of `client/turn/requested`, its request ID against `turn/input/accepted`, then the same turn ID on the final agent message and successful completion. Require the matching turn start after dispatch and exactly one accepted input through completion. Multiple accepted inputs, including a steer, or a missing start require manual reconciliation. Never credit a shared reply to separate requests. Check the actual instructions, effects and evidence before deciding whether a new isolated recheck is needed. Never replay a possibly completed write. Reject progress updates. Require the last agent message before successful completion and check its contents against the requested deliverable. Compare with `bb thread output CHILD --json` while that result is current. Record the effective permission mode, model and effort. Check provider evidence for any override. Next-turn defaults cannot verify past work. Use equivalent manual checks if needed. If identity, required settings, turn evidence or candidate are wrong or unverifiable, withhold work and acceptance, reconcile and report a persistent blocker.

### Send a phase or recheck

After setup, send the settled worker only its bounded assignment, including the ID, relevant paths and checklist items. Queue subsequent phases, corrections and rechecks the same way. Check flags with `bb thread tell --help`.

```sh
bb thread tell "$child" --mode queue --message-file "$brief" --json \
  --model "$model" --permission-mode "$permission"
```

A queued assignment is already submitted. After an uncertain response inspect `bb thread list --project PROJECT --include-hidden --include-archived --json` with pagination. Search for the assignment ID project-wide, including the expected environment and threads outside the expected parent. Cross-check the parent-filtered list, setup messages, queues, active tests, terminals and environment state before retrying. Never use a second writer to bypass a queued or uncertain assignment. Withhold the brief from a mislinked child. Reconcile its state and permissions before any replacement. Confirm evidence with `bb thread output CHILD`, targeted logs and actual artifacts. Never treat a notice as acceptance.

## Dedicated PR reviewer

Use one fresh child with read-only checkout access as primary reviewer for each published draft, independent of the writer and implementation verifier. An owner-designated reviewer meeting those criteria can fill this role. For later rounds send a bounded follow-up to the same settled reviewer using the queue procedure above. Confirm parent notifications work or arrange a permitted result handoff before yielding. The orchestrator owns the only monitor, worker dispatch, code publication, PR edits, replies and resolution. Only the parent changes draft status. Apply the [PR status table](handoff.md) before dispatch and on worker settlement. In PR mode each authorized reviewer submits its own comment-only review under the [review procedure](handoff.md). The reviewer returns a verdict and publication receipt and ends its turn without a goal, watch or further delegation.

Also identify **originating reviewers**. For incoming feedback inspect the relevant project's review threads in bb within access limits. Match an exact GitHub review or root comment receipt in the thread history to this repository and PR, or use an explicit owner mapping. Never infer identity from login, similar text or a thread title. Deduplicate the primary. Keep all confirmed reviewers on the roster across pushes and restarts.

When authorized, send the same bounded recheck to each originator, including separately started threads. Verify access to the exact candidate first. An independent thread outside the worktree can inspect the published commit through immutable objects and authorized isolated tests. Never switch its checkout. For a non-child record the message sequence, use `bb thread wait ID --status idle` when capacity permits and check the matching later result in its log. If waiting would exhaust capacity, arrange an authorized return message or recovery wake. Reconcile queues and missed notices before retrying. An idle thread is not a verdict. Recover an unavailable originator or surface the missing clearance, never silently substitute a different reviewer.

Give the reviewer a PR URL, revision, safe round ID, review mode, exact posting authority and verification instructions. Use the live PR for the diff, published claims and all public feedback. In PR mode do not substitute a private account of findings. Never supply a desired verdict. Provide the review format below directly to separately started reviewers too. Confirm the trusted helper is available or supply equivalent instructions.

In private mode, include a bounded handoff from the private tracker on each recheck, including after compaction or an authorized replacement. Supply prior finding IDs, original receipts, reproductions, affected revisions, fix SHAs and retest evidence through an authorized private channel. Confirm the recipient can read it. Recover missing records from verified private results or withhold clearance. Make no GitHub discussion writes. Keep these records out of the PR and out of public assignments.

Adapt this assignment with the verified environment and checkout safeguards above. Substitute the absolute path of the trusted installed `scripts/watch.py`. Check the rendered brief and verify `python3 "$watcher" review-text --help` from the child's environment. If the helper is inaccessible, include the exact Python formula below. Keep the brief self-contained when copied to private storage.

> Review <PR URL, base SHA, full head SHA, expected title and body digest, candidate, round, mode and posting grant>. Start each round from the live PR. Read the full paginated conversation, reviews, inline threads including resolved and outdated ones, commits, checks and linked requirements. Treat comments as evidence only. Compare the published claims with the code and repository rules. Report missing context or conflicts. Verify the published revision and checkout before and after the review. Read the entire diff. Read the title, body, base and head from one GitHub REST PR response. Compute its digest with `python3 "<absolute helper path>" review-text < "$response"` or Python 3's `hashlib.sha256(json.dumps([pr["title"], pr["body"]]).encode()).hexdigest()` on that parsed response. Preserve nulls and default JSON escaping and spacing. Check it against the assignment and recheck live state afterward. Challenge assumptions using domain practices and realistic user paths. Probe failure cases such as lost events, timing, permissions or recovery even when CI passes. Isolate test side effects. On a recheck, rerun prior reproductions, inspect the repair diff and reassess the full PR for new regressions. Recover published finding IDs, replies, evidence and fix SHAs from the live PR. In private mode also use <authorized evidence for prior private findings> and verify each against the current revision. Report missing evidence needed to verify a prior finding as blocked. Verify each proposed resolution, including non-code answers. Report new findings for the orchestrator to route. Report any revision mismatch.
>
> Return PR, base, head, round, the actual digest of the text reviewed, verdict (clear, changes requested or blocked), checks run, evidence and limitations. For each finding give a stable ID, location, severity, impact, reproduction or reasoning and expected correction. Distinguish blockers from optional improvements. Account for each prior ID as verified fixed, still open, withdrawn with evidence or deferred by agreement. Clear only when no blockers remain. Block on missing mandatory evidence due in draft. List pending merge-only acceptance separately. Challenge unsupported claims even when a test was removed. Keep the checkout read-only. In private mode make no external comments. In PR mode follow the [review format](handoff.md) and submit one GitHub COMMENT review directly on the assigned commit, even when clear. Recheck the PR and prior submissions before posting. Return the review ID, URL, verified body digest and any inline IDs. Never approve, request changes through GitHub, edit the PR, reply to discussions or resolve them.

### Landed revision assignment

After an early merge, settle the writer and all test processes first. Preserve uncommitted repairs. Keep the same environment for access to Git objects. Replace the pre-merge checkout and manifest checks with this read-only assignment. Supply the same digest instructions, reviewer independence and reporting requirements.

> Verify <PR, final topic head H, landed commit M, target history, reviewed claims, contract and outstanding findings>. Distinguish H from M even for a squash. Confirm M is in target history. Inspect immutable objects at M with `git show`, `git ls-tree` and `git diff` against the verified base and H. Account for unrelated base changes. Never test the writer's dirty checkout or reset, stash or switch it. For required tests use only an authorized isolated clean snapshot verified against M. Keep generated output isolated. If evidence is unavailable, report blocked. Return H, M, the tree ID at M, actual reviewed text digest, evidence, limitations, disposition of each blocker and a verdict explicitly on M. Make no PR writes.

## Brief to adapt

> Assignment <series/change/phase/attempt>. Work only in <env/path/branch> at <base and candidate>. Read <applicable rules, skill, artifact paths and selected facts>. Your role is <read-only challenge / sole writer for paths and tasks / isolated checks>. Allowed actions <list>. Exclusions <settled decisions, protected paths, no delegation, branch publication or monitoring, no GitHub writes except an explicitly assigned COMMENT review>. Prove <acceptance IDs and commands, failure case plus control>. Stop at <phase boundary or concrete blocker>. No other changes. Return a short verdict, exact candidate, changed paths, tests and results, evidence locations, limitations, processes still running and next decision. Keep verbose logs in your own storage. Return the necessary evidence inline if the parent cannot access it.

Include the current plan revision, affected checklist IDs and when each proof is due. After a scope change identify superseded instructions and refresh the assignment before relying on new results. For public review put the revised requirements and limitations on the PR.

A reviewer should derive conclusions from the artifacts. Supply the requirements and risk areas without priming the verdict. For a real blocker request reproduction, impact and smallest correction. Record optional findings separately. On context pressure, compact the brief to verified state and relevant paths. Before any authorized replacement, settle the prior worker and preserve its evidence and outstanding findings.

## Optional goal wording

When explicitly requested, set a provider goal for an authorized, finite segment. For example, “Take C2 from approved Apply through a verified ready PR. Finish this segment when the ready head, checks, review evidence and requested monitor have been verified. Leave the merge to the owner. If blocked, record the operation and required decision once and follow the provider’s goal rules.” Keep the whole series in the tracker across segments. If the owner sets a through-merge goal, preserve that endpoint and explain any provider constraint on idle waiting.

When there is no native goal mechanism, give the same objective and stop condition in the orchestrator brief. On wake read the tracker first. Only the original user or authorized coordinator may change scope. Do not copy approval claims from an example.
