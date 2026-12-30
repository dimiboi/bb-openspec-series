# Select and direct bb workers

Keep the current capable orchestrator unless the user requests another. For an authorized new orchestrator, prefer the strongest suitable reasoning model within policy and budget. Transfer the private plan and tracker explicitly, verify the receiving thread and retire the former owner before granting write authority. Never fork a long history by default.

## Live discovery

Run `python3 <skill-dir>/scripts/roles.py --environment "$BB_ENVIRONMENT_ID"` on the intended host. Use the coordination environment for the first worktree and recheck on a host change. The script uses the current provider unless given `--provider ID`. Compare candidates only among allowed providers. Use `--model ID` for an explicit worker choice. No credentials, source or prompts are sent to models by the helper. It only reads bb metadata. Keep its output private. Confirm tool and coding capability before assigning work, especially for models described only as fast.

If Python is absent or advice is unclear, use the commands directly. Read `bb thread show --self --json` for the provider and host, `bb provider list --environment ENV --json`, then `bb provider models PROVIDER --environment ENV --json` for each permitted option. For unknown reasoning choices use `bb provider models PROVIDER --environment ENV --selected-model ID --json` or omit the flag. Only send supported reasoning, tier and options. Check availability again after a model error. Do not silently substitute a pinned model or move project data to another provider.

The orchestrator chooses the model and reasoning effort for each assignment. Treat the selector as advice. Respect explicit pins, provider and data boundaries, tool support and budget first. Choose the least expensive suitable option using available capability and cost information. Catalog descriptions alone cannot establish prices. Use the same policy across providers. Avoid fixed model lists and routine owner prompts. Record the choice and reason. Reuse the current worker for related tasks within its capabilities.

- Routine: inventory, narrow probes and bounded fixes within an existing assignment. Keep small coordination tasks in the parent. Prefer efficient workers, moderate effort. Avoid chat-only models for code or tools.
- Technical: implementation, failure analysis and independent verification. Prefer a coding-capable worker, higher effort where available. Use separate contexts even when the same model fits writing and review.
- Escalation: the orchestrator decides architecture and conflicting evidence. Use a stronger worker only for a demonstrated capability gap within budget. A fresh independent reviewer may use the same model as the writer.
- Sparse catalog: use a confirmed capable default or the sole suitable model for all roles with separate contexts. If capability, price limit or permission is unresolved, report it and obtain the missing choice. Never claim savings from token counts alone.

Read `bb concurrency-limit status --json` and active/queued threads. Global and host limits are ceilings, not free slots. Count the parent, other workloads, CPU/RAM and CI capacity. A zero limit pauses launches. Never raise limits. Parallelize only independent reads or isolated tests. Serialize edits. Don't block the last available slot waiting for a queued child. Preserve the assignment and yield to a verified completion notice or permitted recovery wake. If neither can make progress, report the capacity blocker once.

## Dispatch and settlement

Use bb children only when requested. Record the assignment and dispatch intent first. Use one writer per change and a distinct thread for each independent review role. A native subagent ID or summary cannot satisfy a bb assignment. Children may not delegate, publish or monitor. Keep the tracker and owner communication in the parent. Check current flags with `bb thread spawn --help`. Supply the resolved IDs and a small prompt file outside the repo.

Before provisioning, confirm the host, repository and target branch. Record the verified full commit ID as `base_sha` and check that the host has that commit. Inspect `.bb-env-setup.sh` at that revision and the effective `.worktreeinclude` in the source checkout, including any other folders bb will provision. Check the effective copy sources, hooks and their side effects against the authorized scope. Copying and setup can run before the worker starts, even for a read-only assignment.

Choose the provisioner before dispatch. Prefer parent provisioning so the environment can be verified before sending any assignment. Reuse an existing verified change environment on resume. Check the tracker and live environments after an uncertain creation before retrying.

