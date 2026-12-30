import fcntl
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1] / "skills"
sys.path.insert(0, str(ROOT / "openspec-deliver-series/scripts"))
import roles
import watch


def check_link(test, source, link):
    filename, _, anchor = link.partition("#")
    dest = (source.parent / filename).resolve() if filename else source
    test.assertTrue(dest.is_file(), (source, link))
    if source.is_relative_to(ROOT):
        test.assertTrue(dest.is_relative_to(ROOT / source.relative_to(ROOT).parts[0]), link)
    if anchor:
        headings = re.findall(r"^#+ (.+)$", dest.read_text(), re.M)
        slugs = [re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-") for h in headings]
        test.assertEqual(slugs.count(anchor), 1, (source, link))


class Package(unittest.TestCase):
    def test_bb_install_layout(self):
        repo = ROOT.parent
        manifest = json.loads((repo / "package.json").read_text())["bb"]
        self.assertEqual(manifest["skills"], ["skills"])
        self.assertTrue((repo / manifest["server"]).is_file())
        self.assertEqual((repo / ".bb/skills").resolve(), ROOT)
        self.assertEqual({p.parent.name for p in ROOT.glob("*/SKILL.md")},
                         {"openspec-plan-series", "openspec-deliver-series"})
        for path in ROOT.rglob("*"):
            self.assertFalse(path.is_symlink(), path)
        for link in re.findall(r"\]\(([^)]+)\)", (repo / "README.md").read_text()):
            if not link.startswith(("https://", "#")):
                check_link(self, repo / "README.md", link)

    def test_worker_verification_without_role_suggestions(self):
        scripts = ROOT / "openspec-deliver-series/scripts"
        with tempfile.TemporaryDirectory() as folder:
            for path in scripts.glob("*.py"):
                if path.name != "roles.py":
                    shutil.copy(path, folder)
            subprocess.run([sys.executable, "-B", "-E", "-S", "worker.py", "--help"],
                           cwd=folder, check=True, stdout=subprocess.DEVNULL)

    def test_contract(self):
        for name in ("openspec-plan-series", "openspec-deliver-series"):
            d = ROOT / name
            front = (d / "SKILL.md").read_text().split("---\n")[1]
            # The shipped metadata uses simple one-line values and JSON strings.
            fields = dict(line.split(": ", 1) for line in front.splitlines() if line.strip())
            self.assertEqual(fields["license"], "MIT")
            self.assertEqual(fields["name"], name)
            self.assertTrue(0 < len(json.loads(fields["description"]).strip()) <= 1024)
            for path in d.rglob("*"):
                if not path.is_file() or "__pycache__" in path.parts:
                    continue
                text = path.read_text()
                self.assertNotRegex(text, r"gpt-\d|claude-(opus|sonnet)|thr_\w{10}")
                for target in re.findall(r"\]\(([^)]+)\)", text):
                    check_link(self, path, target)


class Models(unittest.TestCase):
    pool = [{"id": "big", "description": "Most capable for complex work", "isDefault": True},
            {"id": "dev", "description": "Fast model for coding",
             "supportedReasoningEfforts": [{"reasoningEffort": "high"}]},
            {"id": "old", "description": "Legacy efficient coding model"}]

    def test_roles(self):
        quick = {"id": "chat", "description": "Fastest for quick answers"}
        self.assertEqual(roles.recommend([quick, {"id": "code", "description": "Coding"}],
                                         "routine")["model"], "code")
        self.assertEqual(roles.recommend(self.pool, "routine")["model"], "dev")
        self.assertNotIn("reasoningLevel", roles.recommend(self.pool, "routine"))
        self.assertEqual(roles.recommend(self.pool, "technical")["reasoningLevel"], "high")
        self.assertEqual(roles.recommend(self.pool, "escalation")["model"], "big")

    def test_catalog_advice_follows_provider_and_capabilities(self):
        for provider in ("codex", "claude"):
            with self.subTest(provider=provider):
                info = {"thread": {"providerId": provider}}
                catalog = [dict(m, id=provider + "-" + m["id"]) for m in self.pool]
                catalog.append({"id": "chat", "description": "Fast for quick answers"})
                with patch.object(roles, "bb", side_effect=[
                        info, [{"id": provider, "available": True}], catalog, {"globalLimit": 2}]):
                    result = roles.discover("target")
                self.assertEqual(result["provider"], provider)
                self.assertEqual(result["roles"]["technical"]["model"], provider + "-dev")
                self.assertEqual(result["roles"]["escalation"]["model"], provider + "-big")
                self.assertNotIn("pricing", result)

    def test_price_language_does_not_establish_capability(self):
        for description in ("Cheap and affordable", "Cost-efficient pricing", "Cost efficient"):
            with self.subTest(description=description):
                priced = {"id": "other", "description": description}
                self.assertIn("decision", roles.recommend([priced], "routine"))
                catalog = [priced, {"id": "dev", "description": "Coding"}]
                self.assertEqual(roles.recommend(catalog, "routine")["model"], "dev")

    def test_discovery_uses_the_worker_directory_even_on_the_same_host(self):
        info = {"thread": {"providerId": "only"},
                "environment": {"id": "parent", "hostId": "shared"}}

        def catalog(*args):
            if args[:2] == ("thread", "show"):
                return info
            if args[:2] == ("provider", "list"):
                return [{"id": "only", "available": True}]
            if args[:2] == ("provider", "models"):
                env = args[args.index("--environment") + 1]
                return {"parent": self.pool, "worker": [dict(self.pool[1], supportedReasoningEfforts=[])],
                        "other": [self.pool[0]]}[env]
            self.assertEqual(args, ("concurrency-limit", "status"))
            return {"globalLimit": 2}

        with patch.object(roles, "bb", side_effect=catalog):
            self.assertEqual(roles.discover("parent", pin="dev")["roles"]["technical"]["reasoningLevel"], "high")
            self.assertNotIn("reasoningLevel", roles.discover("worker", pin="dev")["roles"]["technical"])
            with self.assertRaisesRegex(ValueError, "Selected model unavailable"):
                roles.discover("other", pin="dev")

    def test_sparse(self):
        self.assertIn("decision", roles.recommend([{"id": "a"}], "routine"))
        self.assertEqual(roles.recommend([{"id": "b", "isDefault": True}], "technical")["model"], "b")
        with self.assertRaises(ValueError):
            roles.recommend([], "routine")

    def test_pin(self):
        with self.assertRaises(ValueError):
            roles.recommend(self.pool, "technical", "gone")
        self.assertEqual(roles.recommend(self.pool, "technical", "old")["model"], "old")
        unknown = dict(self.pool[1], reasoningDiscovery="unknown")
        self.assertNotIn("reasoningLevel", roles.recommend([unknown], "technical"))

    def test_one_provider(self):
        info = {"thread": {"providerId": "only"}, "executionOptions": {"model": "big"}}
        with patch.object(roles, "bb", side_effect=[info, [{"id": "only", "available": True}],
                                                  self.pool, {"globalLimit": 0}]) as cmd:
            out = roles.discover("target")
            self.assertEqual(out["provider"], "only")
            self.assertEqual(out["limits"]["globalLimit"], 0)
            self.assertEqual(cmd.call_args_list[2].args, ("provider", "models", "only", "--environment", "target"))
        with patch.object(roles, "bb", side_effect=[info, [{"id": "only", "available": False}]]):
            with self.assertRaises(ValueError):
                roles.discover("target")

    def test_discovery_omits_private_inventory(self):
        info = {"thread": {"providerId": "only"},
                "environment": {"id": "private-env", "hostId": "private-host"}}
        limits = {"globalLimit": 4, "hosts": [{"id": "private-host", "name": "private-name",
                                              "effectiveLimit": 2}]}
        catalog = [{"id": "selected", "description": "Fast coding for private-team"}]
        providers = [{"id": name, "available": True} for name in ("only", "private-provider")]
        with patch.object(roles, "bb", side_effect=[info, providers, catalog, limits]):
            out = roles.discover("private-env")
        self.assertNotIn("private-", json.dumps(out))
        self.assertEqual(out["limits"], {"globalLimit": 4, "hostLimit": 2})


class Monitor(unittest.TestCase):
    url = "https://github.com/example/demo/pull/42"
    head = "b" * 40
    baseline = dict(url=url, head=head, base="trunk", state="open", auto=False, conflict=False, merged=False)

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "attempt.json"
        self.path.write_text(json.dumps(dict(thread="owner", project="project", generation="first", baseline=self.baseline)))
        self.status = self.path.with_suffix(".status.json")

    def run_watch(self):
        watch.watch(self.path, "owner", "project")

    @patch.object(watch, "review_state", return_value={})
    def test_status_changes_wake_even_on_the_same_revision(self, review_state):
        # Re-read a ready PR as a draft (owner hold), and race the same watch
        # against a merge, changed base, new head and same-head title edit.
        pr = dict(html_url=self.url, head=dict(sha=self.head, ref="feature"),
                  base=dict(ref="trunk", sha="d"*40), state="open", merged=False,
                  auto_merge=None, draft=False, mergeable=True, title="Example", body=None)
        with patch.object(watch, "api", side_effect=[pr, [], [], [], [], [], []]):
            baseline = watch.snapshot(self.url)
        for delta in (dict(draft=True), dict(merged=True, state="closed"), dict(title="New"),
                      dict(head=dict(pr["head"], sha="e"*40)), dict(base=dict(pr["base"], sha="f"*40))):
            with self.subTest(delta=delta), patch.object(
                    watch, "api", side_effect=[dict(pr, **delta), [], [], [], [], [], []]):
                self.assertTrue(watch.changed(baseline))

    @patch.object(watch, "review_state", return_value={})
    def test_snapshot(self, review):
        pr = dict(html_url=self.url, head=dict(sha=self.head, ref="feature"), base=dict(ref="trunk", sha="d"*40),
                  state="open", merged=False, draft=False, auto_merge=None, mergeable=True, title="Example", body=None)
        with patch.object(watch, "api", side_effect=[pr, [], [], [], [], [{"id": 5, "body": "private text"}], []]) as api:
            snapshot = watch.snapshot(self.url)
            self.assertNotIn("private text", str(snapshot))
            self.assertEqual(snapshot["inline"][0][0], 5)
            self.assertTrue(all(c.kwargs["pages"] for c in api.call_args_list[1:]))
        with self.assertRaises(ValueError):
            watch.snapshot("https://untrusted.example/org/repo/pull/3")

    @patch.object(watch, "review_state", return_value={})
    def test_review_summary_edit(self, review_state):
        pr = dict(html_url=self.url, head=dict(sha=self.head, ref="feature"), base=dict(ref="trunk", sha="d"*40),
                  state="open", merged=False, draft=False, auto_merge=None, mergeable=True, title="Example", body=None)

        def read(body):
            review = dict(id=17, state="COMMENTED", submitted_at="2026-01-01T00:00:00Z", body=body)
            with patch.object(watch, "api", side_effect=[pr, [], [], [], [review], [], []]):
                return watch.snapshot(self.url)

        original = read("private summary")
        edited = read("private revision")
        self.assertNotIn("private", json.dumps([original, edited]))
        self.assertEqual(original, read("private summary"))
        self.assertNotEqual(original, edited)
        pr["mergeable"] = None
        self.assertIsNone(read(None)["conflict"])

    def test_wrong_identity_or_state(self):
        for change in (dict(head="a"*40), dict(base="other"), dict(auto=True),
                       dict(merged=True), dict(conflict=True), dict(conflict=None), dict(state="closed")):
            with patch.object(watch, "snapshot", return_value=dict(self.baseline, **change)):
                with self.assertRaises(ValueError):
                    watch.capture(self.url, self.head, "trunk")
        with self.assertRaises(ValueError):
            watch.watch(self.path, "other", "project")

    def test_ownership_lock(self):
        with (self.path.parent / "series-watch.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            with self.assertRaises(BlockingIOError):
                self.run_watch()

    def test_one_notification(self):
        with patch.object(watch, "listen", return_value="changed"), patch.object(subprocess, "run") as send:
            self.run_watch()
            with self.assertRaises(ValueError):
                self.run_watch()
            send.assert_called_once()
            self.assertEqual(send.call_args.args[0][:6], ["bb", "thread", "tell", "owner", "--mode", "queue"])
            self.assertEqual(json.loads(self.status.read_text())["state"], "sent")

    def test_failed_send(self):
        with patch.object(watch, "listen", side_effect=ValueError), patch.object(subprocess, "run", side_effect=OSError):
            with self.assertRaises(OSError):
                self.run_watch()
            self.assertEqual(json.loads(self.status.read_text())["state"], "delivery uncertain")

    def test_distinct_wakes_for_same_head(self):
        with patch.object(watch, "listen", return_value="changed"), patch.object(subprocess, "run") as send:
            self.run_watch()
            second = self.path.with_name("second.json")
            second.write_text(json.dumps(dict(json.loads(self.path.read_text()), generation="second")))
            watch.watch(second, "owner", "project")
            for idx, path in enumerate([self.path, second]):
                generation = json.loads(path.read_text())["generation"]
                self.assertEqual(json.loads(path.with_suffix(".status.json").read_text())["generation"], generation)
                self.assertIn(f"watch {generation} changed", send.call_args_list[idx].args[0][-1])
        for invalid in ("", "a\nb", "../unexpected", "x" * 65):
            with self.assertRaises(ValueError):
                watch.generation_id(invalid)

    def test_cli_with_fake_tools(self):
        folder = self.path.parent
        gh = folder / "gh"
        gh.write_text("""#!/usr/bin/env python3
import json, os, sys, time
if sys.argv[1] == "event":
    print("Listening for events.", file=sys.stderr, flush=True)
    time.sleep(2)
elif sys.argv[4] == "graphql":
    print(json.dumps([dict(data=dict(repository=dict(pullRequest=dict(
        reviewDecision=None, reviewThreads=dict(nodes=[])))))]))
elif "/check-runs?" in sys.argv[4]:
    print('[{"check_runs":[]}]')
elif "/actions/runs?" in sys.argv[4]:
    print('[{"workflow_runs":[]}]')
elif "/reviews?" in sys.argv[4]:
    print(json.dumps([[dict(id=11, state="COMMENTED", body=os.environ["BODY"])]]))
elif "--paginate" in sys.argv:
    print("[[]]")
else:
    print(json.dumps(dict(html_url=os.environ["URL"], head=dict(sha=os.environ["SHA"], ref="feature"),
                          base=dict(ref="trunk", sha="d"*40), state="open", merged=False, draft=False,
                          auto_merge=None, mergeable=True, title="Example", body=None)))
""")
        bb = folder / "bb"
        bb.write_text("""#!/usr/bin/env python3
import sys, os, json
open(os.environ["RECEIPT"],"a").write(json.dumps(sys.argv[1:]))
""")
        gh.chmod(0o700)
        bb.chmod(0o700)
        env = dict(PATH=str(folder) + os.pathsep + str(Path(sys.executable).parent),
                   BB_THREAD_ID="owner", BB_PROJECT_ID="project", URL=self.url,
                   SHA=self.head, BODY="private original")
        command = [sys.executable, "-B", watch.__file__]
        for field, value in (("SHA", "c" * 40), ("BODY", "private revision")):
            with self.subTest(field=field):
                path = folder / (field + ".json")
                receipt = folder / (field + ".receipt")
                payload = subprocess.check_output(command + ["capture", self.url, self.head, "trunk"], env=env)
                self.assertNotIn(b"private original", payload)
                path.write_bytes(payload)
                updated = dict(env, RECEIPT=str(receipt))
                updated[field] = value
                subprocess.run(command + ["watch", str(path), "owner", "project"],
                               env=updated, check=True, timeout=6)
                sent = json.loads(receipt.read_text())
                self.assertEqual(sent[:5], ["thread", "tell", "owner", "--mode", "queue"])
                self.assertIn("changed", sent[-1])
                self.assertIn(self.head, sent[-1])
                status = path.with_suffix(".status.json").read_text()
                self.assertNotIn("private revision", receipt.read_text() + status)

    def stream(self):
        stream = Mock()
        stream.poll.return_value = None
        for name in ("stdout", "stderr"):
            reader, writer = os.pipe()
            pipe = os.fdopen(reader, "rb")
            self.addCleanup(pipe.close)
            self.addCleanup(os.close, writer)
            setattr(stream, name, pipe)
            setattr(stream, name + "_fd", writer)
        return stream

    def test_attachment_required(self):
        stream = self.stream()
        os.write(stream.stderr_fd, b"retrying\nListening for eve")
        os.write(stream.stdout_fd, b"Listening for events.\n")
        mark = Mock()
        with patch.object(watch, "snapshot") as read:
            result = watch.reconcile_stream(stream, self.baseline, mark, 1, 0.05)
            self.assertIn("attachment timed out", result)
            mark.assert_not_called()
            read.assert_not_called()

    def test_reconnect_reconciles_before_reporting_ready(self):
        stream = self.stream()
        os.write(stream.stderr_fd, b"Listening for events.\n")
        marks = []

        def mark(state):
            marks.append(state)
            if state == "watching":
                os.write(stream.stderr_fd, b"Event stream closed, reconnecting.\n")
            else:
                os.write(stream.stderr_fd, b"Listening for events on a new subscription.\n")

        states = [self.baseline, dict(self.baseline, head="c"*40)]
        with patch.object(watch, "snapshot", side_effect=states):
            result = watch.reconcile_stream(stream, self.baseline, mark, 1, 1)
        self.assertEqual(result, "changed")
        self.assertEqual(marks, ["watching", "reconnecting"])

    def test_event_and_reconciliation(self):
        stream = self.stream()
        os.write(stream.stderr_fd, b"Listening for events.\n")
        marks = []

        def mark(state):
            marks.append(state)
            if len(marks) == 1:
                os.write(stream.stdout_fd, b"duplicate\n")

        states = [self.baseline, self.baseline, dict(self.baseline, inline=[[8, None, None]])]
        with patch.object(watch, "snapshot", side_effect=states):
            self.assertEqual(watch.reconcile_stream(stream, self.baseline, mark, 0.05, 1), "changed")
        self.assertEqual(marks, ["watching", "watching"])


if __name__ == "__main__":
    unittest.main()
