"""Offline GitHub and bb boundaries of a delivery. Never contact either service."""
import hashlib
from itertools import permutations
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch, Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/openspec-deliver-series/scripts"))
import review
import watch


URL = "https://github.com/example/demo/pull/42"
HEAD = "a" * 40
PENDING = ["check", 1, 1, "pending"]
PASSED = ["check", 1, 1, "success"]
FAILED = ["check", 1, 1, "failure"]


class Checks(unittest.TestCase):
    def test_paginated_ci_and_latest_status(self):
        def check(i):
            return dict(id=i, head_sha=HEAD, status="completed", conclusion="success")

        def response(*pages):
            return Mock(stdout=json.dumps(pages))

        pages = [response(dict(check_runs=[check(1)]), dict(check_runs=[check(2)])),
                 response(dict(workflow_runs=[dict(check(3), run_attempt=2)])),
                 response([dict(context="test", id=4, state="pending")],
                          [dict(context="test", id=3, state="failure")])]
        with patch.object(subprocess, "run", side_effect=pages) as run:
            result = watch.ci_snapshot("repos/example/demo", HEAD, "release/next")
        self.assertEqual(result, [PASSED, ["check", 2, 1, "success"],
                                  ["run", 3, 2, "success"], ["status", 4, 1, "pending"]])
        for call in run.call_args_list:
            self.assertIn(HEAD, call.args[0][4])
            self.assertIn("--paginate", call.args[0])
        self.assertIn("filter=latest", run.call_args_list[0].args[0][4])
        self.assertIn("event=push&branch=release%2Fnext", run.call_args_list[1].args[0][4])
        with patch.object(watch, "api", side_effect=[[dict(check(1), head_sha="b"*40)], []]):
            with self.assertRaises(ValueError):
                watch.ci_snapshot("repos/example/demo", HEAD)

    def test_missing_result_is_not_pending_promotion_work(self):
        for status in ("completed", "unexpected"):
            run = dict(head_sha=HEAD, id=1, status=status, conclusion=None)
            with patch.object(watch, "api", side_effect=[[], [run], []]):
                rows = watch.ci_snapshot("repos/example/demo", HEAD)
            self.assertEqual(rows, [["run", 1, 1, "unknown"]])

    def test_last_required_job_wakes_while_optional_sibling_runs(self):
        self.assertIn("com.github.pull_request.check_suite.status.changed.v1", watch.EVENTS.split(","))
        def matrix(outcome):
            check = dict(head_sha=HEAD, id=1, check_suite=dict(id=42),
                         status="completed" if outcome else "in_progress", conclusion=outcome)
            sibling = dict(check, id=3, status="in_progress", conclusion=None)
            run = dict(head_sha=HEAD, id=2, check_suite_id=42, status="in_progress")
            with patch.object(watch, "api", side_effect=[[check, sibling], [run], []]):
                return watch.ci_snapshot("repos/example/demo", HEAD)

        before = dict(url=URL, ci=matrix(None), comments=[])
        pending = dict(before, deadline=watch.time.time()+100)
        with patch.object(watch, "snapshot") as read:
            read.return_value = before
            self.assertFalse(watch.changed(pending))
            read.return_value = dict(before, ci=matrix("success"))
            self.assertTrue(watch.changed(pending))
            self.assertTrue(watch.changed(before))
            policy = dict(expectedChecks=[PASSED[:3]], excludedChecks=[
                dict(check=["check", 3, 1], outcome="pending", reason="Optional benchmark"),
                dict(check=["run", 2, 1], outcome="pending", reason="Only job 1 is required")])
            self.assertEqual(list(review.ci_blockers(matrix("success"), policy, invite=False)), [])
            self.assertTrue(list(review.ci_blockers(matrix(None), policy, invite=False)))
            for rows in (matrix("failure"), matrix("neutral"), matrix("skipped"),
                         [PASSED], [["run", 2, 1, "success"]]):
                read.return_value = dict(before, ci=rows)
                self.assertTrue(watch.changed(pending))
            read.return_value = dict(before, comments=[[9]])
            self.assertTrue(watch.changed(pending))
            read.return_value = dict(before, ci=[])
            self.assertTrue(watch.changed(dict(before, ci=[], deadline=0)))

    def test_standalone_success_while_optional_check_pending(self):
        other = ["check", 2, 1, "pending"]
        before = dict(url=URL, ci=[PENDING, other], deadline=watch.time.time()+100)
        with patch.object(watch, "snapshot", return_value=dict(url=URL, ci=[PASSED, other])):
            self.assertTrue(watch.changed(before))
        with patch.object(watch, "ci_snapshot", return_value=[PASSED, other]):
            self.assertTrue(watch.changed(dict(before, phase="base", head=HEAD, base="main")))

    @patch.object(watch, "review_state", return_value={})
    def test_base_advance_without_conflict(self, review):
        def read(base_sha, eligibility):
            pr = dict(html_url=URL, head=dict(sha=HEAD, ref="feature"),
                      base=dict(ref="main", sha=base_sha), mergeable_state=eligibility,
                      state="open", merged=False, draft=False, auto_merge=None, mergeable=True, title="Example", body=None)
            return [pr, [], [], [], [], [], []]
        with patch.object(watch, "api", side_effect=read("b"*40, "clean")):
            before = watch.snapshot(URL)
        for sha, state, expected in (("b", "clean", False), ("c", "clean", True),
                                     ("b", "behind", True), ("c", "behind", True)):
            with self.subTest(sha=sha, state=state), patch.object(
                    watch, "api", side_effect=read(sha*40, state)):
                self.assertEqual(watch.changed(before), expected)

    @patch.object(watch, "review_state", return_value={})
    def test_draft_review_changes_on_same_head(self, review):
        pr = dict(html_url=URL, head=dict(sha=HEAD, ref="feature"),
                  base=dict(ref="main", sha="d"*40), state="open", merged=False,
                  draft=True, auto_merge=None, mergeable=True, title="Private title", body=None)
        finding = dict(id=1, body="Review finding", user=dict(login="shared"))
        reply = dict(finding, id=2, in_reply_to_id=1)

        def responses(comments, **changes):
            return [dict(pr, **changes), [], [], [], [], comments, []]

        with patch.object(watch, "api", side_effect=responses([finding])):
            before = watch.snapshot(URL)
        self.assertEqual(before["descriptionHash"],
                         hashlib.sha256(b'["Private title", null]').hexdigest())
        self.assertNotIn("Private title", json.dumps(before))
        before["deadline"] = watch.time.time() + 100
        for comments, changes in (([finding], {}), ([finding, reply], {}),
                                  ([finding], {"title": "Changed"}),
                                  ([finding], {"body": "Changed scope"})):
            with self.subTest(changes=changes, count=len(comments)), patch.object(
                    watch, "api", side_effect=responses(comments, **changes)):
                self.assertEqual(watch.changed(before), bool(changes) or len(comments) > 1)

    def test_review_text_gate(self):
        def run(pr, *args):
            return subprocess.run([sys.executable, watch.__file__, "review-text", *args],
                                  input=json.dumps(pr), capture_output=True, text=True)

        original = dict(title="Café", body=None)
        edited = dict(original, body="Changed scope\n")
        expected = run(original).stdout.strip()
        temporary = run(edited).stdout.strip()
        self.assertEqual(expected, hashlib.sha256(b'["Caf\\u00e9", null]').hexdigest())
        self.assertRegex(temporary, r"^[a-f0-9]{64}$")
        # A/B/A: reviewer read a temporary edit. A/A/B: edit after clearance.
        for reviewed, live in ((temporary, original), (expected, edited), ("", original)):
            with self.subTest(reviewed=reviewed, live=live):
                result = run(live, "--check", expected, reviewed)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("Fresh review required", result.stderr)
                self.assertNotIn("Changed scope", result.stderr)
        self.assertNotEqual(run(dict(title="Café"), "--check", expected, expected).returncode, 0)
        # Manual text checks must also work without the POSIX monitor lock.
        control = subprocess.run(
            [sys.executable, "-c", "import runpy, sys; sys.modules['fcntl'] = None; "
             "sys.argv.pop(0); runpy.run_path(sys.argv[0], run_name='__main__')",
             watch.__file__, "review-text", "--check", expected, expected],
            input=json.dumps(original), capture_output=True, text=True)
        self.assertEqual(control.returncode, 0, control.stderr)
        self.assertEqual(control.stdout.strip(), expected)

    def test_thread_resolution_without_comment(self):
        def page(i, resolved):
            node = dict(id=i, isResolved=resolved, isOutdated=False)
            pr = dict(reviewDecision=None, reviewThreads=dict(nodes=[node]))
            return dict(data=dict(repository=dict(pullRequest=pr)))
        with patch.object(subprocess, "run") as run:
            run.return_value.stdout = json.dumps([page(1, False), page(2, False)])
            before = watch.review_state("repos/example/demo", "42")
            run.return_value.stdout = json.dumps([page(1, False), page(2, True)])
            after = watch.review_state("repos/example/demo", "42")
            self.assertNotEqual(before, after)
            self.assertEqual(len(after["threads"]), 2)
            self.assertIn("--paginate", run.call_args.args[0])

    @patch.object(watch, "review_state", return_value={})
    def test_comment_edit_with_unchanged_metadata(self, review):
        pr = dict(html_url=URL, head=dict(sha=HEAD, ref="feature"), base=dict(ref="main", sha="d"*40),
                  state="open", merged=False, draft=False, auto_merge=None, mergeable=True, title="Example", body=None)
        for index in (1, 2):
            def capture(body):
                pages = [[], [], []]
                pages[index] = [dict(id=100, body=body)]
                with patch.object(watch, "api", side_effect=[pr, [], [], [], *pages]):
                    return watch.snapshot(URL)
            before = capture("original text")
            self.assertNotIn("original text", json.dumps(before))
            self.assertNotEqual(before, capture("edited text"))