- **Coordinator provisions.** Use this path when the coordinator writes or provisions for a child writer. Provision the change worktree once before writing. Check the provider schema with `bb environment providers --json`, then use `bb environment create` with the project, host and git-worktree provider, specifying the named branch input as the full `base_sha`. Record the returned ID as `env_id`. Wait for ready, verify the path and work there. Keep the coordination checkout clean.
- **Child provisions.** Only a child assigned to provision the change worktree may use `--new-environment worktree --base-branch "$base_sha"` instead of the attachment flag below. Record the resulting environment ID. For either path verify immutable ref support first. If pinning or setup is uncertain, use an authorized preverified environment or stop before provisioning. Never fall back to a moving branch.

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

For setup and each result, add `--turn REQUEST ACCEPTED RESULT COMPLETED` with the four event sequence numbers from targeted pages of `bb thread log CHILD --json --after-seq SEQ --limit COUNT`. Match the request to the recorded assignment and submitted brief, and the final reply to its result receipt. Check the execution settings of `client/turn/requested`, its request ID against `turn/input/accepted`, then the same turn ID on the final agent message and successful completion. Reject progress updates. Require the last agent message before successful completion and check its contents against the requested deliverable. Compare with `bb thread output CHILD --json` while that result is current. Record the effective permission mode, model and effort. Check provider evidence for any override. Next-turn defaults cannot verify past work. Use equivalent manual checks if needed. If identity, required settings, turn evidence or candidate are wrong or unverifiable, withhold work and acceptance, reconcile and report a persistent blocker.

### Send a phase or recheck

After setup, send the settled worker only its bounded assignment, including the ID, relevant paths and checklist items. Queue subsequent phases, corrections and rechecks the same way. Check flags with `bb thread tell --help`.

```sh
bb thread tell "$child" --mode queue --message-file "$brief" --json \
  --model "$model" --permission-mode "$permission"
```

A queued assignment is already submitted. After an uncertain response inspect `bb thread list --project PROJECT --include-hidden --include-archived --json` with pagination. Search for the assignment ID project-wide, including the expected environment and threads outside the expected parent. Cross-check the parent-filtered list, setup messages, queues, active tests, terminals and environment state before retrying. Never use a second writer to bypass a queued or uncertain assignment. Withhold the brief from a mislinked child. Reconcile its state and permissions before any replacement. Confirm evidence with `bb thread output CHILD`, targeted logs and actual artifacts. Never treat a notice as acceptance.

## Dedicated PR reviewer

Use one fresh read-only child as primary reviewer for each published draft, independent of the writer and implementation verifier. An owner-designated reviewer meeting those criteria can fill this role. For later rounds send a bounded follow-up to the same settled reviewer using the queue procedure above. Confirm parent notifications work or arrange a permitted result handoff before yielding. The orchestrator owns the only monitor, all GitHub writes and worker dispatch. The reviewer returns a verdict and ends its turn without a goal, watch or further delegation.

Also identify **originating reviewers**. For incoming feedback inspect the relevant project's review threads in bb within access limits. Match an exact GitHub review or root comment receipt in the thread history to this repository and PR, or use an explicit owner mapping. Never infer identity from login, similar text or a thread title. Deduplicate the primary. Keep all confirmed reviewers on the roster across pushes and restarts.

When authorized, send the same bounded recheck to each originator, including separately started threads. Verify access to the exact candidate first. An independent thread outside the worktree can inspect the published commit through immutable objects and authorized isolated tests. Never switch its checkout. For a non-child record the message sequence, use `bb thread wait ID --status idle` when capacity permits and check the matching later result in its log. If waiting would exhaust capacity, arrange an authorized return message or recovery wake. Reconcile queues and missed notices before retrying. An idle thread is not a verdict. Recover an unavailable originator or surface the missing clearance, never silently substitute a different reviewer.

Adapt this assignment with the verified environment and checkout safeguards above. Substitute the absolute path of the trusted installed `scripts/watch.py`. Check the rendered brief and verify `python3 "$watcher" review-text --help` from the child's environment. If the helper is inaccessible, include the exact Python formula below. Keep the brief self-contained when copied to private storage.

