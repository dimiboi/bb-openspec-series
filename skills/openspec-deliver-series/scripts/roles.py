"""Read bb catalogs on the target host and recommend roles. Never dispatch."""
import argparse
import json
import os
import re
import subprocess
import sys


def bb(*args):
    r = subprocess.run(["bb", *args, "--json"], capture_output=True, timeout=40)
    if r.returncode:
        raise ValueError(f"bb {' '.join(args[:2])} failed (exit {r.returncode})")
    return json.loads(r.stdout)


def rank(model, role):
    text = (model.get("description") or "").lower()
    def has(pattern):
        return bool(re.search(pattern, text))

    simple = has(r"fast|efficient|affordable|economical|low.cost|cheap|simpler|lightweight")
    coding = has(r"cod(e|ing)|software|developer|engineering")
    strong = has(r"complex|most capable|flagship|toughest|advanced|deep reasoning")
    general = has(r"everyday|general.purpose|balanced")
    score = {
        "routine": 4 * simple + general + coding - 2 * strong,
        "technical": 5 * coding + 2 * general + 2 * simple + strong,
        "escalation": 5 * strong + coding + general,
    }[role]
    if has(r"quick answers") and not coding:
        score -= 5
    if has(r"easier tasks|simpler tasks") and role != "routine":
        score -= 4
    if has(r"legacy|previous generation|deprecated"):
        score -= 10
    if has(r"visual|vision|image|audio|embedding") and not coding:
        score -= 8
    return score, bool(model.get("isDefault"))


def recommend(models, role, pin=None):
    rows = [m for m in models if m.get("id") and (not pin or m["id"] == pin)]
    if not rows:
        raise ValueError("Selected model unavailable" if pin else "Empty model catalog")
    chosen = max(rows, key=lambda m: rank(m, role))
    score, default = rank(chosen, role)
    if not pin and (score < 0 or (score == 0 and not default)):
        return {"decision": "No reliable match. Inspect catalog or specify a model."}
    efforts = {e.get("reasoningEffort") for e in chosen.get("supportedReasoningEfforts") or []}
    target = "medium" if role == "routine" else "high"
    out = {"model": chosen["id"], "basis": "explicit" if pin else
           ("catalog description" if score > 0 else "provider default, capability unknown")}
    if target in efforts and chosen.get("reasoningDiscovery") != "unknown":
        out["reasoningLevel"] = target
    return out


def discover(env, provider=None, pin=None):
    info = bb("thread", "show", "--self")
    provider = provider or info["thread"]["providerId"]
    selector = ["--environment", env]
    available = [p["id"] for p in bb("provider", "list", *selector) if p.get("available")]
    if provider not in available:
        raise ValueError("Selected provider unavailable. Check bb provider list for the target environment.")
    models = bb("provider", "models", provider, *selector)
    result = {"provider": provider,
              "pricing": "unknown", "roles": {role: recommend(models, role, pin)
                    for role in ("routine", "technical", "escalation")}}
    try:
        limits = bb("concurrency-limit", "status")
        result["limits"] = {"globalLimit": limits["globalLimit"]}
        # A different environment can belong to another machine. Avoid guessing its limit.
        current = info.get("environment") or {}
        if current.get("id") == env and current.get("hostId"):
            for host in limits.get("hosts", []):
                if host.get("id") == current["hostId"]:
                    result["limits"]["hostLimit"] = host["effectiveLimit"]
                    break
    except (ValueError, KeyError, TypeError, subprocess.SubprocessError, OSError):
        result["limits"] = "Unknown. Check capacity before launch."
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--environment", default=os.environ.get("BB_ENVIRONMENT_ID"))
    parser.add_argument("--provider", help="Allowed provider, defaults to this thread's")
    parser.add_argument("--model", help="Explicit worker model ID")
    args = parser.parse_args()
    if not args.environment:
        parser.error("Supply the target --environment")
    try:
        print(json.dumps(discover(args.environment, args.provider, args.model), indent=2))
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as exc:
        sys.exit(f"Discovery stopped: {exc}")