class Handoff(unittest.TestCase):
    def test_last_prerequisite_then_lost_promotion_response(self):
        # Replay the parent with a fake remote. Each wake gets a fresh inspection
        # and a persisted notification receipt, even after losing the write response.
        for order in permutations(("ci", "review", "resolution")):
            live = dict(draft=True, candidate="A", head=HEAD, conflict=False, eligibility="clean",
                        review=dict(decision=None, threads=[["T", False, True]]),
                        ci=[PENDING], feedback="assessed", reviews=[])
            record = dict(candidate="A", reviewMode="private", privateReason="Owner limit",
                          requiredReviewers=["R"], round="1", verdicts={}, reviewWorkComplete=True,
                          expectedChecks=[PASSED[:3]], workersSettled=True, preReviewComplete=True,
                          addressedFeedback="assessed", mergeRequirementsMet=False)
            actions, receipts = [], set()

            def wake():
                live["checks"] = record["passedChecks"] = review.digest(live["ci"])
                if live["draft"]:
                    if not list(review.blockers(live, record, pre_ready=True)):
                        actions.append("promote")
                        live["draft"] = False
                        # The response was lost. Observe the actual promotion-only run next.
                        live["ci"] = [PASSED, ["run", 2, 1, "pending"]]
                    return
                if list(review.blockers(live, record, invite=True)):
                    return
                key = (live["candidate"], "cycle1", "invite")
                if key not in receipts:
                    actions.append("invite")
                    receipts.add(key)

            for event in order:
                self.assertEqual(actions, [])
                if event == "ci":
                    live["ci"] = [PASSED]
                elif event == "review":
                    record["verdicts"]["R"] = dict(candidate="A", round="1", verdict="clear", receipt="1")
                else:
                    live["review"]["threads"][0][1] = True
                wake()
            self.assertEqual(actions, ["promote"])
            wake()  # New run is still unassessed.
            self.assertEqual(actions, ["promote"])
            record.update(expectedChecks=[PASSED[:3], ["run", 2, 1]],
                          checkExceptions=[dict(check=["run", 2, 1], outcome="pending",
                                                promotionOnly=True, reason="On ready_for_review")])
            wake()
            wake()
            self.assertEqual(actions, ["promote", "invite"])
            self.assertTrue(list(review.blockers(live, record)))
            record.update(checkExceptions=[], mergeRequirementsMet=True)
            for outcome in ("failure", "success"):
                live["ci"][1][-1] = outcome
                wake()
                self.assertEqual(bool(list(review.blockers(live, record))), outcome == "failure")
                self.assertEqual(actions, ["promote", "invite"])


