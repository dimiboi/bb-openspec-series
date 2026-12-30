"""Offline replay of a multi-reviewer handoff and scoped GitHub mutations."""
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/openspec-deliver-series/scripts"))
import review
import watch


URL = "https://github.com/example/demo/pull/4"
HEAD, BASE = "a"*40, "b"*40


class Review(unittest.TestCase):
    def setUp(self):
        self.pr = dict(html_url=URL, head=dict(sha=HEAD, ref="feature"),
                       base=dict(sha=BASE, ref="main"), title="Review", body=None,
                       state="open", merged=False, auto_merge=None, draft=False, mergeable=True, mergeable_state="clean")
        self.live = dict(url=URL, head=HEAD, baseSha=BASE, branch="feature", base="main",
                         state="open", merged=False, auto=False, draft=False, conflict=False,
                         eligibility="clean", descriptionHash=watch.description_hash(self.pr),
                         review=dict(threads=[], decision=None), ci=[], reviews=[], comments=[],
                         inline=[[i, "now", None, review.digest_body(str(i))] for i in (1, 2)])
        for name, result in (("api", self.pr), ("snapshot", self.live)):
            mocked = patch.object(watch, name, return_value=result)
            mocked.start()
            self.addCleanup(mocked.stop)
        self.live["review"]["threads"] = [["T", False, True]]
        with patch.object(review, "graphql", return_value=self.pages(False)):
            self.snapshot = review.inspect(URL)

    def evidence(self):
        live = review.inspect(URL)
        roster = ["primary", "originator"]
        return dict(requiredReviewers=roster, candidate=live["candidate"], round="R1",
                    reviewMode="private", privateReason="Owner requested private review",
                    verdicts={r: dict(receipt=r+"1", candidate=live["candidate"],
                                      round="R1", verdict="clear") for r in roster},
                    reviewWorkComplete=True, passedChecks=live["checks"],
                    workersSettled=True, preReviewComplete=True, mergeRequirementsMet=True,
                    expectedChecks=[], noChecksReason="No workflows in this fixture",
                    addressedFeedback=live["feedback"])

    def test_matching_ci_digest_alone_never_proves_success(self):
        self.live["review"]["threads"] = []
        for draft in (True, False):
            self.live["draft"] = self.pr["draft"] = draft
            for kind in ("check", "run", "status"):
                for outcome in ("pending", "failure", "cancelled", "unknown", "skipped", "neutral", "success"):
                    with self.subTest(draft=draft, kind=kind, outcome=outcome):
                        self.live["ci"] = [[kind, 1, 2, outcome]]
                        record = dict(self.evidence(), expectedChecks=[[kind, 1, 2]])
                        reasons = list(review.blockers(self.live, record, pre_ready=draft))
                        self.assertEqual(bool(reasons), outcome != "success")

    def test_expected_set_and_exceptions(self):
        self.live["review"]["threads"] = []
        record = self.evidence()
        self.assertEqual(list(review.blockers(self.live, record)), [])
        for change in (dict(expectedChecks=None), dict(noChecksReason="  "),
                       dict(expectedChecks=[["run", 9, 1]])):
            self.assertTrue(list(review.blockers(self.live, dict(record, **change))))
        check = ["check", 7, 1]
        run = ["run", 9, 2]
        self.live["ci"] = [check + ["skipped"], run + ["success"]]
        exception = dict(check=check, outcome="skipped", reason="No matching paths")
        record = dict(self.evidence(), expectedChecks=[check, run], checkExceptions=[exception])
        self.assertEqual(list(review.blockers(self.live, record)), [])
        for change in (dict(expectedChecks=[check]), dict(expectedChecks=[check, ["run", 9, 1]]),
                       dict(expectedChecks=[check, run, run]), dict(checkExceptions=[dict(exception, reason="")]),
                       dict(checkExceptions=[dict(exception, outcome="neutral")])):
            self.assertTrue(list(review.blockers(self.live, dict(record, **change))))
        self.live["ci"][0][-1] = "failure"
        record.update(passedChecks=review.inspect(URL)["checks"],
                      checkExceptions=[dict(exception, outcome="failure")])
        self.assertTrue(list(review.blockers(self.live, record)))

    def test_unrelated_manual_run_requires_a_verified_exclusion(self):
        required, optional = ["run", 9, 1], ["run", 10, 2]
        exclusion = dict(check=optional, outcome="failure", reason="Manual experiment outside PR policy")
        self.live["review"]["threads"] = []
        for gate in (dict(pre_ready=True), dict(invite=True), {}):
            self.live["draft"] = self.pr["draft"] = gate.get("pre_ready", False)
            for outcome in ("success", "failure", "pending", None):
                self.live["ci"] = [optional + ["failure"]]
                if outcome:
                    self.live["ci"].append(required + [outcome])
                record = dict(self.evidence(), expectedChecks=[required], excludedChecks=[exclusion])
                with self.subTest(gate=gate, outcome=outcome):
                    self.assertEqual(bool(list(review.blockers(self.live, record, **gate))),
                                     outcome != "success")
                for invalid in ([], [dict(exclusion, reason=" ")], [dict(exclusion, outcome="success")],
                                [dict(exclusion, check=["run", 10, 1])], [exclusion, exclusion],
                                [exclusion, dict(exclusion, check=required, outcome=outcome)]):
                    self.assertTrue(list(review.blockers(self.live, dict(record, excludedChecks=invalid), **gate)))

    def test_human_invitation_and_merge_gates(self):
        self.live["review"].update(threads=[], decision="REVIEW_REQUIRED")
        self.live["eligibility"] = self.pr["mergeable_state"] = "blocked"
        self.live["ci"] = [["run", 8, 1, "pending"]]
        record = dict(self.evidence(), expectedChecks=[["run", 8, 1]], mergeRequirementsMet=False)
        self.assertTrue(list(review.blockers(self.live, record, invite=True)))
        record["checkExceptions"] = [dict(check=["run", 8, 1], outcome="pending",
                                          promotionOnly=True, reason="Triggered only by ready_for_review")]
        self.assertEqual(list(review.blockers(self.live, record, invite=True)), [])
        self.assertTrue(list(review.blockers(self.live, record)))
        self.live["draft"] = self.pr["draft"] = True
        self.assertTrue(list(review.blockers(self.live, record, pre_ready=True)))
        self.live["draft"] = self.pr["draft"] = False
        self.live["review"]["decision"] = "CHANGES_REQUESTED"
        record.update(addressedFeedback=review.inspect(URL)["feedback"])
        self.assertTrue(list(review.blockers(self.live, record, invite=True)))

    def test_deferred_human_acceptance_only_blocks_merge(self):
        self.live["review"]["threads"] = []
        record = dict(self.evidence(), mergeRequirementsMet=False)
        self.assertTrue(list(review.blockers(self.live, record)))
        self.assertEqual(list(review.blockers(self.live, record, invite=True)), [])
        self.live["draft"] = self.pr["draft"] = True
        self.assertEqual(list(review.blockers(self.live, record, pre_ready=True)), [])
        record["preReviewComplete"] = False
        self.assertTrue(list(review.blockers(self.live, record, pre_ready=True)))

    def test_published_clearance_for_each_reviewer(self):
        self.live["review"]["threads"] = []
        record = self.evidence()
        record.update(reviewMode="pr")
        record.pop("privateReason")
        body = f"Agent review R1 · clear\r\n<!-- bb-candidate: {record['candidate']} -->\r\nChecks passed."
        def published(i, text=body, head=HEAD, state="COMMENTED"):
            return watch.review_row(dict(id=i, body=text, commit_id=head, state=state))

        for i, reviewer in enumerate(record["requiredReviewers"], 1):
            record["verdicts"][reviewer].update(reviewId=i, reviewBodyHash=review.digest_body(body))

        def assess(rows, draft=False):
            self.live["reviews"] = rows
            self.live["draft"] = self.pr["draft"] = draft
            live = review.inspect(URL)
            # Even acknowledging a changed feedback digest cannot restore stale clearance.
            record["addressedFeedback"] = live["feedback"]
            return list(review.blockers(live, record, pre_ready=draft))

        for draft in (True, False):
            self.assertEqual(assess([published(1), published(2)], draft), [])
            for invalid in ([], [published(1)], [published(2, head=BASE)],
                            [published(2, state="DISMISSED")], [published(2, text=body + " edited")]):
                self.assertIn("Missing or stale published clearance: originator",
                              assess([published(1), *invalid], draft))
        for text in (body.replace("clear", "blocked"), body.replace("R1", "R2"),
                     body.replace(record["candidate"], "c" * 64), "Looks fine"):
            record["verdicts"]["originator"]["reviewBodyHash"] = review.digest_body(text)
            self.assertTrue(assess([published(1), published(2, text=text)]))
        record["verdicts"]["originator"].update(reviewId=1, reviewBodyHash=review.digest_body(body))
        self.assertTrue(assess([published(1)]))

    def test_pending_human_review_only_blocks_merge_handoff(self):
        self.live["review"]["threads"] = []
        record = self.evidence()
        body = f"Agent review R1 · clear\n<!-- bb-candidate: {record['candidate']} -->\nChecks passed."
        record.update(reviewMode="pr", requiredReviewers=["primary"])
        record.pop("privateReason")
        record["verdicts"]["primary"].update(reviewId=7, reviewBodyHash=review.digest_body(body))
        self.live["reviews"] = [watch.review_row(dict(id=7, body=body, commit_id=HEAD, state="COMMENTED"))]
        for decision in ("REVIEW_REQUIRED", "CHANGES_REQUESTED", "UNKNOWN"):
            for draft in (True, False):
                with self.subTest(decision=decision, draft=draft):
                    self.live["draft"] = self.pr["draft"] = draft
                    self.live["review"]["decision"] = decision
                    live = review.inspect(URL)
                    record["addressedFeedback"] = live["feedback"]
                    expected = [] if draft and decision == "REVIEW_REQUIRED" else ["Review decision: " + decision]
                    self.assertEqual(list(review.blockers(live, record, pre_ready=draft)), expected)

    def test_private_mode_must_be_explicit(self):
        self.live["review"]["threads"] = []
        record = self.evidence()
        live = review.inspect(URL)
        self.assertEqual(list(review.blockers(live, record)), [])
        self.assertTrue(list(review.blockers(live, record, pre_ready=True)))
        for override in (dict(reviewMode=None), dict(privateReason=" "), dict(reviewMode="pr")):
            self.assertTrue(list(review.blockers(live, dict(record, **override))))

    @patch.object(review, "discussion", return_value=(False, []))
    def test_six_findings_two_reviewers(self, discussion):
        threads = self.live["review"]["threads"] = [[str(i), False, True] for i in range(5)]
        record = self.evidence()
        record["verdicts"].pop("originator")
        reasons = list(review.blockers(review.inspect(URL), record))
        self.assertEqual(len(reasons), 6)
        for t in threads:
            t[1] = True
        record["addressedFeedback"] = review.inspect(URL)["feedback"]
        self.assertEqual(list(review.blockers(review.inspect(URL), record)),
                         ["Missing current clearance: originator"])
        threads.append(["5", False, False])
        self.live["head"] = self.pr["head"]["sha"] = "c"*40
        self.assertIn("Candidate changed", list(review.blockers(review.inspect(URL), record)))
        record = self.evidence()
        self.assertEqual(list(review.blockers(review.inspect(URL), record)), ["Unresolved: 5"])
        threads[-1][1] = True
        record["addressedFeedback"] = review.inspect(URL)["feedback"]
        self.assertEqual(list(review.blockers(review.inspect(URL), record)), [])
        threads[0][1] = False
        self.assertIn("Unresolved: 0", list(review.blockers(review.inspect(URL), record)))

    def test_no_stale_handoff(self):
        self.live["review"]["threads"] = []
        record = self.evidence()
        live = review.inspect(URL)
        for change in (dict(eligibility="blocked"), dict(eligibility=None), dict(draft=True),
                       dict(feedback="edited"), dict(checks="new run"), dict(conflict=None),
                       dict(review=dict(decision="CHANGES_REQUESTED", threads=[]))):
            self.assertTrue(list(review.blockers(dict(live, **change), record)), change)
        for change in (dict(requiredReviewers=[]), dict(round="R2"), dict(reviewWorkComplete=False)):
            self.assertTrue(list(review.blockers(live, dict(record, **change))), change)

    def pages(self, resolved, last="2"):
        def page(i, text):
            comment = dict(databaseId=i, body=text, updatedAt="now")
            return dict(node=dict(id="T", isResolved=resolved,
                                  pullRequest=dict(url=URL, state="OPEN", headRefOid=HEAD, baseRefOid=BASE),
                                  comments=dict(nodes=[comment], pageInfo=dict(hasNextPage=i == 1))))
        return [page(1, "1"), page(2, last)]

    def resolve(self):
        return review.resolve(URL, self.snapshot, "T", 2)

    @patch.object(review, "graphql")
    def test_deleted_intermediate_comment_prevents_resolution(self, gh):
        pages = self.pages(False)
        pages[0]["node"]["comments"]["nodes"].append(
            dict(databaseId=3, body="clarification", updatedAt="now"))
        self.live["inline"].append([3, "now", None, review.digest_body("clarification")])
        gh.return_value = pages
        self.snapshot = review.inspect(URL)
        gh.return_value = self.pages(False)
        with self.assertRaises(ValueError):
            self.resolve()
        self.assertTrue(all(c.args[0] == review.THREAD for c in gh.call_args_list))

    def test_mergeable_changes_during_inspection(self):
        self.live["review"]["threads"] = []
        for mergeable in (None, False):
            with patch.dict(self.pr, mergeable=mergeable), self.assertRaises(ValueError):
                review.inspect(URL)

    @patch.object(review, "graphql")
    def test_timeout_after_resolution_and_duplicate(self, gh):
        gh.side_effect = [self.pages(False), subprocess.TimeoutExpired("gh", 90),
                          self.pages(True), self.pages(True)]
        self.assertEqual(self.resolve(), "verified resolved")
        self.assertEqual(self.resolve(), "already resolved")
        writes = [c.args for c in gh.call_args_list if c.args[0] == review.RESOLVE]
        self.assertEqual(writes, [(review.RESOLVE, "T")])

    @patch.object(review, "graphql")
    def test_racing_edit_or_no_confirmation(self, gh):
        for after in (self.pages(True, "edited"), self.pages(False)):
            gh.side_effect = [self.pages(False), [{}], after]
            with self.assertRaisesRegex(ValueError, "reconcile"):
                self.resolve()

    @patch.object(review, "graphql")
    def test_refuse_unverified_write(self, gh):
        gh.return_value = self.pages(False, "edited")
        with self.assertRaises(ValueError):
            self.resolve()
        gh.return_value = self.pages(False)
        with self.assertRaises(ValueError):
            review.resolve(URL, self.snapshot, "T", 1)
        with self.assertRaises(ValueError):
            review.resolve(URL, self.snapshot, "other", 2)
        for change in (dict(merged=True), dict(body="edited"), dict(state="closed"),
                       dict(head=dict(sha="c"*40, ref="feature"))):
            with patch.dict(self.pr, change), self.assertRaises(ValueError):
                self.resolve()
        self.assertTrue(all(c.args[0] == review.THREAD for c in gh.call_args_list))
