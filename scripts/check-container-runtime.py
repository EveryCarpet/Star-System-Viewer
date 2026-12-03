"""Read-only local Docker/Linux preflight. Never starts, installs, pulls or builds."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
import re
import subprocess


def local_endpoint(host: object) -> bool:
    if not isinstance(host, str):
        return False
    if host in ("npipe:////./pipe/dockerDesktopLinuxEngine", "npipe:////./pipe/docker_engine"):
        return True
    return (host.startswith("unix:///") and len(host) > len("unix:///")
            and not any(character in host for character in ("?", "#", "\0", "\n", "\r")))


def check_runtime(context: str, run=subprocess.run) -> dict:
    report = {
        "status": "blocked", "context": context, "stage": "context",
        "checked_at_utc": datetime.now(timezone.utc).isoformat(),
        "build_attempted": False,
    }
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", context):
        return {**report, "reason": "Supply a Docker context name, not a URL or command options."}
    environment = os.environ.copy()
    # An inherited remote host/TLS setting must not redirect this local rehearsal.
    for name in ("DOCKER_HOST", "DOCKER_CONTEXT", "DOCKER_TLS_VERIFY", "DOCKER_CERT_PATH"):
        environment.pop(name, None)

    def docker(*arguments):
        result = run(
            ["docker", "--context", context, *arguments],
            capture_output=True, text=True, timeout=15, env=environment,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
        )
        if result.returncode:
            raise ValueError((result.stderr.strip() or "Docker command failed.")[-2000:])
        return json.loads(result.stdout)

    try:
        descriptions = docker("context", "inspect", context)
        if (not isinstance(descriptions, list) or len(descriptions) != 1
                or not isinstance(descriptions[0], dict) or descriptions[0].get("Name") != context):
            raise ValueError("Docker did not return the requested single context.")
        endpoint = descriptions[0].get("Endpoints", {}).get("docker", {}).get("Host")
        if not local_endpoint(endpoint):
            raise ValueError("Refusing a remote or unrecognized Docker endpoint; select a local socket context.")
        report["stage"] = "engine"
        engine = docker("info", "--format", "{{json .}}")
        if not isinstance(engine, dict) or not engine.get("ServerVersion"):
            raise ValueError("The Docker client is installed, but no running engine was confirmed.")
        if engine.get("OSType") != "linux":
            raise ValueError("SSV requires a Linux container engine; this engine is not Linux.")
        report.update(
            status="ready", stage="complete", server_version=engine["ServerVersion"],
            operating_system=engine["OSType"], architecture=engine.get("Architecture"),
            next_action="Run the isolated container rehearsal in docs/public-pilot.md. This check did not build or run SSV.",
        )
    except subprocess.TimeoutExpired:
        report["reason"] = "Docker did not respond within 15 seconds. Check Docker Desktop's engine status."
    except FileNotFoundError:
        report["reason"] = "Docker executable was not found. No software was installed."
    except (OSError, ValueError, TypeError, AttributeError) as error:
        report["reason"] = str(error)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--context", default="desktop-linux" if os.name == "nt" else "default")
    args = parser.parse_args()
    report = check_runtime(args.context)
    print(json.dumps(report, indent=2))
    return 0 if report["status"] == "ready" else 1


if __name__ == "__main__":
    raise SystemExit(main())
