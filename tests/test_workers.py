"""Replay the published assignment table against fake bb records and GitHub state."""
from pathlib import Path
import shlex
import sys
import unittest
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1] / "skills/openspec-deliver-series"
sys.path.insert(0, str(SKILL / "scripts"))
import review
import worker


class Workers(unittest.TestCase):
    settings = dict(parent="owner", project="project", environment="worktree",
                    provider="provider", model="coding", effort="high")

    def record(self, child):
        return dict(thread=dict(id=child, projectId="project", environmentId="worktree",
                                parentThreadId="owner", providerId="provider",
                                parentNotifications="auto", status="idle"),
                    environment=dict(id="worktree"),
                    executionOptions=dict(model="coding", reasoningLevel="high"))

    def test_incorrect_or_missing_assignment(self):
        for section, key in (("thread", "parentThreadId"), ("thread", "id"),
                             ("thread", "projectId"), ("thread", "environmentId"),
                             ("thread", "providerId"), ("environment", "id"),
                             ("executionOptions", "model"), ("executionOptions", "reasoningLevel")):
            data = self.record("child")
            data[section][key] = "other"
            with self.subTest(key=key), patch.object(worker, "bb", return_value=data):
                with self.assertRaises(ValueError):
                    worker.verify("child", **self.settings)
        with patch.object(worker, "bb", side_effect=ValueError("No bb thread")):
            with self.assertRaises(ValueError):
                worker.verify("native-agent", **self.settings)

    def test_default_handoff(self):
        workers = (SKILL / "references/workers.md").read_text()
        spawn = workers.split("```sh\n", 1)[1].split("\n```", 1)[0]
        flags = shlex.split(spawn.replace("\\\n", " "))
        self.assertEqual(flags[:3], ["bb", "thread", "spawn"])
        self.assertIn("--parent-self", flags)
        for option, value in (("--parent-notifications", "auto"), ("--environment", "$env_id"),
                              ("--provider", "$provider"), ("--model", "$model")):
            self.assertEqual(flags[flags.index(option) + 1], value)

        procedure = (SKILL / "references/delivery.md").read_text()
        table = procedure.split("| Phase | Child role | Access |\n")[1].split("\n\n")[0]
        assignments = {}
        events = []
        with patch.object(worker, "bb", side_effect=lambda *args: self.record(args[-1])) as bb:
            for row in table.splitlines()[1:]:
                phase, role, access = (cell.strip() for cell in row.strip("|").split("|"))
                child = assignments.setdefault(role, f"child-{len(assignments)}")
                receipt = worker.verify(child, **self.settings)
                bb.assert_called_with("thread", "show", child)
                events.append((phase, receipt["id"], access))
        self.assertEqual(events, [
            ("Prepare", "child-0", "Write"), ("Challenge", "child-1", "Read"),
            ("Apply", "child-0", "Write"), ("Verify", "child-2", "Read"),
            ("Sync and archive", "child-0", "Write"), ("Review draft", "child-3", "Read"),
            ("Repair PR", "child-0", "Write"), ("Recheck PR", "child-3", "Read")])

        primary = assignments["PR reviewer"]
        live = dict(draft=False, eligibility="clean", conflict=False, review=dict(threads=[], decision=None),
                    candidate="repaired", feedback="addressed", checks="passed")
        evidence = dict(candidate="repaired", round="2", requiredReviewers=[primary],
                        reviewWorkComplete=True, addressedFeedback="addressed", passedChecks="passed",
                        verdicts={primary: dict(candidate="original", round="1", verdict="clear", receipt="old")})
        self.assertTrue(list(review.blockers(live, evidence)))
        evidence["verdicts"][primary].update(candidate="repaired", round="2", receipt="recheck")
        self.assertEqual(list(review.blockers(live, evidence)), [])
