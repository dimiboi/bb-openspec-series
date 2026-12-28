"""One private, one-shot GitHub PR monitor per bb orchestrator on a POSIX host."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import re
import selectors
import subprocess
import sys
import time
import uuid

EVENTS = ",".join("com.github.pull_request." + kind + ".v1" for kind in
                  ("review.submitted", "state.changed", "head.changed", "merge_conflict"))
URL = re.compile(r"https://github\.com/([\w.-]+)/([\w.-]+)/pull/([1-9]\d*)", re.ASCII)


def api(endpoint, pages=False):
    flags = ["--paginate", "--slurp"] if pages else []
    reply = subprocess.run(["gh", "api", "--hostname", "github.com", endpoint, *flags],
                           capture_output=True, check=True, timeout=90)
    value = json.loads(reply.stdout)
    return [row for page in value for row in page] if pages else value


def snapshot(url):
    match = URL.fullmatch(url)
    if not match or any(part in (".", "..") for part in match.groups()):
        raise ValueError("Expected a github.com pull request URL")
    owner, repo, number = match.groups()
    root = f"repos/{owner}/{repo}"
    pr = f"{root}/pulls/{number}"
    data = api(pr)
    if data["html_url"].lower() != url.lower():
        raise ValueError("PR identity changed")
    result = dict(url=url, head=data["head"]["sha"], branch=data["head"]["ref"],
                  base=data["base"]["ref"], state=data["state"], merged=data["merged"],
                  draft=data["draft"], auto=data["auto_merge"] is not None,
                  conflict=data.get("mergeable") is False)
    for name, endpoint in (("reviews", pr + "/reviews"), ("inline", pr + "/comments"),
                           ("comments", f"{root}/issues/{number}/comments")):
        result[name] = sorted([[r["id"], r.get("updated_at"), r.get("state")]
                               for r in api(endpoint + "?per_page=100", pages=True)])
    return result


def generation_id(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", value):
        raise ValueError("Invalid watch generation")
    return value


def capture(url, head, base, generation=None):
    generation = generation_id(uuid.uuid4().hex if generation is None else generation)
    current = snapshot(url)
    if (current["state"] != "open" or current["merged"] or current["auto"] or
            current["conflict"] or current["head"] != head or current["base"] != base):
        raise ValueError("Reconcile PR state, conflict, auto-merge, head and base first")
    return dict(thread=os.environ["BB_THREAD_ID"], project=os.environ["BB_PROJECT_ID"],
                generation=generation, baseline=current)


def listen(baseline, mark, interval=900):
    # Reconcile after starting the listener, on every event and periodically for gaps.
    cmd = ["gh", "event", "listen", "--resource", baseline["url"], "--event", EVENTS, "--follow"]
    with subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as stream:
        try:
            with selectors.DefaultSelector() as selector:
                selector.register(stream.stdout, selectors.EVENT_READ)
                while True:
                    current = snapshot(baseline["url"])
                    if current != baseline:
                        return "changed"
                    if stream.poll() is not None:
                        return "listener exited"
                    mark("watching")
                    if selector.select(interval) and not os.read(stream.stdout.fileno(), 65536):
                        return "listener disconnected"
        finally:
            if stream.poll() is None:
                stream.terminate()
                try:
                    stream.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    stream.kill()


def watch(path, thread, project):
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

    def mark(state):
        tmp = status.with_suffix(".tmp")
        tmp.write_text(json.dumps(dict(state=state, generation=generation, pid=os.getpid(), time=time.time(),
                                       url=baseline["url"], head=baseline["head"])))
        tmp.replace(status)

    with (path.parent / "series-watch.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if status.exists():
            raise ValueError("Already armed or consumed. Reconcile before a fresh capture")
        mark("starting")
        try:
            why = listen(baseline, mark)
        except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError):
            why = "monitor failed"
        mark("notifying")
        message = (f"Series watch {generation} {why}: {baseline['url']} at {baseline['head']}. "
                   "Ignore stale notices. Reconcile tracker and live PR before any action.")
        env = dict(os.environ, BB_THREAD_ID=thread, BB_PROJECT_ID=project)
        try:
            subprocess.run(["bb", "thread", "tell", thread, "--mode", "queue", "--json", message],
                           check=True, capture_output=True, env=env, timeout=45)
        except (OSError, subprocess.SubprocessError):
            mark("delivery uncertain")
            raise
        mark("sent")


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    save = commands.add_parser("capture")
    save.add_argument("url")
    save.add_argument("head")
    save.add_argument("base")
    save.add_argument("--generation", help="Unique, non-sensitive identifier for this watch")
    run = commands.add_parser("watch")
    run.add_argument("path", type=Path)
    run.add_argument("thread")
    run.add_argument("project")
    args = parser.parse_args()
    try:
        if args.action == "capture":
            print(json.dumps(capture(args.url, args.head, args.base, args.generation)))
        else:
            watch(args.path, args.thread, args.project)
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as error:
        sys.exit(f"Watch stopped ({type(error).__name__}). Reconcile live state and monitor status.")
