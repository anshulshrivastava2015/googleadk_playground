"""
deploy.py — one small script to deploy this agent to Google Cloud.

The recommended way to ship an ADK agent is the built-in CLI:
    adk deploy cloud_run    ...   (serverless container, scales to zero)
    adk deploy agent_engine ...   (fully managed Agent Runtime / Agent Engine)

This file just wraps those commands so you can deploy with a single
`python -m playground_agent.deploy cloud_run`, and so all the config lives in
one obvious place. It shells out to the same CLI the docs use — nothing magic.

PREREQS
-------
1.  gcloud installed and authenticated:
        gcloud auth login
        gcloud config set project <YOUR_PROJECT_ID>
2.  A requirements.txt next to this package (provided).
3.  Environment variables (or edit DEFAULTS below):
        GOOGLE_CLOUD_PROJECT   e.g. my-gcp-project
        GOOGLE_CLOUD_LOCATION  e.g. us-central1

USAGE
-----
    python -m playground_agent.deploy cloud_run
    python -m playground_agent.deploy agent_engine
"""

import os
import subprocess
import sys
from pathlib import Path

# The folder that contains agent.py / __init__.py (this package).
AGENT_DIR = Path(__file__).parent
# The parent dir you point the CLI at.
PARENT_DIR = AGENT_DIR.parent

DEFAULTS = {
    "project": os.getenv("GOOGLE_CLOUD_PROJECT", "your-gcp-project-id"),
    "region": os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1"),
    "service": os.getenv("SERVICE_NAME", "playground-buddy"),
}


def _run(cmd: list[str]) -> int:
    print("\n$ " + " ".join(cmd) + "\n")
    return subprocess.call(cmd)


def deploy_cloud_run() -> int:
    """Deploy as a serverless container on Cloud Run."""
    cmd = [
        "adk", "deploy", "cloud_run",
        f"--project={DEFAULTS['project']}",
        f"--region={DEFAULTS['region']}",
        f"--service_name={DEFAULTS['service']}",
        str(AGENT_DIR),
        # Everything after `--` is forwarded to `gcloud run deploy`:
        "--", "--allow-unauthenticated",   # demo only; require auth in prod
    ]
    return _run(cmd)


def deploy_agent_engine() -> int:
    """Deploy to the managed Agent Runtime (Agent Engine)."""
    env_file = AGENT_DIR / ".env"
    cmd = [
        "adk", "deploy", "agent_engine",
        f"--region={DEFAULTS['region']}",
    ]
    if env_file.exists():
        cmd += [f"--env_file={env_file}"]
    cmd += [str(AGENT_DIR)]
    return _run(cmd)


TARGETS = {
    "cloud_run": deploy_cloud_run,
    "agent_engine": deploy_agent_engine,
}


def main() -> int:
    target = sys.argv[1] if len(sys.argv) > 1 else ""
    if target not in TARGETS:
        print(__doc__)
        print(f"Pick a target: {', '.join(TARGETS)}")
        return 1
    print(f"Deploying '{DEFAULTS['service']}' to {target} "
          f"(project={DEFAULTS['project']}, region={DEFAULTS['region']})")
    return TARGETS[target]()


if __name__ == "__main__":
    raise SystemExit(main())
