---
name: openspec-deliver-series
description: "Deliver, resume or troubleshoot an agreed one-PR or multi-PR OpenSpec plan in bb through verified human merges. Delivery requires the OpenSpec CLI and an initialized project or selected store. For planning use openspec-plan-series."
license: MIT
---

# Deliver an OpenSpec series

Own decisions, sequencing, evidence and user communication. Delegate bounded work only within the requested worker setup. No particular provider, orchestration plugin, branch name or number of PRs is assumed.

**Always**

- Keep one orchestrator, one active change and one writer per checkout, including generated files, test processes, staging and publishing.
- Require independent review the writer did not produce. Green CI alone clears no review gate.
- Reconcile live state with the tracker before any retry. Never replay a possibly accepted operation, repeat an archive or replace an uncertain writer.
- Never approve, merge, enable auto-merge, bypass protection or push to the base branch. Human merges count as approval only under repository policy.
- Keep prompts, private evidence and credentials out of PRs.

## Check the project

Read the request, any agreed plan and existing private state first. Only real series work needs this check. A generic `/plan`, the repository name or work on OpenSpec tooling alone does not request this workflow. Help and read-only diagnosis need no setup. For simulations use only supplied facts.

On resume, preserve the series and reconcile any missing or changed recorded root or store first. Match local roots by repository and relative location across worktrees and a separate store by its recorded identity. Never apply the new-project fallback on resume.

From the target checkout run `openspec list --json` once and pass any selected `--store <id>` on every applicable command. Read `root` and `status` even on nonzero exit. An empty change list says nothing about setup.

| Result | Action |
| --- | --- |
| Store error: a selected or default store fails, or a diagnostic says “Declared in” or “Invalid store declaration in” for `openspec/config.yaml` or `config.yml`, even with a null root | Stop and report the CLI message and fix. Never switch targets or retry unscoped. |
| No project, new series only: null root, sole error `no_openspec_root` or `no_root_with_registered_stores`, no selected store | Never select a suggested store automatically. If the skill was auto-selected, quietly return to ordinary work within the request: no setup prompt, series handoff, launch request or workers. On an explicit series request offer `openspec init`, an existing store or ordinary work and wait unless already answered. Initialize only on explicit request, then repeat discovery. |
| Missing CLI, invalid JSON, missing root field or unexpected failure | This cannot establish absence. Diagnose before any OpenSpec work. Never use a trial write. |
| Resolved | Verify `root.path` belongs to the intended project or store, then run `openspec context --json` with the same selection. Stop on errors or a mismatch. |

## Establish authority

An explicit request to deliver an agreed plan, including a single PR, commissions ordinary work through the final verified human merge: worktrees, in-scope artifact corrections, implementation, checks, sync and archive, topic pushes, the draft PR and its status, CI and feedback repairs and monitoring in this thread. Honor narrower endpoints, prior restrictions, repository rules and tool permissions first. Loading a skill, planning, a suggested launch prompt or an event grants no authority. No deployment, paid probes or unrelated external communication.

Record separately whether the request grants delegation, reviewer posting, replies, resolution and each status transition. A bare delivery request or a skill update adds no delegation rights or posting rights. On resume preserve existing grants and limits, including draft-only, local-only, private review, manual-resume and no-reply requests. Never delegate around a required human decision.

