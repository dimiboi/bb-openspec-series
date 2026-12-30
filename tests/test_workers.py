"""Replay the published assignment table against fake bb records and GitHub state."""
from pathlib import Path
import re
import shlex
import sys
import unittest
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1] / "skills/openspec-deliver-series"
sys.path.insert(0, str(SKILL / "scripts"))
import review
import worker
import watch


def command(markdown, *prefix):
    blocks = re.findall(r"^```sh\n(.*?)^```", markdown, re.M | re.S)
    commands = [shlex.split(block.replace("\\\n", " ")) for block in blocks]
    match, = [args for args in commands if args[:len(prefix)] == list(prefix)]
    return match


class Workers(unittest.TestCase):
    settings = dict(parent="owner", project="project", environment="worktree",
                    provider="provider", model="coding", effort="high", permission="auto")

    def record(self, child):
        return dict(thread=dict(id=child, projectId="project", environmentId="worktree",
                                parentThreadId="owner", providerId="provider",
                                parentNotifications="auto", status="idle"),
                    environment=dict(id="worktree"),
                    executionOptions=dict(model="coding", reasoningLevel="high", permissionMode="auto"))

    def test_incorrect_or_missing_assignment(self):
        for section, key in (("thread", "parentThreadId"), ("thread", "id"),
                             ("thread", "projectId"), ("thread", "environmentId"),
                             ("thread", "providerId"), ("environment", "id"),
                             ("executionOptions", "permissionMode"),
                             ("executionOptions", "model"), ("executionOptions", "reasoningLevel")):
            data = self.record("child")
            data[section][key] = "other"
            with self.subTest(key=key), patch.object(worker, "bb", return_value=data):
                with self.assertRaises(ValueError):
                    worker.verify("child", **self.settings)
        with patch.object(worker, "bb", side_effect=ValueError("No bb thread")):
            with self.assertRaises(ValueError):
                worker.verify("native-agent", **self.settings)

    def test_result_settings_come_from_the_assigned_turn(self):
        data = self.record("child")
        execution = data["executionOptions"].copy()
        events = [
            ("client/turn/requested", dict(requestId="request", execution=execution)),
            ("turn/started", {}),
            ("turn/input/accepted", dict(clientRequestId="request")),
            ("item/completed", dict(item=dict(type="agentMessage", text="clear"))),
            ("turn/completed", dict(status="completed")),
        ]
        rows = [dict(threadId="child", seq=i, type=kind, scope=dict(turnId="turn"), data=body)
                for i, (kind, body) in enumerate(events, 1)]

        def fake(*args):
            if args == ("thread", "show", "child"):
                return data
            self.assertEqual(args[:4], ("thread", "log", "child", "--after-seq"))
            return [row for row in rows if row["seq"] > int(args[4])][:int(args[6])]

        def verify():
            return worker.verify("child", turn=(1, 3, 4, 5), **self.settings)

        with patch.object(worker, "bb", side_effect=fake):
            self.assertEqual(verify()["turnId"], "turn")
            for key, value in (("permissionMode", "full"), ("model", "premium"), ("reasoningLevel", "low")):
                with self.subTest(key=key), patch.dict(execution, {key: value}):
                    self.assertTrue(worker.verify("child", **self.settings)["nextTurn"])
                    with self.assertRaises(ValueError):
                        verify()
            with patch.dict(data["executionOptions"], model="different-next-model"):
                self.assertEqual(verify()["model"], "coding")
            for target, override in ((rows[2]["data"], dict(clientRequestId="another")),
                                     (rows[3]["scope"], dict(turnId="another")),
                                     (rows[4]["data"], dict(status="failed"))):
                with patch.dict(target, override), self.assertRaises(ValueError):
                    verify()

    def test_steered_turn_requires_reconciliation_for_both_requests(self):
        def row(seq, kind, **data):
            return dict(seq=seq, type=kind, threadId="child", scope=dict(turnId="t"), data=data)

        execution = self.record("child")["executionOptions"]
        events = [
            row(1, "client/turn/requested", requestId="A", execution=execution),
            row(2, "turn/started"),
            row(3, "turn/input/accepted", clientRequestId="A"),
            row(4, "client/turn/requested", requestId="B", execution=execution),
            row(5, "turn/input/accepted", clientRequestId="B"),
            row(6, "item/completed", item=dict(type="agentMessage", text="B complete")),
            row(7, "turn/completed", status="completed"),
        ]

        def fake(*args):
            if args[1] == "show":
                return self.record("child")
            # Exercise page boundaries even on short turns.
            return [e for e in events if e["seq"] > int(args[4])][:min(2, int(args[6]))]

        with patch.object(worker, "bb", side_effect=fake):
            for turn in ((1, 3, 6, 7), (4, 5, 6, 7)):
                with self.subTest(turn=turn), self.assertRaisesRegex(ValueError, "reconcile"):
                    worker.verify("child", turn=turn, **self.settings)
            # Even a late steer after the final message makes credit ambiguous.
            events[4], events[5] = dict(events[5], seq=5), dict(events[4], seq=6)
            with self.assertRaisesRegex(ValueError, "reconcile"):
                worker.verify("child", turn=(1, 3, 5, 7), **self.settings)
            del events[5], events[3]
            self.assertEqual(worker.verify("child", turn=(1, 3, 5, 7), **self.settings)["requestId"], "A")

    def test_progress_cannot_stand_in_for_final_reply(self):
        def row(seq, kind, **data):
            return dict(seq=seq, type=kind, threadId="child", scope=dict(turnId="t"), data=data)

        events = [
            row(1, "client/turn/requested", requestId="r", execution=self.record("child")["executionOptions"]),
            row(2, "turn/started"),
            row(3, "turn/input/accepted", clientRequestId="r"),
            row(4, "item/completed", item=dict(type="agentMessage", text="Checking")),
            *[row(i, "item/started") for i in range(5, 55)],
            row(55, "item/completed", item=dict(type="agentMessage", text="Changes requested")),
            row(56, "thread/tokenUsage/updated"),
            row(57, "turn/completed", status="completed"),
        ]

        def fake(*args):
            if args[1] == "show":
                return self.record("child")
            start, limit = int(args[4]), int(args[6])
            return [e for e in events if e["seq"] > start][:limit]

        with patch.object(worker, "bb", side_effect=fake):
            with self.assertRaisesRegex(ValueError, "not the final"):
                worker.verify("child", turn=(1, 3, 4, 57), **self.settings)
            receipt = worker.verify("child", turn=(1, 3, 55, 57), **self.settings)
            self.assertEqual(receipt["resultSeq"], 55)
            del events[55]  # Compacted metadata can leave sequence gaps.
            self.assertEqual(worker.verify("child", turn=(1, 3, 55, 57), **self.settings), receipt)
            del events[-1]
            with self.assertRaises(ValueError):
                worker.verify("child", turn=(1, 3, 55, 57), **self.settings)

    def test_default_handoff(self):
        workers = (SKILL / "references/workers.md").read_text()
        flags = command(workers, "bb", "thread", "spawn")
        self.assertIn("--parent-self", flags)
        for option, value in (("--parent-notifications", "auto"), ("--environment", "$env_id"),
                              ("--provider", "$provider"), ("--model", "$model"),
                              ("--permission-mode", "$permission"), ("--prompt-file", "$setup")):
            self.assertEqual(flags[flags.index(option) + 1], value)

        followup = command(workers, "bb", "thread", "tell")
        self.assertEqual(followup[3], "$child")
        for option, value in (("--mode", "queue"), ("--message-file", "$brief"),
                              ("--permission-mode", "$permission"), ("--model", "$model")):
            self.assertEqual(followup[followup.index(option) + 1], value)
        self.assertEqual(command("```sh\necho example\n```\n" + workers, "bb", "thread", "tell"),
                         followup)

        procedure = (SKILL / "references/delivery.md").read_text()
        # Identify the role matrix by its first assignment, independent of caption or layout.
        table, = [block for block in re.findall(r"(?:^\|.*\|[ \t]*$\n?)+", procedure, re.M)
                  if re.search(r"^\|\s*Prepare\s*\|", block, re.M)]
        assignments = {}
        events = []
        with patch.object(worker, "bb", side_effect=lambda *args: self.record(args[-1])) as bb:
            for row in table.splitlines()[2:]:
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
                    head="a"*40, reviews=[], ci=[], candidate="b"*64, feedback="addressed", checks="passed")
        evidence = dict(candidate=live["candidate"], reviewMode="pr", round="2", requiredReviewers=[primary],
                        workersSettled=True, preReviewComplete=True, mergeRequirementsMet=True,
                        expectedChecks=[], noChecksReason="No CI on this repo",
                        reviewWorkComplete=True, addressedFeedback="addressed", passedChecks="passed",
                        verdicts={primary: dict(candidate="original", round="1", verdict="clear", receipt="old")})
        self.assertTrue(list(review.blockers(live, evidence)))
        evidence["verdicts"][primary].update(candidate=live["candidate"], round="2", receipt="recheck")
        self.assertTrue(list(review.blockers(live, evidence)))
        body = f"Agent review 2 · clear\n<!-- bb-candidate: {live['candidate']} -->\nRepair verified."
        live["reviews"] = [watch.review_row(dict(id=9, commit_id=live["head"], state="COMMENTED", body=body))]
        evidence["verdicts"][primary].update(reviewId=9, reviewBodyHash=review.digest_body(body))
        self.assertEqual(list(review.blockers(live, evidence)), [])

        live["draft"] = True
        for flag in ("workersSettled", "preReviewComplete"):
            for value in (False, None, "true"):
                with self.subTest(flag=flag, value=value):
                    unsettled = dict(evidence, **{flag: value})
                    self.assertTrue(list(review.blockers(live, unsettled, pre_ready=True)))
        self.assertEqual(list(review.blockers(live, evidence, pre_ready=True)), [])
