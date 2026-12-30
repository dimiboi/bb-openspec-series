"""Read JSON from the bb CLI for worker checks and optional model suggestions."""
import json
import subprocess


def bb(*args):
    r = subprocess.run(["bb", *args, "--json"], capture_output=True, timeout=40)
    if r.returncode:
        raise ValueError(f"bb {' '.join(args[:2])} failed (exit {r.returncode})")
    return json.loads(r.stdout)
