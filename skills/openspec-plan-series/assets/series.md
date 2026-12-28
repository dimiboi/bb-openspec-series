# <objective> • <series ID and revision>

- Project, repository, target branch, inspected revision, OpenSpec root or store
- Source of scope, settled decisions and exclusions
- Success endpoint and sequencing rule
- Repository rules for authorization, review, archive timing, CI, merge and release
- Known environment constraints and checks still to run
- Requested orchestrator and worker constraints, provider/data boundaries and budget
- Open decisions, owner and which step they block

## C1 • <change-name> • depends on <none or earlier IDs>

Outcome, affected interfaces/specs, non-goals and safe rollback.
- [ ] C1.1 <observable behavior> — <test or evidence>
- [ ] C1.2 <regression or failure case and working control> — <proof>
- [ ] C1.3 <integration or compatibility criterion> — <where it can run>

Repeat for each PR. Leave the live worktree, head and evidence to the delivery tracker.

## Follow-ups outside delivery

- <observation, owner and timing> (does not gate completion)

## Suggested request for the owner to send

Deliver <series ID/revision, attached> using openspec-deliver-series. Coordinate bb child workers within <constraints>. Work on one change at a time in fresh managed worktrees. I authorize <specific operations and limits, including whether to publish drafts, update PRs, mark ready, reply, resolve and monitor>. Stop for <decisions>. Leave merges to humans. Resume <automatically on verified merge or on request>. Finish at <endpoint>. Report the PRs, evidence, remaining risks and follow-ups.
