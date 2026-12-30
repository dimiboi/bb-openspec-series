"""Offline checks for critical instructions. See workflow-evals.md for agent trials."""
from pathlib import Path
import re
import unittest

SKILLS = Path(__file__).resolve().parents[1] / "skills"
PLAN = SKILLS / "openspec-plan-series"
DELIVER = SKILLS / "openspec-deliver-series"
REFS = DELIVER / "references"


def units(text):
    """Split Markdown into rule units: each heading section, with every blockquote on its own.

    A rule's conditions and action must share a section, so layout edits such as a new
    paragraph or table pass, while example prompts cannot combine with surrounding guidance.
    """
    found, section, quote = [], [], []
    for line in text.splitlines() + ["# end"]:
        if line.startswith(">"):
            quote.append(line.lstrip("> "))
            continue
        if quote:
            found.append(quote)
            quote = []
        if re.match(r"#+ ", line):
            found.append(section)
            section = []
        section.append(line)
    return [" ".join(" ".join(u).split()).casefold() for u in found if u]


def launch_parts(path=PLAN / "assets/series.md"):
    """Return the default launch paragraphs and each alternative's replacement paragraphs."""
    text = path.read_text()

    def quote_after(marker):
        lines = text[text.index(marker):].splitlines()
        start = next(i for i, line in enumerate(lines) if line.startswith(">"))
        block = []
        for line in lines[start:]:
            if not line.startswith(">"):
                break
            block.append(line[1:].strip())
        return [" ".join(p.split()) for p in "\n".join(block).split("\n\n")]

    return {"default": quote_after("### Default request"),
            "reviewers": quote_after("**Reviewers only**"),
            "local": quote_after("**Local only**"),
            "private": quote_after("**Private review**"),
            "local-private": quote_after("**Local and private**")}


def compose(*choices):
    """Build the request an owner would send: replace whole paragraphs, keep the rest."""
    parts = launch_parts()
    execution, review, status = parts["default"]
    if "reviewers" in choices:
        execution, = parts["reviewers"]
    if "local" in choices:
        execution, review = parts["local"]
    if "private" in choices:
        review, = parts["local-private" if "local" in choices else "private"]
    return "\n\n".join((execution, review, status))