Continue routine work without asking the owner to approve internal corrections, say Apply, choose ordinary sync or announce a merge. Escalate only changed intent, material tradeoffs, missing authority and genuine blockers, once. Apply a clear [owner decision](references/delivery.md#apply-an-owner-decision) across plan, assignments, evidence and PR without asking again.

| Execution mode | Writer | Independent reviewers | Rule |
| --- | --- | --- | --- |
| **bb child workers requested** | One reusable bb writer per change | Distinct bb children with read-only checkout access for proposal review, Verify and PR review | Act as the orchestrator and choose models and effort. Keep decisions, evidence, branch and PR publication and monitoring with the parent. Never substitute native subagents or quietly take over implementation. |
| **Reviewers only** | The coordinator writes | Only the requested bb reviewers, roles kept separate | Delegate nothing else. |
| **Local only or no delegation grant** | The coordinator | The authorized independent review path | Start no workers. Flag the first unavoidable review stop before starting work and stop there if still unmet. |

On an explicit mode change, settle outstanding work and tests, preserve the current candidate and evidence, then transfer ownership at the next unassigned step.

## Start or recover

1. Read repository rules and `bb status --json`. Confirm the project, host, clean coordination checkout, remote, protected base and skills. Confirm the agreed revision, active change, execution mode and review path. If a necessary decision is missing, continue independent authorized work and ask only at the affected boundary. If the sequence itself needs design, use `openspec-plan-series`.
2. Verify the handoff is readable and private thread storage is writable. Copy the plan with stable IDs there and maintain [one tracker](assets/state.md) per series outside the repository. Record intent before dispatch or external writes and verified outcomes after.
3. **On restart, duplicate notice or timeout**, match plan revision, worker IDs (including hidden and archived), active processes, branch, dirty files, local and remote heads, OpenSpec active and archive state, PR, reviews, checks and any watcher to the tracker. A worker marked idle can still have running processes. Discard stale wakes. Resume at the earliest unmet gate.
4. **Check write targets before dispatch and again in the actual worktree before writes.** Resolve the application and selected OpenSpec root to physical paths. For each record the Git top level (`git -C PATH rev-parse --show-toplevel`), HEAD, owner, write authority and covering PR. A named store can point outside the checkout. Keep an unresolved store read-only. A separate checkout requires explicitly authorized writes and its own review and publication path. If one PR cannot include the required work, stop before any store write and obtain a revised scope. Never silently switch stores. Verify the final diff covers every intended artifact.
5. Pin the verified base and provision a fresh managed worktree per change. Repeat the project check in the actual worktree before writes. For real delegation follow [worker setup](references/workers.md) before dispatch: verify provider support and capacity and choose a suitable model and effort within the owner's limits. The [roles.py](scripts/roles.py) helper is optional. Do not research pricing or calculate costs.

## Run the current change

Use native OpenSpec instructions, evidence and lifecycle actions directly. Reuse an existing valid artifact instead of recreating it. Each row ends only when its evidence exists for the current candidate.

| Phase | Actor | Exit evidence | Read |
| --- | --- | --- | --- |
| 1. Prepare and challenge | Writer, then proposal reviewer | Strictly valid artifacts. Independent read-only review of scope, feasibility, hidden dependencies and tests is accepted. | [Prepare](references/delivery.md#prepare-and-revise) |
| 2. Apply | Writer | Tasks marked with evidence, focused tests and repository gates pass, strict validation, candidate commit or full manifest including untracked paths | [Implement](references/delivery.md#implement-and-verify) |
| 3. Verify | Fresh verifier | Independent review of the pinned candidate against requirements and actual tests. Every blocker repaired by the same writer and reverified. | [Implement](references/delivery.md#implement-and-verify) |
| 4. Sync and archive | Writer | Canonical specs match every delta, archived once at the required point, strict validation and final checks | [Archive](references/delivery.md#sync-and-archive) |
| 5. Publish and review the draft | Parent publishes. PR reviewers review. | One draft PR for this change. Every required reviewer clears the final revision. Zero unresolved discussions. Checks due in draft pass. | [PR review](references/review.md) |
| 6. Invite human review | Parent | Transition to ready verified and the owner invited once, with remaining merge conditions | [PR status](references/status.md) |
| 7. Merge and advance | Human merges. Parent verifies. | Reviewed content landed, post-merge checks pass on the actual revision, next base verified | [Monitoring and merge](references/monitor.md) |

- **Verify** needs a fresh reviewer on the pinned candidate. Return fixes to the same writer and renew the tests and independent review.
- **Draft status.** Keep the PR in draft while anyone implements, verifies, reviews or repairs. Apply the [PR status table](references/status.md#pr-status-table) after every change. Reopen affected gates after every push, including test-only fixes. Keep the same PR and reviewers. As soon as the draft prerequisites pass, mark ready and invite the owner. Stop here for an invitation-only request.
- **Advance.** Wait for the required human merge with monitoring active. Once the reviewed content landed and post-merge checks passed on the actual revision, start the next change from a fresh verified base unless manual resumption was requested. Apply the same gate to the last change. At an earlier endpoint report what remains unmerged. Never treat a completed phase as a completed series.

## Failures and notifications

Classify product, fixture, environment, provider and authority failures before acting. Preserve diagnostics. For a plausible transient allow one authorized retry on the same candidate unless local policy is stricter. Never blindly retry writes. On recurring defects stop patching symptoms and review the shared invariant with a failing case and a working control. After two attempts without new evidence, or immediately for a permanent rejection, record one blocker with the exact operation, revision, evidence, missing prerequisite and next safe action. Resume when facts change. Respect explicit stops and any active goal's actual rules.

Send one actionable message when the owner can unblock work. State what passed, what remains unknown, the blocked milestone and who can act. Give permitted options, a recommendation and its tradeoff. If only one action is allowed, name it directly. Keep optional observations out of blocker messages and suppress repeat questions on unchanged wakes.

Reserve human notifications for ready for review, withdrawal, ready for re-review, later merge eligibility, an actionable decision or blocker, and final completion. Summarize changes since the last review. Record the PR, reviewed candidate, review cycle, event kind and message receipt in the tracker, and reconcile history before repeating an uncertain notification. Respect notification settings. Keep routine progress and internal wakes quiet.

Let child completion notices and a single verified monitor wake the orchestrator. Avoid repeated full-log reads, background polling and duplicate progress reports. Keep detailed logs private and inspect targeted evidence at each gate.
