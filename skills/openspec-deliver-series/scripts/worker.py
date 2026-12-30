"""Check an assigned bb child's identity and execution settings. Never dispatch."""
import argparse
import json
import os
import subprocess
import sys

from roles import bb


def verify(child, *, parent, project, environment, provider, model, effort=None):
    if not all((child, parent, project, environment, provider, model)) or child == parent:
        raise ValueError("Incomplete or invalid child assignment")
    result = bb("thread", "show", child)
    thread = result["thread"]
    options = result["executionOptions"]
    expected = {"id": child, "parentThreadId": parent, "projectId": project,
                "environmentId": environment, "providerId": provider}
    for key, value in expected.items():
        if thread.get(key) != value:
            raise ValueError(f"Child assignment mismatch: {key}")
    if result["environment"]["id"] != environment:
        raise ValueError("Child environment mismatch")
    if options["model"] != model or (effort is not None and options.get("reasoningLevel") != effort):
        raise ValueError("Child model or reasoning level mismatch")
    return dict(expected, model=model, reasoningLevel=options.get("reasoningLevel"),
                parentNotifications=thread.get("parentNotifications"), status=thread["status"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("child")
    parser.add_argument("--environment", required=True)
    parser.add_argument("--provider", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--reasoning-level", dest="effort")
    args = parser.parse_args()
    try:
        print(json.dumps(verify(**vars(args), parent=os.environ["BB_THREAD_ID"],
                                project=os.environ["BB_PROJECT_ID"])))
    except (ValueError, KeyError, TypeError, AttributeError, OSError, subprocess.SubprocessError) as exc:
        sys.exit(f"Child verification stopped: {exc}")