class WorkflowContracts(unittest.TestCase):
    def require_rule(self, path, *parts, text=None):
        # Keep the conditions and their action together. Matching scattered keywords
        # across files would let unrelated instructions or example prompts satisfy a guard.
        found = units(path.read_text() if text is None else text)
        self.assertTrue(any(all(part.casefold() in u for part in parts) for u in found),
                        f"{path.relative_to(SKILLS)} lacks a rule covering {parts}")

    def test_rule_matching_survives_layout_but_not_deletion(self):
        path = DELIVER / "SKILL.md"
        text = path.read_text()
        rule = ("what passed", "blocked milestone", "who can act", "tradeoff")
        self.require_rule(path, *rule)
        split = text.replace("the blocked milestone and who can act.",
                             "the blocked milestone and who can act.\n\n")
        self.assertNotEqual(split, text)
        self.require_rule(path, *rule, text=split)
        with self.assertRaises(AssertionError):
            self.require_rule(path, *rule, text=text.replace("who can act", "someone"))
        moved = text.replace("Send one actionable message", "## Elsewhere\n\nSend one actionable message")
        with self.assertRaises(AssertionError):
            self.require_rule(path, "classify product", "blocked milestone", text=moved)
        quoted = units("## Rules\n\nAsk first.\n\n> Then publish.\n")
        self.assertFalse(any("ask first" in u and "publish" in u for u in quoted))

    def test_project_check_is_identical_in_both_skills(self):
        def section(folder):
            text = (folder / "SKILL.md").read_text()
            return text.split("## Check the project", 1)[1].split("\n## ", 1)[0]
        self.assertEqual(section(PLAN), section(DELIVER))

    def test_project_check_precedes_series_work(self):
        for folder, start in ((PLAN, "## Establish scope"), (DELIVER, "## Establish authority")):
            with self.subTest(skill=folder.name):
                path = folder / "SKILL.md"
                text = path.read_text()
                description = text.split("description: ", 1)[1].splitlines()[0]
                self.assertIn("OpenSpec CLI", description)
                self.assertIn("initialized project or selected store", description)
                self.assertLess(text.index("openspec list --json"), text.index("openspec context --json"))
                self.assertLess(text.index("openspec context --json"), text.index(start))
                self.require_rule(path, "target checkout", "--store", "status", "nonzero exit")
                self.require_rule(path, "root.path", "intended project", "same selection")
                self.require_rule(path, "generic `/plan`", "tooling", "simulations", "supplied facts")

    def test_missing_project_and_store_failures(self):
        for folder in (PLAN, DELIVER):
            with self.subTest(skill=folder.name):
                path = folder / "SKILL.md"
                self.require_rule(path, "no_openspec_root", "no_root_with_registered_stores",
                                  "null root", "no selected store", "never select a suggested store",
                                  "auto-selected",
                                  "ordinary work", "no setup prompt", "series handoff")
                self.require_rule(path, "explicit series request", "openspec init", "existing store",
                                  "ordinary work", "wait", "repeat discovery")
                self.require_rule(path, "invalid store declaration", "message and fix",
                                  "never switch targets", "retry unscoped")
                self.require_rule(path, "missing CLI", "invalid JSON", "missing root field",
                                  "cannot establish absence")
                self.require_rule(path, "recorded root", "reconcile", "on resume",
                                  "relative location", "recorded identity")
        self.require_rule(DELIVER / "SKILL.md", "repeat the project check", "actual worktree")

    def test_planning_only(self):
        skill = PLAN / "SKILL.md"
        self.require_rule(skill, "planning request", "requires a request for delegation",
                          "do not start workers")
        self.require_rule(skill, "creates no OpenSpec changes")
        self.require_rule(PLAN / "assets/series.md", "Observed", "revision", "Pending", "expected result")
        self.require_rule(PLAN / "assets/series.md", "Local", "Do not start child workers")

    def test_human_checks_need_a_basis_and_a_deadline(self):
        skill = PLAN / "SKILL.md"
        self.require_rule(skill, "prefer automation", "follow-ups outside delivery",
                          "do not recruit", "suggestion alone")
        self.require_rule(skill, "required human acceptance", "source", "success criterion",
                          "milestone", "archive timing", "merge checklist")
        self.require_rule(PLAN / "assets/series.md", "reliable submission", "in draft",
                          "unaided discovery", "before merge")
        procedure = DELIVER / "references/delivery.md"
        self.require_rule(procedure, "proposal review", "archive timing", "merge checklist",
                          "never check off an unperformed test")
        self.require_rule(procedure, "at verify", "each claim due now", "scripted", "pending")
        self.require_rule(REFS / "review.md", "evidence due in draft",
                          "merge-only acceptance", "unsupported claims")

    def test_owner_decisions_preserve_remaining_obligations(self):
        procedure = DELIVER / "references/delivery.md"
        self.require_rule(procedure, "mandatory policy", "approvals", "only proof",
                          "continue independent work")
        rows = [line.casefold() for line in procedure.read_text().splitlines() if line.startswith("|")]
        for choice, effect in (("defer for now", "original deadline"),
                               ("test before merge", "withhold merge advice"),
                               ("test after merge", "one owner follow-up"),
                               ("remove the test", "no follow-up")):
            with self.subTest(choice=choice):
                self.assertTrue(any(choice in row and effect in row for row in rows))
        self.require_rule(procedure, "volunteering", "existing deadline", "clarify once")
        self.require_rule(procedure, "duplicate input", "unfinished steps", "never count",
                          "reject stale results", "after archive")
        self.require_rule(procedure, "still active", "live canonical specs", "only the outstanding",
                          "already applied", "archive move")
        self.require_rule(DELIVER / "assets/state.md", "decision", "checklist ID",
                          "previous and new timing", "evidence to refresh")
        self.require_rule(REFS / "status.md", "tracker-only", "return to draft",
                          "before dispatch", "final head and PR text", "unrelated blockers")

    def test_actionable_blockers(self):
        self.require_rule(DELIVER / "SKILL.md", "what passed", "blocked milestone",
                          "who can act", "tradeoff", "suppress repeat questions")
        self.require_rule(REFS / "status.md", "mandatory check", "without offering",
                          "settled answer")

    def test_handoff_has_independent_review_path(self):
        template = PLAN / "assets/series.md"
        self.require_rule(template, "no execution mode specified", "default request",
                          "replace the entire paragraph")
        self.require_rule(template, "Reviewers only", "replaces the execution paragraph",
                          "coordinator writes")
        self.require_rule(template, "Local only", "replaces the execution and review paragraphs",
                          "first unavoidable stop", "before starting work")
        skill = DELIVER / "SKILL.md"
        self.require_rule(skill, "reviewers only", "coordinator writes", "only the requested")
        self.require_rule(skill, "no delegation grant", "start no workers", "before starting work")
        self.require_rule(skill, "bare delivery request", "no delegation rights")

    def test_model_selection_is_discretionary(self):
        workers = DELIVER / "references/workers.md"
        self.require_rule(workers, "orchestrator chooses", "explicit pins", "efficient models",
                          "do not research pricing or calculate costs")
        self.require_rule(workers, "optional suggestions", "roles.py", "advisory",
                          '--environment "$env_id"')
        self.require_rule(workers, "before dispatch", "worker's actual environment",
                          '--environment "$env_id"', "withhold the assignment", "required model or effort")
        self.require_rule(workers, "child provisions", "independent of the checkout",
                          "verify its catalog before releasing")
        self.require_rule(DELIVER / "SKILL.md", "roles.py", "helper is optional",
                          "verify provider support and capacity")
        for choices in ((), ("reviewers",), ("local",), ("private",), ("local", "private")):
            launch = compose(*choices)
            if "local" not in choices:
                self.assertIn("Use your judgment to choose the model and reasoning effort", launch)
            self.assertNotRegex(launch.lower(), r"expensive|cheap|pric[ei]|cost|roles[.]py")

    def test_assignment_ownership_and_recovery(self):
        skill = DELIVER / "SKILL.md"
        self.require_rule(skill, "bb child workers requested", "one reusable bb writer",
                          "never substitute native subagents", "publication")
        self.require_rule(skill, "mode change", "settle", "preserve", "unassigned")
        workers = DELIVER / "references/workers.md"
        self.require_rule(workers, "queued child", "capacity blocker", "never raise limits")
        self.require_rule(workers, "dispatch intent", "native subagent", "may not delegate")
        self.require_rule(workers, "read-only setup brief", "every child", "include no task")
        self.require_rule(workers, "enforced read-only", "isolation", "before dispatch",
                          "permission mode", "every follow-up")
        self.require_rule(workers, "request ID", "turn ID", "withhold work", "next-turn defaults")
        self.require_rule(workers, "thread.parentThreadId", "executionOptions", "next turn")
        self.require_rule(workers, "uncertain response", "--include-hidden", "--include-archived",
                          "before retrying", "outside the expected parent", "queued or uncertain assignment")
        self.require_rule(DELIVER / "references/delivery.md", "same writer", "pause checkout writes",
                          "distinct bb threads with read-only checkout access", "rechecks to the same reviewer")
        self.require_rule(REFS / "review.md", "sole publisher", "exclusive Git",
                          "same writer before any repair")
        self.require_rule(DELIVER / "assets/state.md", "execution mode", "parent and child IDs",
                          "model selection reason", "result receipt", "settlement")

    def test_default_review_permissions_in_launch_block(self):
        # The owner sends just the launch. Surrounding guidance grants nothing.
        launch = compose()
        self.assertTrue(launch.startswith("/openspec-deliver-series Deliver "))
        for phrase in ("Act as the orchestrator", "I request bb child threads",
                       "current provider", "one reusable writer per change",
                       "separate reviewers for proposal review, implementation verification",
                       "model and reasoning effort", "Return repairs to the writer",
                       "publication and monitoring with the parent",
                       "Do not substitute native subagents or allow further delegation",
                       "dedicated independent bb reviewer thread", "same reviewer",
                       "originating bb reviewers", "resolve verified discussions across the PR",
                       "human and mixed discussions unless explicitly reserved",
                       "zero unresolved discussions", "Leave approval and merging to me"):
            self.assertIn(phrase, launch)
        self.assertEqual(len(launch_parts()["default"]), 3)

    def test_alternative_launches_exclude_incompatible_grants(self):
        # Each alternative replaces whole paragraphs, so no grant survives by accident.
        post = "I authorize each assigned PR reviewer"
        reply = "Have the parent reply with evidence"
        resolve = "resolve verified discussions"
        child = "I request bb child threads"
        launches = {choices: compose(*choices) for choices in
                    ((), ("reviewers",), ("local",), ("private",), ("local", "private"),
                     ("reviewers", "private"))}
        for choices, launch in launches.items():
            with self.subTest(choices=choices):
                self.assertEqual(launch.count("/openspec-deliver-series"), 1)
                for phrase in ("keep it in draft while agents work", "Leave approval and merging to me",
                               "Keep proposal and Verify reviews private" if "private" not in choices
                               else "Keep review findings and responses private"):
                    self.assertIn(phrase, launch)
                self.assertNotIn("<Selected", launch)
                if "private" in choices:
                    for grant in (post, reply, resolve, "PR as the source of truth"):
                        self.assertNotIn(grant, launch)
                    self.assertIn("without posting reviews or replies or resolving discussions", launch)
                if "reviewers" in choices or "local" in choices:
                    self.assertNotIn(child, launch)
                    self.assertNotIn("one reusable writer", launch)
                if "reviewers" in choices:
                    self.assertIn("keep the coordinator as writer", launch)
                    self.assertIn("only independent bb child reviewers with read-only checkout access", launch)
                if "local" in choices:
                    self.assertIn("Do not start child workers", launch)
                    self.assertNotIn("bb child", launch)
                    self.assertNotIn(post, launch)
                    self.assertIn("first unavoidable review stop", launch)
        self.assertIn(post, launches[()])
        self.assertIn(child, launches[()])
        self.assertIn(reply, launches[("local",)])
        # The documented local-plus-private edit must target text that exists.
        local_private, = launch_parts()["local-private"]
        self.assertIn("Return repairs to the same reviewer", local_private)
        self.assertNotIn("bb reviewer", local_private)

    def test_pr_is_the_review_record(self):
        launch = compose()
        for phrase in ("Keep proposal and Verify reviews private", "PR as the source of truth",
                       "each assigned PR reviewer to post one comment-only GitHub review per round",
                       "new findings inline", "a verdict even when clear", "parent reply with evidence"):
            self.assertIn(phrase, launch)
        workers = REFS / "review.md"
        self.require_rule(workers, "start each round from the live PR", "resolved and outdated",
                          "full paginated conversation")
        self.require_rule(workers, "checkout read-only", "submit one GitHub COMMENT review",
                          "never approve", "in private mode make no external comments")
        self.require_rule(workers, "posts its own review directly", "never silently switch modes")
        self.require_rule(workers, "timeout", "reconcile the paginated PR history", "receipts")
        self.require_rule(REFS / "status.md", "reviewMode", "reviewId", "reviewBodyHash", "privateReason")

    def test_private_recheck_can_recover_after_compaction(self):
        workers = REFS / "review.md"
        self.require_rule(workers, "private mode", "compaction", "authorized replacement",
                          "private tracker", "receipts", "reproductions", "fix SHAs",
                          "no GitHub discussion writes")
        self.require_rule(workers, "in private mode", "prior private findings", "live PR",
                          "missing evidence", "blocked")
        self.require_rule(DELIVER / "assets/state.md", "private recheck", "reproduction",
                          "original receipt", "fix SHA")
        self.require_rule(REFS / "workers.md", "multiple accepted inputs", "manual reconciliation",
                          "never credit")

    def test_final_review_gate(self):
        handoff = REFS / "review.md"
        self.require_rule(handoff, "same reviewer", "never wait for discussion resolution",
                          "whole PR")
        self.require_rule(handoff, "matching publication receipts", "mixed or human",
                          "never by login")
        self.require_rule(REFS / "status.md", "clear final reviewer verdict", "current head", "pre-ready")
        self.require_rule(handoff, "independent of the writer",
                          "implementation verifier", "same settled reviewer")
        self.require_rule(DELIVER / "assets/state.md", "reviewer ID", "per round",
                          "fix SHA", "discussion IDs")

    def test_base_policy_change(self):
        self.require_rule(REFS / "status.md", "base SHA", "merge eligibility",
                          "branch policy", "affected CI", "renew independent review")

    def test_external_store(self):
        self.require_rule(DELIVER / "SKILL.md", "before dispatch", "before writes",
                          "rev-parse --show-toplevel", "store read-only", "explicitly authorized",
                          "one PR", "stop before")
        self.require_rule(DELIVER / "assets/state.md", "checkout", "authority", "covering PR")

    def test_provisioning(self):
        workers = DELIVER / "references/workers.md"
        self.require_rule(workers, "before provisioning", ".worktreeinclude", ".bb-env-setup.sh")
        self.require_rule(workers, 'only a child assigned to provision', '--base-branch "$base_sha"',
                          "stop before provisioning")
        self.require_rule(workers, "coordinator writes", "bb environment create",
                          "before writing", "once")
        self.require_rule(workers, 'every reviewer', 'first child', '--environment "$env_id"',
                          "uncommitted", "manifest", "environment.id")
        self.require_rule(workers, "git rev-parse HEAD", "before edits", "on mismatch, stop")

    def test_review_and_recovery(self):
        skill = DELIVER / "SKILL.md"
        self.require_rule(skill, "Never replay a possibly accepted operation", "repeat an archive")
        self.require_rule(skill, "fresh reviewer", "pinned candidate", "independent review")
        self.require_rule(REFS / "review.md", "reply permission",
                          "uncertain sends", "separate resolution permission")

    def test_draft_and_ready(self):
        handoff = REFS / "status.md"
        self.require_rule(handoff, "draft-only", "do not mark ready")
        self.require_rule(handoff, "readiness authority", "ready_for_review", "after promotion")
        self.require_rule(handoff, "human merge only after all required checks")
        self.require_rule(handoff, "immediately before promotion", "review-text --check",
                          "immediately before handoff")

    def test_review_invitation_precedes_merge(self):
        prompt = compose()
        # The template is the single maintained source. The README points to it.
        readme = (SKILLS.parent / "README.md").read_text()
        self.assertIn("skills/openspec-plan-series/assets/series.md#default-request", readme)
        self.assertNotIn("I request bb child threads", readme)
        for phrase in ("keep it in draft while agents work", "invite me to review immediately",
                       "Return it to draft before renewed work", "merge eligibility separately"):
            self.assertIn(phrase, prompt)
        self.require_rule(PLAN / "SKILL.md", "deferring", "human acceptance", "promotion-only")
        self.require_rule(DELIVER / "SKILL.md", "mark ready", "invite the owner", "stop here")
        handoff = REFS / "status.md"
        self.require_rule(handoff, "reopened discussion", "return to draft", "dispatching repairs")
        self.require_rule(handoff, "read back", "timeout", "never override an owner hold")
        self.require_rule(handoff, "preReviewComplete", "workersSettled", "mergeRequirementsMet")
        self.require_rule(handoff, "expectedChecks", "missing checks", "noChecksReason")
        self.require_rule(handoff, "excludedChecks", "verified reason", "never exclude an applicable check")
        self.require_rule(handoff, "promotionOnly", "only `invite` permits pending checks triggered exclusively by promotion",
                          "no exception permits a failure")
        self.require_rule(DELIVER / "assets/state.md", "status authority", "owner holds", "readback")

    def test_merge_and_advancement(self):
        skill = DELIVER / "SKILL.md"
        self.require_rule(skill, "Never approve, merge, enable auto-merge",
                          "bypass protection or push to the base branch")
        self.require_rule(skill, "required human merge", "post-merge checks passed", "last change")
        handoff = REFS / "monitor.md"
        self.require_rule(handoff, "human merge", "clear verdict", "read-only independent review",
                          "hold the successor or completion")
        self.require_rule(handoff, "landed commit M",
                          "dirty checkout", "clean snapshot", "verdict explicitly on M")
        self.require_rule(handoff, "base checks are pending", "merged SHA", "never rearm a closed PR")
        self.require_rule(handoff, "exact SHA", "re-read checks after arming", "manual checkpoint")

    def test_one_pr_stays_in_delivery(self):
        self.require_rule(PLAN / "SKILL.md", "default to one PR", "combining", "concrete benefit",
                          "tests and documentation")
        self.require_rule(PLAN / "assets/series.md", "additional PR", "combining", "C1")
        self.require_rule(DELIVER / "SKILL.md", "single PR", "final verified human merge",
                          "narrower endpoints", "no authority")

    def test_routine_delivery_and_mandatory_decisions(self):
        procedure = DELIVER / "references/delivery.md"
        self.require_rule(procedure, "standalone", "interactive workflow", "honor its gates")
        self.require_rule(procedure, "in-scope finding", "renewed review", "owner decision")
        self.require_rule(procedure, "every delta", "strict", "once", "never repeat archive")
        self.require_rule(DELIVER / "SKILL.md", "internal corrections", "ordinary sync",
                          "missing authority", "blockers")

    def test_review_loop_and_recovery(self):
        status = REFS / "status.md"
        self.require_rule(status, "failed jobs", "after readiness", "before each push")
        self.require_rule(status, "before announcing readiness", "after arming", "invitation check")
        self.require_rule(status, "review cycle", "kind", "same SHA", "duplicate events")
        handoff = REFS / "monitor.md"
        self.require_rule(handoff, "every nonterminal wake", "fresh generation")
        self.require_rule(handoff, "failed base CI", "duplicate wakes", "completion once")
        self.require_rule(DELIVER / "SKILL.md", "ready for re-review", "message receipt")
