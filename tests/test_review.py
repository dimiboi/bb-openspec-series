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
                    verdicts={r: dict(receipt=r+"1", candidate=live["candidate"],
                                      round="R1", verdict="clear") for r in roster},
                    reviewWorkComplete=True, passedChecks=live["checks"],
                    addressedFeedback=live["feedback"])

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
