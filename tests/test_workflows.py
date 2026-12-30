"""Offline checks for critical instructions. See workflow-evals.md for agent trials."""
from pathlib import Path
import unittest

SKILLS = Path(__file__).resolve().parents[1] / "skills"
PLAN = SKILLS / "openspec-plan-series"
DELIVER = SKILLS / "openspec-deliver-series"


class WorkflowContracts(unittest.TestCase):
    def require_rule(self, path, *parts):
        # Keep the conditions and their action together. Matching scattered keywords
        # would let unrelated instructions or example prompts satisfy a guard.
        paragraphs = [" ".join(p.split()).casefold() for p in path.read_text().split("\n\n")]
        self.assertTrue(any(all(part.casefold() in p for part in parts) for p in paragraphs),
                        f"{path.relative_to(SKILLS)} lacks a rule covering {parts}")

    def test_planning_only(self):
        skill = PLAN / "SKILL.md"
        self.require_rule(skill, "planning request", "requires a request for delegation",
                          "do not start workers")
        self.require_rule(skill, "creates no OpenSpec changes")
        self.require_rule(PLAN / "assets/series.md", "Observed", "revision", "Pending", "expected result")
        self.require_rule(PLAN / "assets/series.md", "Local", "Do not start child workers")

    def test_handoff_has_independent_review_path(self):
        template = PLAN / "assets/series.md"
        self.require_rule(template, "no execution mode specified", "default review request")
        self.require_rule(template, "Default", "bounded read-only bb child reviewers",
                          "independent plan review", "final review")
        self.require_rule(template, "Local only", "first unavoidable stop")
        self.require_rule(DELIVER / "SKILL.md", "reviewers only", "coordinator writes",
                          "before starting work")

    def test_default_review_permissions_in_launch_block(self):
        # The owner sends just the launch block. Surrounding guidance grants nothing.
        template = (PLAN / "assets/series.md").read_text()
        launch = template.split("> /openspec-deliver-series ", 1)[1].split("\n\n", 1)[0]
        self.assertIn("dedicated independent bb reviewer thread", launch)
        self.assertIn("same reviewer", launch)
        self.assertIn("originating bb reviewers", launch)
        self.assertIn("resolve verified discussions across the PR", launch)
        self.assertIn("human and mixed discussions unless explicitly reserved", launch)
        self.assertIn("zero unresolved discussions", launch)
        self.assertIn("Leave approval and merging to me", launch)

    def test_final_review_gate(self):
        handoff = DELIVER / "references/handoff.md"
        self.require_rule(handoff, "same reviewer", "never wait for discussion resolution",
                          "whole PR")
        self.require_rule(handoff, "matching publication receipts", "mixed or human",
                          "never by login")
        self.require_rule(handoff, "clear final reviewer verdict", "current head", "pre-ready")
        self.require_rule(DELIVER / "references/workers.md", "independent of the writer",
                          "implementation verifier", "same settled reviewer")
        self.require_rule(DELIVER / "assets/state.md", "reviewer ID", "per round",
                          "fix SHA", "discussion IDs")

    def test_base_policy_change(self):
        self.require_rule(DELIVER / "references/handoff.md", "base SHA", "merge eligibility",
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
        self.require_rule(DELIVER / "references/handoff.md", "reply permission",
                          "uncertain sends", "separate resolution permission")

    def test_draft_and_ready(self):
        handoff = DELIVER / "references/handoff.md"
        self.require_rule(handoff, "draft-only", "do not mark ready")
        self.require_rule(handoff, "readiness authority", "ready_for_review", "after promotion")
        self.require_rule(handoff, "human merge only after all required checks")
        self.require_rule(handoff, "immediately before promotion", "review-text --check",
                          "immediately before handoff")

    def test_merge_and_advancement(self):
        skill = DELIVER / "SKILL.md"
        self.require_rule(skill, "Never approve, merge, enable auto-merge",
                          "bypass protection or push to the base branch")
        self.require_rule(skill, "required human merge", "post-merge checks passed", "last change")
        handoff = DELIVER / "references/handoff.md"
        self.require_rule(handoff, "human merge", "clear verdict", "read-only independent review",
                          "hold the successor or completion")
        self.require_rule(DELIVER / "references/workers.md", "landed commit M",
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
        handoff = DELIVER / "references/handoff.md"
        self.require_rule(handoff, "failed jobs", "after readiness", "before each push")
        self.require_rule(handoff, "before announcing readiness", "once per ready head")
        self.require_rule(handoff, "every nonterminal wake", "fresh generation")
        self.require_rule(handoff, "failed base CI", "duplicate wakes", "completion once")
        self.require_rule(DELIVER / "SKILL.md", "ready for re-review", "message receipt")