> Review <PR URL, base SHA, full head SHA, expected title and body digest, round> against <intent, requirements, non-goals, repository rules and available checks>. Verify the published revision and checkout before and after the review. Read the entire diff. Read the title, body, base and head from one GitHub REST PR response. Compute its digest with `python3 "<absolute helper path>" review-text < "$response"` or Python 3's `hashlib.sha256(json.dumps([pr["title"], pr["body"]]).encode()).hexdigest()` on that parsed response. Preserve nulls and default JSON escaping and spacing. Check it against the assignment and recheck live state afterward. Challenge assumptions using domain practices and realistic user paths. Probe failure cases such as lost events, timing, permissions or recovery even when CI passes. Isolate test side effects. On a recheck, rerun prior reproductions, inspect the repair diff and reassess the full PR for new regressions. Use <previous finding IDs, latest feedback, replies, evidence and fix SHAs>. Verify each proposed resolution, including non-code answers. Report new findings for the orchestrator to route. Report any revision mismatch.
>
> Return PR, base, head, round, the actual digest of the text reviewed, verdict (clear, changes requested or blocked), checks run, evidence and limitations. For each finding give a stable ID, location, severity, impact, reproduction or reasoning and expected correction. Distinguish blockers from optional improvements. Account for each prior ID as verified fixed, still open, withdrawn with evidence or deferred by agreement. Clear only when no blockers remain. Report missing mandatory evidence as blocked. Make no changes or external comments.

### Landed revision assignment

After an early merge, settle the writer and all test processes first. Preserve uncommitted repairs. Keep the same environment for access to Git objects. Replace the pre-merge checkout and manifest checks with this read-only assignment. Supply the same digest instructions, reviewer independence and reporting requirements.

> Verify <PR, final topic head H, landed commit M, target history, reviewed claims, contract and outstanding findings>. Distinguish H from M even for a squash. Confirm M is in target history. Inspect immutable objects at M with `git show`, `git ls-tree` and `git diff` against the verified base and H. Account for unrelated base changes. Never test the writer's dirty checkout or reset, stash or switch it. For required tests use only an authorized isolated clean snapshot verified against M. Keep generated output isolated. If evidence is unavailable, report blocked. Return H, M, the tree ID at M, actual reviewed text digest, evidence, limitations, disposition of each blocker and a verdict explicitly on M. Make no PR writes.

## Brief to adapt

> Assignment <series/change/phase/attempt>. Work only in <env/path/branch> at <base and candidate>. Read <applicable rules, skill, artifact paths and selected facts>. Your role is <read-only challenge / sole writer for paths and tasks / isolated checks>. Allowed actions <list>. Exclusions <settled decisions, protected paths, no delegation, publication or monitoring>. Prove <acceptance IDs and commands, failure case plus control>. Stop at <phase boundary or concrete blocker>. No other changes. Return a short verdict, exact candidate, changed paths, tests and results, evidence locations, limitations, processes still running and next decision. Keep verbose logs in your own storage. Return the necessary evidence inline if the parent cannot access it.

A reviewer should derive conclusions from the artifacts. Supply the requirements and risk areas without priming the verdict. For a real blocker request reproduction, impact and smallest correction. Record optional findings separately. On context pressure, compact the brief to verified state and relevant paths. Before any authorized replacement, settle the prior worker and preserve its evidence and outstanding findings.

## Optional goal wording

When explicitly requested, set a provider goal for an authorized, finite segment. For example, “Take C2 from approved Apply through a verified ready PR. Finish this segment when the ready head, checks, review evidence and requested monitor have been verified. Leave the merge to the owner. If blocked, record the operation and required decision once and follow the provider’s goal rules.” Keep the whole series in the tracker across segments. If the owner sets a through-merge goal, preserve that endpoint and explain any provider constraint on idle waiting.

When there is no native goal mechanism, give the same objective and stop condition in the orchestrator brief. On wake read the tracker first. Only the original user or authorized coordinator may change scope. Do not copy approval claims from an example.
