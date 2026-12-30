"""Check GitHub review evidence or resolve one explicitly selected discussion."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import watch


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def candidate(snapshot):
    return digest([snapshot[k] for k in ("url", "base", "baseSha", "branch", "head", "descriptionHash")])


def check_pr(url, snapshot):
    root, number = watch.identity(url)
    pr = watch.api(f"{root}/pulls/{number}")
    if (pr["html_url"] != url or pr["state"] != "open" or pr["merged"] or pr["auto_merge"]
            or pr["head"]["sha"] != snapshot["head"] or pr["head"]["ref"] != snapshot["branch"]
            or pr["base"]["sha"] != snapshot["baseSha"] or pr["base"]["ref"] != snapshot["base"]
            or watch.description_hash(pr) != snapshot["descriptionHash"]):
        raise ValueError("PR changed. Reconcile before continuing.")
    return pr


def inspect(url):
    live = watch.snapshot(url)
    if live["state"] != "open" or live["merged"] or live["auto"]:
        raise ValueError("Reconcile closed, merged or auto-merge state")
    live["discussions"] = {}
    for thread, resolved, _ in live["review"]["threads"]:
        if not resolved:
            closed, comments = discussion(live, thread)
            if closed:
                raise ValueError("Discussion changed during inspection")
            live["discussions"][thread] = comments
    pr = check_pr(url, live)
    conflict = None if pr["mergeable"] is None else not pr["mergeable"]
    if (pr["draft"] != live["draft"] or pr.get("mergeable_state") != live["eligibility"]
            or conflict != live["conflict"]):
        raise ValueError("Draft state or merge eligibility changed")
    live["candidate"] = candidate(live)
    live["feedback"] = digest([live[k] for k in ("review", "reviews", "inline", "comments")])
    live["checks"] = digest(live["ci"])
    return live


def publication_blockers(live, evidence, required):
    mode = evidence.get("reviewMode")
    if mode == "private":
        reason = evidence.get("privateReason")
        if not has_reason(reason):
            yield "Missing authority for private review"
        return
    if mode != "pr":
        yield "Missing or invalid review mode"
        return

    # The caller ties each review to the actual worker receipt. Shared GitHub
    # accounts and matching headers cannot establish reviewer identity.
    reviews = {row[0]: row for row in live["reviews"]}
    used = set()
    for reviewer in required:
        verdict = evidence.get("verdicts", {}).get(reviewer, {})
        review_id = verdict.get("reviewId")
        row = reviews.get(review_id) if type(review_id) is int else None
        if (not row or review_id in used or row[2] != "COMMENTED"
                or row[3] != verdict.get("reviewBodyHash") or row[4] != live["head"]
                or row[5] != [evidence.get("round"), live["candidate"]]):
            yield "Missing or stale published clearance: " + reviewer
        else:
            used.add(review_id)


def check_key(fields):
    kind, identifier, attempt = fields
    if (kind not in ("check", "job", "run", "status")
            or any(type(n) is not int or n < 1 for n in (identifier, attempt))):
        raise ValueError("Invalid CI identity")
    return kind, identifier, attempt


def has_reason(value):
    return isinstance(value, str) and bool(value.strip())


def ci_blockers(rows, evidence, *, invite):
    """Match the coordinator's policy inventory to actual attempts and outcomes."""
    expected = evidence.get("expectedChecks")
    if not isinstance(expected, list):
        yield "Missing expected checks"
        return
    if not expected and not has_reason(evidence.get("noChecksReason")):
        yield "Unverified empty check set"

    actual = {check_key(row[:3]): row[3] for row in rows}
    if len(actual) != len(rows):
        yield "Duplicate CI attempt"
        return
    # The snapshot covers the whole commit, including unrelated manual runs.
    # Remove only verified out-of-scope rows, never anything in the due set.
    due = set(map(check_key, expected))
    for entry in evidence.get("excludedChecks", []):
        key = check_key(entry["check"])
        if (key in due or key not in actual or actual[key] != entry["outcome"]
                or not has_reason(entry.get("reason"))):
            yield "Invalid or stale CI exclusion"
            return
        del actual[key]
    if len(due) != len(expected) or due != actual.keys():
        yield "Missing, duplicate or unexpected CI attempt"
        return

    exceptions = set()
    for entry in evidence.get("checkExceptions", []):
        key = check_key(entry["check"])
        outcome = entry["outcome"]
        allowed = outcome in ("skipped", "neutral") or (
            invite and outcome == "pending" and entry.get("promotionOnly") is True)
        if (not allowed or key in exceptions or actual.get(key) != outcome
                or not has_reason(entry.get("reason"))):
            yield "Invalid or stale CI exception"
            return
        exceptions.add(key)
    for key, outcome in actual.items():
        if outcome != "success" and key not in exceptions:
            yield f"CI {key} has outcome {outcome}"