@patch.dict(os.environ, BB_THREAD_ID="owner", BB_PROJECT_ID="project")
class Continuation(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)
        self.messages = {}
        self.releases = []
        self.renewals = []
        self.due = 1

    def queue(self, cmd, **kwargs):
        self.assertEqual(cmd[:2], ["bb", "thread"])
        if cmd[2] == "tell":
            self.assertIn("--send-at", cmd)
            self.assertEqual(cmd[3], "owner")
            key = str(len(self.messages))
            self.messages[key] = cmd[-1]
            return Mock(stdout=json.dumps(dict(delivery="queued", queuedMessage=dict(id=key, sendAt=1))))
        if cmd[2:4] == ["queue", "list"]:
            return Mock(stdout=json.dumps([
                dict(id=k, threadId="owner", sendAt=self.due, content=[dict(type="text", text=v, mentions=[])])
                for k, v in self.messages.items()]))
        self.assertEqual(cmd[2:5], ["queue", "update", "owner"])
        self.assertIn(cmd[5], self.messages)
        if "--clear-send-at" in cmd:
            self.releases.append(cmd[-1])
        else:
            self.assertIn("--send-at", cmd)
            self.renewals.append(cmd[5])
            self.due += 1
            return Mock(stdout=json.dumps(dict(id=cmd[5], threadId="owner", sendAt=self.due)))
        return Mock(stdout="{}")

    def arm(self, record):
        path = self.directory / (record["generation"] + ".json")
        path.write_text(json.dumps(record))
        watch.watch(path, "owner", "project", recover=True)
        return json.loads(path.with_suffix(".status.json").read_text())

    def test_two_pr_wakes_through_final_base(self):
        # Drive the actual capture, reconciliation, lock and queue code through
        # successive generations. The model's decisions are a separate evaluation.
        def pr(url, sha, ci, **overrides):
            return dict(dict(url=url, head=sha, base="main", state="open", merged=False,
                             auto=False, conflict=False, ci=ci, inline=[]), **overrides)

        def wait_pr(before, after):
            with patch.object(watch, "snapshot", side_effect=[before, after]):
                record = watch.capture(before["url"], before["head"], "main", pending=PENDING in before["ci"])
                self.assertEqual(self.arm(record)["state"], "sent")

        def on_attach(baseline, mark):
            self.assertTrue(watch.changed(baseline))
            return "changed"

        with patch.object(subprocess, "run", side_effect=self.queue), \
                patch.object(watch, "listen", wraps=watch.listen) as listen:
            for i, url in enumerate([URL, URL[:-2]+"43"]):
                listen.side_effect = on_attach
                ready = pr(url, "c"*40, [PASSED])
                if i == 0:
                    wait_pr(pr(url, HEAD, [PENDING]), pr(url, HEAD, [FAILED]))
                    fixed = pr(url, "b"*40, [PASSED])
                    wait_pr(fixed, dict(fixed, inline=[[8]]))
                wait_pr(pr(url, ready["head"], [PENDING]), ready)
                wait_pr(ready, dict(ready, merged=True, state="closed"))
                listen.side_effect = None
                landed = ("d" if i == 0 else "e")*40
                with patch.object(watch, "ci_snapshot", side_effect=[[PENDING], [PASSED]]) as ci:
                    record = watch.capture(url, landed, "main", base_ci=True)
                    self.arm(record)
                    self.assertEqual(ci.call_args.args, ("repos/example/demo", landed, "main"))
                    self.assertIn(landed, self.releases[-1])
                    with self.assertRaises(ValueError):
                        self.arm(record)
        self.assertEqual(len(self.messages), 8)
        self.assertEqual(len(set(self.releases)), 8)
        self.assertTrue(all("changed" in m for m in self.releases))

    def test_renew_then_process_loss_leaves_one_scheduled_wake(self):
        def crash(baseline, mark):
            mark("watching")
            raise SystemExit()

        with patch.object(subprocess, "run", side_effect=self.queue), \
                patch.object(watch, "listen", side_effect=crash), \
                patch.object(watch.time, "monotonic", side_effect=[0, 301, 302]):
            with self.assertRaises(SystemExit):
                self.arm(dict(thread="owner", project="project", generation="lost",
                              baseline=dict(url=URL, head=HEAD)))
        state = json.loads((self.directory / "lost.status.json").read_text())
        self.assertEqual(self.renewals, [state["queueId"]])
        self.assertIn("lost recovery due", self.messages[state["queueId"]])
        self.assertFalse(self.releases)

    def test_schedule_edit_before_renewal_or_release(self):
        for renew in (True, False):
            def edit(baseline, mark):
                self.due = 99
                if renew:
                    mark("watching")
                return "changed"
            with self.subTest(renew=renew), patch.object(subprocess, "run", side_effect=self.queue), \
                    patch.object(watch, "listen", side_effect=edit), \
                    patch.object(watch.time, "monotonic", side_effect=[0, 301, 302]):
                with self.assertRaisesRegex(ValueError, "Recovery row changed"):
                    self.arm(dict(thread="owner", project="project", generation=str(renew),
                                  baseline=dict(url=URL, head=HEAD)))
                self.assertFalse(self.renewals)
                self.assertFalse(self.releases)

    def test_uncertain_renewal_does_not_attempt_release(self):
        def renew(baseline, mark):
            mark("watching")

        def timeout(cmd, **kwargs):
            if "--send-at" in cmd and cmd[2] == "queue":
                raise subprocess.TimeoutExpired(cmd, 45)
            return self.queue(cmd, **kwargs)

        with patch.object(subprocess, "run", side_effect=timeout), \
                patch.object(watch, "listen", side_effect=renew), \
                patch.object(watch.time, "monotonic", side_effect=[0, 301]):
            with self.assertRaises(subprocess.TimeoutExpired):
                self.arm(dict(thread="owner", project="project", generation="timeout",
                              baseline=dict(url=URL, head=HEAD)))
        self.assertFalse(self.releases)
        state = json.loads((self.directory / "timeout.status.json").read_text())
        self.assertEqual(state["state"], "renewal uncertain")

    def test_release_uses_renewed_schedule(self):
        def healthy(baseline, mark):
            mark("watching")
            return "changed"
        with patch.object(subprocess, "run", side_effect=self.queue), \
                patch.object(watch, "listen", side_effect=healthy), \
                patch.object(watch.time, "monotonic", side_effect=[0, 301, 302]):
            state = self.arm(dict(thread="owner", project="project", generation="renew",
                                  baseline=dict(url=URL, head=HEAD)))
        self.assertEqual(state["sendAt"], 2)
        self.assertEqual(len(self.releases), 1)

    def test_personal_edit_is_preserved(self):
        def edit(*args):
            self.messages["0"] = "New owner message"
            return "changed"
        with patch.object(subprocess, "run", side_effect=self.queue), \
                patch.object(watch, "listen", side_effect=edit):
            with self.assertRaisesRegex(ValueError, "Recovery row changed"):
                self.arm(dict(thread="owner", project="project", generation="edit",
                              baseline=dict(url=URL, head=HEAD)))
        self.assertFalse(self.releases)

    def test_uncertain_schedule_or_release_never_resends(self):
        for stage in ("schedule", "delivery"):
            def timeout(cmd, **kwargs):
                result = self.queue(cmd, **kwargs)
                if stage == "schedule" or cmd[3] == "update":
                    raise subprocess.TimeoutExpired(cmd, 45)
                return result
            with patch.object(subprocess, "run", side_effect=timeout), \
                    patch.object(watch, "listen", return_value="changed"):
                with self.assertRaises(subprocess.TimeoutExpired):
                    self.arm(dict(thread="owner", project="project", generation=stage,
                                  baseline=dict(url=URL, head=HEAD)))
            state = json.loads((self.directory / (stage+".status.json")).read_text())
            self.assertEqual(state["state"], stage+" uncertain")
        self.assertEqual(len(self.messages), 2)
        self.assertEqual(len(self.releases), 1)
