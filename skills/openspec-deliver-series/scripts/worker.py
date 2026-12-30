"""Check an assigned bb child's identity and execution settings. Never dispatch."""
import argparse
import json
import os
import subprocess
import sys

from bb_cli import bb


def event(child, seq, kind):
    if seq < 1:
        raise ValueError("Invalid event sequence")
    rows = bb("thread", "log", child, "--after-seq", str(seq - 1), "--limit", "1")
    if len(rows) != 1 or (rows[0]["threadId"], rows[0]["seq"], rows[0]["type"]) != (child, seq, kind):
        raise ValueError(f"Missing or mismatched {kind} event")
    return rows[0]


def assignment_events(child, request, completed):
    # Read only this assignment's range, allowing gaps after bb compaction.
    cursor = request
    while cursor < completed:
        rows = bb("thread", "log", child, "--after-seq", str(cursor),
                  "--limit", str(min(100, completed - cursor)))
        if not rows:
            raise ValueError("Incomplete turn history")
        for row in rows:
            if row["threadId"] != child or not cursor < row["seq"] <= completed:
                raise ValueError("Unexpected event in turn history")
            cursor = row["seq"]
            yield row
            if cursor == completed:
                return


def completed_turn(child, request, accepted, result, completed):
    if not request < accepted < result < completed:
        raise ValueError("Invalid event order")
    dispatch = event(child, request, "client/turn/requested")["data"]
    start = event(child, accepted, "turn/input/accepted")
    turn = start["scope"]["turnId"]
    if not dispatch["requestId"] or dispatch["requestId"] != start["data"]["clientRequestId"] or not turn:
        raise ValueError("Accepted input does not match the request")

    # A steered request can share a turn and final message with earlier work.
    # Require the start boundary after this request to rule out earlier inputs.
    started = matched = final = False
    for row in assignment_events(child, request, completed):
        seq, kind = row["seq"], row["type"]
        same_turn = row["scope"].get("turnId") == turn
        if seq == completed:
            if not same_turn or kind != "turn/completed" or row["data"]["status"] != "completed":
                raise ValueError("Missing successful completion")
        elif not same_turn:
            continue
        elif kind == "turn/started":
            if started or seq >= accepted:
                raise ValueError("Ambiguous turn start, reconcile the assignment")
            started = True
        elif kind == "turn/input/accepted":
            if not started or seq != accepted or row["data"]["clientRequestId"] != dispatch["requestId"]:
                raise ValueError("Missing start or multiple accepted inputs, reconcile the assignment")
            matched = True
        elif kind == "item/completed" and row["data"]["item"]["type"] == "agentMessage":
            if seq > result:
                raise ValueError("Result is not the final agent message")
            if seq == result:
                final = bool(row["data"]["item"]["text"].strip())
    if not matched or not final:
        raise ValueError("Result does not match a completed assignment")
    return dispatch["execution"], dict(requestId=dispatch["requestId"], turnId=turn, resultSeq=result)


def verify(child, *, parent, project, environment, provider, model, permission, effort=None, turn=None):
    if not all((child, parent, project, environment, provider, model, permission)) or child == parent:
        raise ValueError("Incomplete or invalid child assignment")
    result = bb("thread", "show", child)
    thread = result["thread"]
    expected = {"id": child, "parentThreadId": parent, "projectId": project,
                "environmentId": environment, "providerId": provider}
    for key, value in expected.items():
        if thread.get(key) != value:
            raise ValueError(f"Child assignment mismatch: {key}")
    if result["environment"]["id"] != environment:
        raise ValueError("Child environment mismatch")
    if turn is None:
        options, receipt = result["executionOptions"], {"nextTurn": True}
    else:
        options, receipt = completed_turn(child, *turn)
    if options["permissionMode"] != permission:
        raise ValueError("Child permission mode mismatch")
    if options["model"] != model or (effort is not None and options.get("reasoningLevel") != effort):
        raise ValueError("Child model or reasoning level mismatch")
    return dict(expected, **receipt, permissionMode=permission, model=model, reasoningLevel=options.get("reasoningLevel"),
                parentNotifications=thread.get("parentNotifications"), status=thread["status"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("child")
    parser.add_argument("--environment", required=True)
    parser.add_argument("--provider", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--reasoning-level", dest="effort")
    parser.add_argument("--permission-mode", dest="permission", required=True)
    parser.add_argument("--turn", type=int, nargs=4, metavar=("REQUEST", "ACCEPTED", "RESULT", "COMPLETED"),
                        help="Verify a completed assignment using its four bb event sequence numbers")
    args = parser.parse_args()
    try:
        print(json.dumps(verify(**vars(args), parent=os.environ["BB_THREAD_ID"],
                                project=os.environ["BB_PROJECT_ID"])))
    except (ValueError, KeyError, TypeError, AttributeError, OSError, subprocess.SubprocessError) as exc:
        sys.exit(f"Child verification stopped: {exc}")