def blockers(live, evidence, *, pre_ready=False, invite=False):
    """Verify a draft, a human review invitation, or the stricter merge handoff."""
    if pre_ready and invite:
        raise ValueError("Choose one readiness check")
    merge = not (pre_ready or invite)
    if live["draft"] is not pre_ready:
        yield "Expected a draft" if pre_ready else "Draft"
    if live["conflict"] is not False:
        yield "Conflicting or unknown mergeability"
    if merge:
        if live["eligibility"] != "clean":
            yield "Merge eligibility: " + str(live["eligibility"])
        if evidence.get("mergeRequirementsMet") is not True:
            yield "Pending merge requirements"
    # Promotion can be what requests a required human review.
    decision = live["review"]["decision"]
    if decision not in (None, "APPROVED") and (merge or decision != "REVIEW_REQUIRED"):
        yield "Review decision: " + str(decision)
    for thread, resolved, _ in live["review"]["threads"]:
        if resolved is not True:
            yield "Unresolved: " + thread
    if evidence.get("candidate") != live["candidate"]:
        yield "Candidate changed"
    required = evidence.get("requiredReviewers")
    if not isinstance(required, list) or not required:
        yield "Missing reviewer roster"
    else:
        yield from publication_blockers(live, evidence, required)
        for reviewer in required:
            verdict = evidence.get("verdicts", {}).get(reviewer, {})
            if (not reviewer or verdict.get("candidate") != live["candidate"]
                    or not evidence.get("round") or verdict.get("round") != evidence["round"]
                    or verdict.get("verdict") != "clear" or not verdict.get("receipt")):
                yield "Missing current clearance: " + reviewer
    if evidence.get("addressedFeedback") != live["feedback"]:
        yield "Feedback changed or unaddressed"
    if evidence.get("passedChecks") != live["checks"]:
        yield "CI changed or unverified"
    yield from ci_blockers(live["ci"], evidence, invite=invite)
    if evidence.get("workersSettled") is not True:
        yield "Unsettled assignments or processes"
    if evidence.get("preReviewComplete") is not True:
        yield "Incomplete pre-review checklist"
    if evidence.get("reviewWorkComplete") is not True:
        yield "Pending review work"


THREAD = """
query($id:ID!, $endCursor:String) {
  node(id:$id) { ... on PullRequestReviewThread {
    id isResolved pullRequest { url state headRefOid baseRefOid }
    comments(first:100, after:$endCursor) {
      nodes { databaseId body updatedAt }
      pageInfo { hasNextPage endCursor }
    }
  } }
}"""
RESOLVE = """
mutation($id:ID!) {
  resolveReviewThread(input:{threadId:$id}) { thread { id isResolved } }
}"""


def graphql(query, thread, paginate=False):
    flags = ["--paginate", "--slurp"] if paginate else []
    cmd = ["gh", "api", "--hostname", "github.com", "graphql", *flags,
           "-f", "query=" + query, "-f", "id=" + thread]
    result = json.loads(subprocess.run(cmd, check=True, capture_output=True, timeout=90).stdout)
    pages = result if paginate else [result]
    if not pages or any(page.get("errors") for page in pages):
        raise ValueError("Incomplete GraphQL response")
    return [page["data"] for page in pages]


def discussion(snapshot, thread):
    pages = [page["node"] for page in graphql(THREAD, thread, paginate=True)]
    comments = []
    for node in pages:
        pr = node["pullRequest"]
        if (node["id"] != thread or pr["url"] != snapshot["url"] or pr["state"] != "OPEN"
                or pr["headRefOid"] != snapshot["head"] or pr["baseRefOid"] != snapshot["baseSha"]
                or node["isResolved"] != pages[0]["isResolved"]):
            raise ValueError("Discussion or revision changed")
        for comment in node["comments"]["nodes"]:
            comments.append([comment["databaseId"], comment["updatedAt"],
                             digest_body(comment["body"])])
    if pages[-1]["comments"]["pageInfo"]["hasNextPage"] or not comments:
        raise ValueError("Incomplete discussion")
    if not isinstance(pages[0]["isResolved"], bool):
        raise ValueError("Missing discussion state")
    return pages[0]["isResolved"], comments


def digest_body(body):
    return hashlib.sha256(body.encode()).hexdigest()


def resolve(url, snapshot, thread, reply):
    """The saved inspection must cover the verified reply and every current comment."""
    prior = {row[0]: row[1] for row in snapshot["review"]["threads"]}
    if snapshot["url"] != url or prior.get(thread) is not False:
        raise ValueError("Expected an open discussion in the inspection")
    check_pr(url, snapshot)
    resolved, before = discussion(snapshot, thread)
    known = {i: [updated, body] for i, updated, _, body in snapshot["inline"]}
    if (len(before) < 2 or before[-1][0] != reply or before != snapshot["discussions"][thread]
            or any(known.get(row[0]) != row[1:] for row in before)):
        raise ValueError("Discussion changed or missing verified reply")
    if resolved:
        return "already resolved"
    try:
        graphql(RESOLVE, thread)
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError):
        # A timed-out mutation may have succeeded. Only read back, never retry.
        pass
    resolved, after = discussion(snapshot, thread)
    check_pr(url, snapshot)
    if after != before or not resolved:
        raise ValueError("Resolution uncertain or concurrent feedback. Reopen review and reconcile.")
    return "verified resolved"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    for name in ("inspect", "pre-ready", "invite", "ready", "resolve"):
        cmd = commands.add_parser(name)
        cmd.add_argument("url")
        if name != "inspect":
            cmd.add_argument("file", type=Path, help="Private evidence for pre-ready, invite or ready, prior inspection for resolve")
        if name == "resolve":
            cmd.add_argument("--thread", required=True)
            cmd.add_argument("--reply", type=int, required=True)
    args = parser.parse_args()
    if args.action == "inspect":
        print(json.dumps(inspect(args.url)))
        return
    record = json.loads(args.file.read_text())
    if args.action == "resolve":
        print(resolve(args.url, record, args.thread, args.reply))
        return
    reasons = list(blockers(inspect(args.url), record, pre_ready=args.action == "pre-ready",
                            invite=args.action == "invite"))
    if reasons:
        sys.exit("\n".join(reasons))
    label = {"pre-ready": "Pre-ready", "invite": "Review invitation", "ready": "Merge-ready"}
    print(label[args.action] + " checks passed")


if __name__ == "__main__":
    try:
        main()
    except (KeyError, ValueError, TypeError, OSError, subprocess.SubprocessError) as error:
        sys.exit(f"Review stopped: {error if isinstance(error, ValueError) else type(error).__name__}. Reconcile before continuing.")
