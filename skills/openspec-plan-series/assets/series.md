# <objective> • <series ID and revision>

- Project, repository, target branch, inspected revision, OpenSpec root or store
- Source of scope, settled decisions and exclusions
- Success endpoint and sequencing rule
- Repository rules for authorization, review, archive timing, CI, merge and release
- Known environment constraints and checks still to run
- Execution mode (local, requested delegation or undecided), permitted checkout, worker constraints, provider/data boundaries and budget
- PR reviewer arrangement, visibility of findings, who may reply and which discussions they may resolve
- Open decisions, owner and which step they block

## PR boundaries

Start with one PR. For each additional PR, explain the concrete value of the split and what would be lost by combining adjacent changes. Keep a single change as C1 when it suffices.

## C1 • <change-name> • depends on <none or earlier IDs>

Outcome, affected interfaces/specs, non-goals and safe rollback.
- [ ] C1.1 <observable behavior> — <test or evidence>
- [ ] C1.2 <regression or failure case and working control> — <proof>
- [ ] C1.3 <integration or compatibility criterion> — <where it can run>

For each proof, use **Observed** with the inspected revision, result and evidence location, or **Pending** with the check, expected result and phase. Leave delivery items unchecked until verified. Repeat for each PR. Record live delivery outcomes in the tracker.

Example checklist entries to replace

> - [ ] C1.1 Add opt-in JSON export — **Pending** during implementation. Parse flagged output as JSON and compare ordinary output to the existing fixture.
> - [ ] C2.1 Import that format after C1’s verified merge — **Pending** during integration. Round-trip a valid export and reject malformed input without partial writes.

## Follow-ups outside delivery

- <observation, owner and timing> (does not gate completion)

## Suggested request for the owner to send

Choose one clause for the proposed launch. Planning never authorizes dispatch. For full delivery with no execution mode specified, include the default review request in the actual prompt. State the proposed checkout and any review constraint in the handoff.

- Default — Use a fresh managed worktree per change. Keep implementation with the coordinator. I request bounded read-only bb child reviewers for independent plan review, verification and final review, including rechecks, on the current provider.
- Local only — Work locally in <authorized checkout>. Do not start child workers. Use <available independent review path>. If none is available, flag the first unavoidable stop before starting work, normally proposal review.
- Delegated — Coordinate bb child workers, including independent reviewers, within <constraints> using <authorized environment or fresh managed worktree per change>.

For full delivery, insert the selected execution clause and the applicable review instructions in the same proposed request. For local-only work replace the bb thread with the agreed independent review path. For private review keep findings and responses in bb and omit publication and resolution. Preserve restrictions on delegation, publication, replies and resolution independently. Remove out-of-scope operations. For a narrower endpoint say exactly where to stop and whether monitoring continues.

> /openspec-deliver-series Deliver <series ID/revision, attached> through the final verified human merge. <Selected execution clause>. Handle in-scope planning, revisions, implementation, checks, sync and archive, topic pushes and draft PRs, readiness, CI repairs, review fixes and replies. For each draft PR, use a dedicated independent bb reviewer thread. Coordinate with any other verified originating bb reviewers, including separately started threads. Return repairs to the same reviewers until each clears the final revision. Publish substantiated findings inline, reply with evidence and resolve verified discussions across the PR, including human and mixed discussions unless explicitly reserved. Leave approval and merging to me. Monitor automatically, including recovery wakes and base checks. Notify me once the PR can be merged, with all feedback addressed, zero unresolved discussions and required checks passing. Report real decisions, blockers and final completion. Continue after each verified merge without a resume message.
