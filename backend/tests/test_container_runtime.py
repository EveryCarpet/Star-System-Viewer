"""Rehearsal safety checks; these simulate Docker and do not claim Linux validation."""
import importlib.util
import json
from pathlib import Path
import subprocess

import pytest

spec = importlib.util.spec_from_file_location(
    "container_runtime", Path(__file__).resolve().parents[2] / "scripts/check-container-runtime.py",
)
runtime = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runtime)


def fake_docker(host="npipe:////./pipe/dockerDesktopLinuxEngine", engine=None):
    calls = []
    replies = [
        [{"Name": "desktop-linux", "Endpoints": {"docker": {"Host": host}}}],
        engine if engine is not None else {"ServerVersion": "fixture", "OSType": "linux", "Architecture": "x86_64"},
    ]

    def run(command, **options):
        calls.append((command, options))
        return subprocess.CompletedProcess(command, 0, json.dumps(replies[len(calls) - 1]), "")

    return run, calls


@pytest.mark.parametrize("host", [
    "npipe:////./pipe/dockerDesktopLinuxEngine", "npipe:////./pipe/docker_engine",
    "unix:///var/run/docker.sock", "unix:///run/user/1000/docker.sock",
])
def test_local_linux_engine_is_confirmed_without_starting_or_building(host, monkeypatch):
    monkeypatch.setenv("DOCKER_HOST", "tcp://remote.invalid:2375")
    monkeypatch.setenv("DOCKER_CONTEXT", "remote")
    run, calls = fake_docker(host)
    result = runtime.check_runtime("desktop-linux", run)
    assert result["status"] == "ready"
    assert result["build_attempted"] is False
    assert result["operating_system"] == "linux"
    assert "remote.invalid" not in json.dumps(result)
    assert [call[0][3:] for call in calls] == [
        ["context", "inspect", "desktop-linux"], ["info", "--format", "{{json .}}"],
    ]
    for command, options in calls:
        assert command[:3] == ["docker", "--context", "desktop-linux"]
        assert options["timeout"] == 15
        assert "DOCKER_HOST" not in options["env"]
        assert "DOCKER_CONTEXT" not in options["env"]


@pytest.mark.parametrize("host", [
    "ssh://example.invalid", "tcp://127.0.0.1:2375", "unix://remote/socket",
    "unix:///", "npipe:////remote/pipe/docker_engine", None,
])
def test_remote_or_unrecognized_endpoint_is_never_contacted(host):
    run, calls = fake_docker(host)
    result = runtime.check_runtime("desktop-linux", run)
    assert result["status"] == "blocked"
    assert result["stage"] == "context"
    assert len(calls) == 1


@pytest.mark.parametrize("engine", [
    {"ServerVersion": "fixture", "OSType": "windows"},
    {"ClientInfo": {"Version": "fixture"}, "OSType": "linux"},
    [],
])
def test_client_presence_is_not_linux_readiness(engine):
    run, _ = fake_docker(engine=engine)
    result = runtime.check_runtime("desktop-linux", run)
    assert result["status"] == "blocked"
    assert result["stage"] == "engine"


@pytest.mark.parametrize("failure", [
    FileNotFoundError(), subprocess.TimeoutExpired("docker", 15),
    subprocess.CompletedProcess([], 1, "", "Linux engine unavailable"),
    subprocess.CompletedProcess([], 0, "not JSON", ""),
    subprocess.CompletedProcess([], 0, '[{"Name":"wrong"}]', ""),
])
def test_missing_stalled_failed_and_malformed_runtime_fail_cleanly(failure):
    def run(*args, **kwargs):
        if isinstance(failure, Exception):
            raise failure
        return failure
    result = runtime.check_runtime("desktop-linux", run)
    assert result["status"] == "blocked"
    assert result["reason"]
    assert result["build_attempted"] is False


@pytest.mark.parametrize("context", ["--host=remote", "", "name with spaces", "ssh://remote"])
def test_bad_context_does_not_execute(context):
    def run(*args, **kwargs):
        pytest.fail("Invalid context must be rejected before any command.")
    assert runtime.check_runtime(context, run)["status"] == "blocked"
