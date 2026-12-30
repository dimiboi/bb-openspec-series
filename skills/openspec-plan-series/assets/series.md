# <objective> • <series ID and revision>

- Project, repository, target branch, inspected revision, OpenSpec root or store
- Source of scope, settled decisions and exclusions
- Endpoint (draft, human review invitation, merge eligibility or verified merge), sequencing rule and parent authority to change draft status
- Evidence due in draft, checks triggered only by promotion, human acceptance and approvals due before merge, and optional observations. For each blocker record who can unblock it and how.
- For each required human check, record its source, gap in automated coverage, responsible person, success criterion and deadline. Check compatibility with archive timing.
- Repository rules for authorization, review, archive timing, CI, merge and release
- Known environment constraints and checks still to run
- Execution mode (local, requested delegation or undecided), permitted checkout, worker constraints, provider/data boundaries and any explicit owner limits
- PR reviewer arrangement, visibility of findings and verdicts, who posts reviews, who may reply and which discussions they may resolve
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

Example with two different acceptance criteria

> - [ ] C1.1 Reliable submission — **Pending in draft**. Reload the page, submit one answer in a browser test and verify the saved answer resumes the correct delivery exactly once.
> - [ ] C1.2 Unaided discovery — **Pending before merge** in a plan where the owner explicitly requires this observation. The designated tester must find the control after reload without hints. The browser script already knows where to click. Record the observed result on the merge checklist if project policy allows.

Keep C1.1 in the implementation tasks. Without a discovery requirement, omit C1.2 from required work. If useful, list it below instead.

## Follow-ups outside delivery

- <optional observation after merge, owner only if agreed> (does not gate completion)

## Suggested request for the owner to send

Planning never authorizes dispatch. The request the owner sends is the only grant, so each paragraph must stand on its own. The launch has three paragraphs: **execution**, **review** and **status**. For full delivery with no execution mode specified, propose the default request. For other choices, replace the entire paragraph with the alternative below and keep the rest. Fill in the plan reference and return one self-contained request.

### Default request

> /openspec-deliver-series Deliver <series ID/revision, attached> through the final verified human merge. Act as the orchestrator. Use a fresh managed worktree per change. I request bb child threads on the current provider for one reusable writer per change and separate reviewers for proposal review, implementation verification and final PR review. Reviewers have read-only checkout access. Use your judgment to choose the model and reasoning effort for each assignment within my limits. Return repairs to the writer. Keep decisions, branch and PR publication and monitoring with the parent. Do not substitute native subagents or allow further delegation. Handle in-scope planning, revisions, implementation, checks, sync and archive, topic pushes and CI repairs.
>
> Keep proposal and Verify reviews private. For each draft PR, use a dedicated independent bb reviewer thread and keep the same reviewer across rounds. Coordinate with any other verified originating bb reviewers, including separately started threads. Return repairs to the same reviewers until each clears the final revision. Once published, use the PR as the source of truth for review. I authorize each assigned PR reviewer to post one comment-only GitHub review per round, with new findings inline and a verdict even when clear. Have the parent reply with evidence and resolve verified discussions across the PR, including human and mixed discussions unless explicitly reserved.
>
> Have the parent open a draft and keep it in draft while agents work. Once workers settle, all assigned reviewers clear the current revision, all feedback is addressed with zero unresolved discussions and all checks due in draft pass, mark it ready and invite me to review immediately. Tell me what still blocks merge. Return it to draft before renewed work and invite me back after rechecking. Confirm merge eligibility separately if it comes later. Monitor automatically, including recovery wakes and base checks. Leave approval and merging to me. Report real decisions, blockers and final completion. Continue after each verified merge without a resume message.

### Alternatives

**Reviewers only** replaces the execution paragraph. The coordinator writes.

> /openspec-deliver-series Deliver <series ID/revision, attached> through the final verified human merge. Use a fresh managed worktree per change and keep the coordinator as writer. I request only independent bb child reviewers with read-only checkout access for proposal review, implementation verification and final PR review, including rechecks. Use your judgment to choose the model and reasoning effort for each assignment on the current provider within my limits. Do not substitute native subagents or allow further delegation. Handle in-scope planning, revisions, implementation, checks, sync and archive, topic pushes and CI repairs.

**Local only** replaces the execution and review paragraphs. Name the checkout and the agreed independent review path. If none is available, name the first unavoidable stop, normally proposal review, so the coordinator flags it before starting work.

> /openspec-deliver-series Deliver <series ID/revision, attached> through the final verified human merge. Work locally in <authorized checkout>. Do not start child workers. Handle in-scope planning, revisions, implementation, checks, sync and archive, topic pushes and CI repairs. Use <agreed independent review path> for proposal review, implementation verification and final PR review. If it is unavailable, stop at <first unavoidable review stop>.
>
> Keep proposal and Verify reviews private. Once published, use the PR as the source of truth for review. Return repairs to the same reviewer until it clears the final revision. Have the parent reply with evidence and resolve verified discussions across the PR, including human and mixed discussions unless explicitly reserved.

**Private review** replaces the review paragraph. Nobody posts reviews, replies or resolves discussions.

> Keep review findings and responses private in bb. For each draft PR, use a dedicated independent bb reviewer thread and keep the same reviewer across rounds. Coordinate with any other verified originating bb reviewers, including separately started threads. Return repairs to the same reviewers until each clears the final revision. Fix issues without posting reviews or replies or resolving discussions. Tell me about any open discussion only I can resolve.

**Local and private** uses the local execution paragraph and replaces the review paragraph with this one.

> Keep review findings and responses private. Return repairs to the same reviewer until it clears the final revision. Fix issues without posting reviews or replies or resolving discussions. Tell me about any open discussion only I can resolve.

For a narrower endpoint, replace “through the final verified human merge” with the endpoint and cut the status paragraph after the last step it reaches. A stop at the first draft keeps only the first sentence. A stop at human review ends after “Tell me what still blocks merge.” A stop at merge eligibility ends after “Confirm merge eligibility separately if it comes later.” and includes any required human approvals. Then add whether monitoring continues, and always keep “Leave approval and merging to me.” and “Report real decisions, blockers and final completion.” Preserve earlier restrictions on delegation, publication, replies, resolution, status and notifications.
