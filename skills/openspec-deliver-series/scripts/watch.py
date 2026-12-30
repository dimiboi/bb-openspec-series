"""One private GitHub PR or post-merge CI watch per bb orchestrator."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import selectors
import subprocess
import sys
import time
import uuid
from urllib.parse import urlencode

EVENTS = ",".join("com.github.pull_request." + kind + ".v1" for kind in
                  ("review.submitted", "state.changed", "head.changed", "merge_conflict",
                   "check_suite.status.changed"))
URL = re.compile(r"https://github\.com/([\w.-]+)/([\w.-]+)/pull/([1-9]\d*)", re.ASCII)
# gh event listen writes these complete lines to stderr after opening a stream.
ATTACHED = {b"Listening for events.", b"Listening for events on a new subscription."}


def api(endpoint, pages=False, collection=None):
    flags = ["--paginate", "--slurp"] if pages else []
    reply = subprocess.run(["gh", "api", "--hostname", "github.com", endpoint, *flags],
                           capture_output=True, check=True, timeout=90)
    value = json.loads(reply.stdout)
    if collection:
        return [row for page in value for row in page[collection]]
    return [row for page in value for row in page] if pages else value


def identity(url):
    match = URL.fullmatch(url)
    if not match or any(part in (".", "..") for part in match.groups()):
        raise ValueError("Expected a github.com pull request URL")
    owner, repo, number = match.groups()
    return f"repos/{owner}/{repo}", number


def ci_snapshot(root, sha, push_branch=None):
    """Keep identities and outcomes only. Repository policy decides which are required."""
    if not re.fullmatch("[a-f0-9]{40}", sha):
        raise ValueError("Expected a full commit SHA")
    commit = f"{root}/commits/{sha}"
    # Use GitHub's latest attempts. Keep distinct workflow runs even on the same SHA.
    checks = api(commit + "/check-runs?filter=latest&per_page=100", pages=True, collection="check_runs")
    query = dict(head_sha=sha, per_page=100)
    if push_branch is not None:
        query.update(event="push", branch=push_branch)
    runs = api(root + "/actions/runs?" + urlencode(query), pages=True, collection="workflow_runs")
    pending_suites = {run["check_suite_id"] for run in runs
                      if run.get("check_suite_id") and run["status"] != "completed"}
    results = []
    for kind, rows in (("check", checks), ("run", runs)):
        for row in rows:
            if row["head_sha"] != sha:
                raise ValueError("Unexpected CI revision")
            if row["status"] == "completed":
                outcome = row["conclusion"] or "unknown"
            elif row["status"] in ("queued", "in_progress", "pending", "requested", "waiting"):
                outcome = "pending"
            else:
                outcome = "unknown"
            # Only a matching pending workflow can supply the later completion wake.
            covered = kind == "check" and (row.get("check_suite") or {}).get("id") in pending_suites
            results.append(["job" if covered else kind, row["id"],
                            row.get("run_attempt", 1), outcome])
    # Commit statuses arrive newest first. Ignore superseded results for the same context.
    seen = set()
    for row in api(commit + "/statuses?per_page=100", pages=True):
        if row["context"] not in seen:
            seen.add(row["context"])
            results.append(["status", row["id"], 1, row["state"]])
    return sorted(results)


def review_state(root, number):
    """Resolution changes need not create a comment or edit an existing one."""
    _, owner, name = root.split("/")
    query = """
    query($owner:String!, $name:String!, $number:Int!, $endCursor:String) {
      repository(owner:$owner, name:$name) {
        pullRequest(number:$number) {
          reviewDecision
          reviewThreads(first:100, after:$endCursor) {
            nodes { id isResolved isOutdated }
            pageInfo { hasNextPage endCursor }
          }
        }
      }
    }"""
    cmd = ["gh", "api", "--hostname", "github.com", "graphql", "--paginate", "--slurp",
           "-f", "query=" + query, "-f", "owner=" + owner, "-f", "name=" + name,
           "-F", "number=" + number]
    pages = json.loads(subprocess.run(cmd, capture_output=True, check=True, timeout=90).stdout)
    if not pages or any(page.get("errors") for page in pages):
        raise ValueError("Incomplete review state")
    prs = [page["data"]["repository"]["pullRequest"] for page in pages]
    threads = sorted([node["id"], node["isResolved"], node["isOutdated"]]
                     for pr in prs for node in pr["reviewThreads"]["nodes"])
    return dict(decision=prs[-1]["reviewDecision"], threads=threads)


def description_hash(pr):
    """Hash the exact REST fields, preserving null, Unicode and whitespace."""
    title, body = pr["title"], pr["body"]
    if not isinstance(title, str) or (body is not None and not isinstance(body, str)):
        raise ValueError("Invalid PR text")
    return hashlib.sha256(json.dumps([title, body]).encode()).hexdigest()


def review_text(stream, check):
    try:
        live = description_hash(json.load(stream))
    except (KeyError, TypeError, ValueError):
        sys.exit("Cannot read PR text. Reconcile before continuing.")
    if check is not None:
        expected, reviewed = check
        if expected != reviewed or reviewed != live:
            sys.exit("Fresh review required. Do not promote or hand off.")
    print(live)


def review_row(item):
    """Keep enough information to verify a published clearance without storing prose."""
    body = item.get("body") or ""
    clear = re.match(r"Agent review ([A-Za-z0-9_-]+) · clear\r?\n"
                     r"<!-- bb-candidate: ([a-f0-9]{64}) -->(?:\r?\n|$)", body)
    return [item["id"], item.get("updated_at"), item.get("state"),
            hashlib.sha256(body.encode()).hexdigest(), item.get("commit_id"),
            list(clear.groups()) if clear else None]


def snapshot(url):
    root, number = identity(url)
    pr = f"{root}/pulls/{number}"
    data = api(pr)
    if data["html_url"].lower() != url.lower():
        raise ValueError("PR identity changed")
    result = dict(url=url, head=data["head"]["sha"], branch=data["head"]["ref"],
                  baseSha=data["base"]["sha"], eligibility=data.get("mergeable_state"),
                  base=data["base"]["ref"], state=data["state"], merged=data["merged"],
                  draft=data["draft"], auto=data["auto_merge"] is not None,
                  conflict=None if data.get("mergeable") is None else not data["mergeable"])
    if result["state"] != "open" or result["merged"]:
        return result
    # The reviewer checks the published claims as well as the diff.
    result["descriptionHash"] = description_hash(data)
    result["ci"] = ci_snapshot(root, result["head"])
    result["review"] = review_state(root, number)
    for name, endpoint in (("reviews", pr + "/reviews"), ("inline", pr + "/comments"),
                           ("comments", f"{root}/issues/{number}/comments")):
        rows = []
        for item in api(endpoint + "?per_page=100", pages=True):
            if name == "reviews":
                rows.append(review_row(item))
                continue
            row = [item["id"], item.get("updated_at"), item.get("state")]
            # Edits may share timestamps or lack updated_at. Never persist the text.
            row.append(hashlib.sha256((item.get("body") or "").encode()).hexdigest())
            rows.append(row)
        result[name] = sorted(rows)
    return result


def generation_id(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", value):
        raise ValueError("Invalid watch generation")
    return value


def capture(url, head, base, generation=None, base_ci=False, pending=False):
    generation = generation_id(uuid.uuid4().hex if generation is None else generation)
    if base_ci:
        root, _ = identity(url)
        current = dict(url=url, head=head, base=base, phase="base", ci=ci_snapshot(root, head, base))
    else:
        current = snapshot(url)
        if (current["state"] != "open" or current["merged"] or current["auto"] or
                current["conflict"] is not False or current["head"] != head or current["base"] != base):
            raise ValueError("Reconcile PR state, conflict, auto-merge, head and base first")
    if pending or base_ci:
        # Also wake if an expected workflow never appears.
        current["deadline"] = time.time() + 3600
    return dict(thread=os.environ["BB_THREAD_ID"], project=os.environ["BB_PROJECT_ID"],
                generation=generation, baseline=current)


def changed(baseline):
    before = baseline.copy()
    deadline = before.pop("deadline", None)
    if deadline is not None and time.time() >= deadline:
        return True
    if before.get("phase") == "base":
        root, _ = identity(before["url"])
        after = dict(before, ci=ci_snapshot(root, before["head"], before["base"]))
    else:
        after = snapshot(before["url"]).copy()
    if before == after:
        return False
    old, new = before.pop("ci", []), after.pop("ci", [])
    if before != after or deadline is None:
        return True
    # Coalesce successful matrix jobs while others are pending. A workflow
    # completion, changed failure or drained queue merits a policy recheck.
    def significant(rows):
        return [r for r in rows if r[-1] != "pending" and
                (r[0] != "job" or r[-1] not in ("success", "neutral", "skipped"))]

    return significant(old) != significant(new) or all(r[-1] != "pending" for r in new)


def reconcile_stream(stream, baseline, mark, interval, attach_timeout):
    attached = False
    pending = b""
    deadline = time.monotonic() + attach_timeout
    with selectors.DefaultSelector() as selector:
        selector.register(stream.stderr, selectors.EVENT_READ)
        selector.register(stream.stdout, selectors.EVENT_READ)
        while True:
            remaining = deadline - time.monotonic()
            if not attached and remaining <= 0:
                return "attachment timed out (check gh version and connectivity)"
            ready = selector.select(max(0, remaining))
            refresh = not ready  # Periodic check even when no events arrive.
            for key, _ in ready:
                chunk = os.read(key.fd, 65536)
                if not chunk:
                    return "listener disconnected"
                if key.fileobj is stream.stdout:
                    refresh = True
                    continue
                # A pipe read can split a line or contain several attach cycles.
                *lines, pending = (pending + chunk).split(b"\n")
                if len(pending) > 65536:
                    return "unexpected listener output"
                for line in lines:
                    if line.rstrip(b"\r") in ATTACHED:
                        attached = refresh = True
                    elif attached and line.startswith((b"Event stream ", b"Subscription expired,",
                                                       b"Subscription not found,", b"Could not attach ")):
                        attached = False
                        mark("reconnecting")
                        deadline = time.monotonic() + attach_timeout
            if attached and (refresh or time.monotonic() >= deadline):
                # Events before attachment (including reconnects) are never replayed.
                if changed(baseline):
                    return "changed"
                if stream.poll() is not None:
                    return "listener exited"
                mark("watching")
                deadline = time.monotonic() + interval


def listen(baseline, mark, interval=120, attach_timeout=60):
    if baseline.get("phase") == "base":
        while not changed(baseline):
            mark("watching")
            time.sleep(45)
        return "changed"
    cmd = ["gh", "event", "listen", "--resource", baseline["url"], "--event", EVENTS, "--follow"]
    with subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as stream:
        try:
            return reconcile_stream(stream, baseline, mark, interval, attach_timeout)
        finally:
            if stream.poll() is None:
                stream.terminate()
                try:
                    stream.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    stream.kill()


def watch(path, thread, project, recover=False):
    import fcntl  # Only the long-running monitor needs POSIX file locking.

    record = json.loads(path.read_text())
    if (thread, project) != (record["thread"], record["project"]):
        raise ValueError("Wrong bb owner")
    generation = generation_id(record["generation"])
    baseline = record["baseline"]
    if not URL.fullmatch(baseline["url"]) or not re.fullmatch("[a-f0-9]{40}", baseline["head"]):
        raise ValueError("Invalid baseline")
    status = path.with_suffix(".status.json")
    if status == path:
        raise ValueError("Use a unique .json baseline")
    env = dict(os.environ, BB_THREAD_ID=thread, BB_PROJECT_ID=project)
    queue_id = None
    expected_due = None
    renewed = 0
    renewing = False

    def bb(*args):
        return subprocess.run(["bb", "thread", *args], check=True, capture_output=True,
                              env=env, timeout=45).stdout

    def notice(reason):
        phase = "base CI" if baseline.get("phase") == "base" else "PR"
        return (f"Series watch {generation} {reason}: {phase} {baseline['url']} at {baseline['head']}. "
                "Ignore stale notices. Reconcile tracker, live PR and checks before any action.")

    def update_wake(*args):
        # A person may have edited, grouped or cancelled the scheduled row.
        rows = json.loads(bb("queue", "list", thread, "--json"))
        index = next((i for i, r in enumerate(rows) if r["id"] == queue_id), None)
        if index is None:
            raise ValueError("Recovery row missing")
        row = rows[index]
        text = dict(type="text", text=notice("recovery due"))
        if (row.get("content") not in ([text], [dict(text, mentions=[])])
                or row.get("groupWithNext") or (index and rows[index-1].get("groupWithNext"))
                or row.get("sendAt") != expected_due or row["threadId"] != thread):
            raise ValueError("Recovery row changed")
        return bb("queue", "update", thread, queue_id, *args)

    def mark(state):
        nonlocal renewed, expected_due, renewing
        if state == "watching" and queue_id and time.monotonic() - renewed >= 300:
            renewing = True
            row = json.loads(update_wake("--send-at", "15m", "--json"))
            if row["id"] != queue_id or row["threadId"] != thread or not row["sendAt"]:
                raise ValueError("Unconfirmed recovery renewal")
            expected_due = row["sendAt"]
            renewed = time.monotonic()
            renewing = False
        tmp = status.with_suffix(".tmp")
        tmp.write_text(json.dumps(dict(state=state, generation=generation, pid=os.getpid(), time=time.time(),
                                       url=baseline["url"], head=baseline["head"],
                                       queueId=queue_id, sendAt=expected_due)))
        tmp.replace(status)

    with (path.parent / "series-watch.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if status.exists():
            raise ValueError("Already armed or consumed. Reconcile before a fresh capture")
        mark("starting")
        if recover:
            # One server-side message survives loss of this process. Release
            # that same row on change. Never enqueue a second wake on timeout.
            try:
                reply = json.loads(bb("tell", thread, "--mode", "queue", "--send-at", "15m",
                                      "--json", notice("recovery due")))
                row = reply["queuedMessage"]
                if reply["delivery"] != "queued" or not row["sendAt"] or not row["id"]:
                    raise ValueError("Missing recovery schedule")
                queue_id = row["id"]
                expected_due = row["sendAt"]
                renewed = time.monotonic()
                mark("starting")
            except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError):
                mark("schedule uncertain")
                raise
        try:
            why = listen(baseline, mark)
        except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError):
            if renewing:
                # A changed or uncertain reservation is no longer ours to release.
                mark("renewal uncertain")
                raise
            why = "monitor failed"
        mark("notifying")
        try:
            if queue_id:
                update_wake("--clear-send-at", "--json", notice(why))
            else:
                bb("tell", thread, "--mode", "queue", "--json", notice(why))
        except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError):
            mark("delivery uncertain")
            raise
        mark("sent")


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    review = commands.add_parser("review-text", help="Digest a REST PR JSON response from stdin")
    review.add_argument("--check", nargs=2, metavar=("EXPECTED", "REVIEWED"),
                        help="Require both digests to match the supplied PR text")
    save = commands.add_parser("capture")
    save.add_argument("url")
    save.add_argument("head")
    save.add_argument("base")
    mode = save.add_mutually_exclusive_group()
    mode.add_argument("--pending", action="store_true", help="Waiting for PR checks")
    mode.add_argument("--base-ci", action="store_true", help="Watch push checks on the given base SHA")
    save.add_argument("--generation", help="Unique, non-sensitive identifier for this watch")
    run = commands.add_parser("watch")
    run.add_argument("path", type=Path)
    run.add_argument("thread")
    run.add_argument("project")
    run.add_argument("--recover", action="store_true", help="Reserve and renew a delayed bb wake")
    args = parser.parse_args()
    try:
        if args.action == "review-text":
            review_text(sys.stdin, args.check)
        elif args.action == "capture":
            print(json.dumps(capture(args.url, args.head, args.base, args.generation,
                                     args.base_ci, args.pending)))
        else:
            watch(args.path, args.thread, args.project, args.recover)
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as error:
        sys.exit(f"Watch stopped ({type(error).__name__}). Reconcile live state and monitor status.")
