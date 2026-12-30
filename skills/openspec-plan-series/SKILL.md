---
name: openspec-plan-series
description: "Plan one PR or a justified series for autonomous OpenSpec delivery in bb. Requires the OpenSpec CLI and an initialized project or selected store. For a standalone proposal use openspec-propose."
license: MIT
---

# Plan an OpenSpec series

Produce a private plan and one proposed launch request that a fresh thread can execute without this conversation. A plan grants no permissions and creates no OpenSpec changes.

| Step | Output | Stop when |
| --- | --- | --- |
| 1. Check intent and project | A resolved root or store, or a quiet return to ordinary work | The request is not series work, or the project check fails |
| 2. Establish scope | Objective, decisions, constraints, non-goals, endpoint | A consequential decision is open |
| 3. Choose PR boundaries | One PR, or a split that survives the combination test | — |
| 4. Map evidence | Stable checklist IDs, each with proof and deadline | Requirements conflict |
| 5. Challenge and hand off | Filled [handoff template](assets/series.md) and launch | Always. Planning ends here. |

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

## Establish scope

Establish the objective, settled decisions, constraints, non-goals and definition of done from the request and supplied material. Preserve prior corrections unless superseded. Choose the endpoint explicitly: a draft, an invitation to human review, merge eligibility or a verified merge.

In the target project read the applicable instructions, contribution and review policy, canonical specs, open changes, architecture, tests and CI. Verify the target branch and SHA with Git. Use `openspec-explore` for read-only discovery when needed and finish discovery before the handoff. Never initialize or change a store here. Label remaining assumptions and mandatory preflight checks.

## Choose PR boundaries

**Default to one PR.** A series can contain one change, and a single PR still uses the delivery workflow. Keep tests and documentation with the behavior they support. For every proposed split, name what becomes independently useful, safer to roll back, easier to review or possible to validate before a dependent change. An independent product decision can also justify a boundary. Challenge each adjacent pair by combining them and keep the split only if the concrete benefit outweighs another review and merge. File count, technical layers, worker assignments and lifecycle phases never justify a split.

Order by observable behavior and dependency. Each change must build, test and merge on its own against the previously verified base. Put prerequisite contracts or a risky proof before consumers. Give each change a stable ID, kebab-case name, predecessors, scope and exclusions, affected specs and interfaces, acceptance checks and rollback considerations. Reject cycles, hidden cross-PR dependencies and milestones that leave the base broken. Avoid a separate PR for planning boilerplate.

## Map evidence

Give every required item a stable checkbox and the simplest repeatable proof, labeled observed or pending. Prefer automation and state what remains unobserved.

| Kind of proof | Default deadline | Rule |
| --- | --- | --- |
| Agent verification, tests, lifecycle work | Draft | Due before the human review invitation. |
| Promotion-only checks | After promotion | Identify checks triggered only by promotion up front. |
| Required human acceptance, evidence or approval | Before merge, unless the source says otherwise | Record the source (owner, contract or policy), what automation cannot establish, who supplies it, the success criterion and the milestone it blocks. Preserve required approvals. |
| Optional observation | Follow-ups outside delivery | Never a required task. Do not recruit a tester, ask for consent or volunteer the owner. A reviewer suggestion alone creates no requirement. |

Deferring a requirement preserves its phase unless the owner explicitly changes it. If a new risk warrants a human trial, explain the tradeoff and seek a decision at the affected boundary. Check archive timing before finalizing. Where allowed, keep merge-only acceptance on the merge checklist so it does not block an earlier archive. Surface incompatible requirements before committing to a sequence.

## Challenge and hand off

Design one failure case and one working control per risky boundary. Ask what could pass CI yet break the contract, where permissions or environment limits matter and whether one cause explains several symptoms. Run only authorized read-only probes. If delegated review was requested, give a fresh read-only bb child the draft, constraints and evidence paths, resolve substantiated findings and preserve the original scope. Ask only about consequential open decisions.

Fill [the handoff template](assets/series.md). Compose the launch from its paragraphs to match the owner's limits, then reread the copied text alone and check that it grants nothing the owner excluded. Record the provenance and limits of existing instructions without turning recommendations into approvals. Keep lifecycle steps distinct from product requirements.

When the user wants a durable plan and writes are allowed, save it in private thread storage under a unique series directory, preserving older versions. Otherwise return it inline. Provide the path or attachment, revision, open questions and the proposed launch. A future thread must receive the plan contents or a readable copy. Never assume access to another thread's storage. Keep private plans out of commits, PR descriptions and external stores.

Finish at the plan for a planning request. When delivery is separately authorized, route the agreed revision and current instructions to `openspec-deliver-series`. Starting a new bb thread requires a request for delegation. Do not start workers, schedule monitoring or publish because the template mentions them.
