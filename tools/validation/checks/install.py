"""Claims on the installation. Those on files run setup.sh and docker compose config on a copy; no container starts."""
from __future__ import annotations

import contextlib
import json
import os
import subprocess
import tempfile
from pathlib import Path

import requests

from .stack import Stack, Unavailable


@contextlib.contextmanager
def copy(s: Stack, profile: str = "showcase"):
    if not (s.source / ".git").exists():
        raise Unavailable(f"no sitmun checkout at {s.source}")
    with tempfile.TemporaryDirectory() as folder:
        where = Path(folder) / "sitmun"
        subprocess.run(["git", "clone", "-q", "--shared", str(s.source), str(where)], check=True)
        (where / ".env").write_text((where / f"profiles/{profile}.env").read_text())
        yield where


def setup(where: Path) -> None:
    subprocess.run(["./setup.sh"], cwd=where, check=True, capture_output=True)


def config(where: Path, **env: str) -> dict:
    clean = {k: v for k, v in os.environ.items() if not k.startswith(("SITMUN_", "COMPOSE_", "PUBLIC_", "LOCAL_"))}
    # --profile would replace the profiles that .env chooses.
    env = {"COMPOSE_PROFILES": "postgres,demo"} | env
    done = subprocess.run(["docker", "compose", "config", "--format", "json"], cwd=where,
                          env=clean | env, capture_output=True, text=True)
    if done.returncode:
        raise ValueError(done.stderr)
    return json.loads(done.stdout)["services"]


def published(services: dict) -> dict[str, list[tuple]]:
    return {name: [(p.get("host_ip"), p["published"]) for p in service.get("ports", [])] for name, service in services.items()}


def ports(s: Stack) -> str:
    with copy(s, "postgres") as where:
        setup(where)
        seen = published(config(where))
    assert seen["front"] == [(None, "9000")] and not seen["backend"] and not seen["proxy"], f"production: {seen}"
    assert seen["postgres"] == [(None, "9003")] and seen["example"] == [(None, "9005")], f"databases: {seen}"
    with copy(s, "development-postgres") as where:
        setup(where)
        dev = published(config(where))
    assert dev["backend"] == [(None, "9001")] and dev["proxy"] == [(None, "9002")], f"development: {dev}"
    return f"production {seen}; development adds 9001 and 9002"


def setup_secrets(s: Stack) -> str:
    names = ("SITMUN_USER_SECRET", "MIDDLEWARE_SECRET", "SITMUN_MBTILES_JOB_HANDLE_SECRET")
    with copy(s) as where:
        try:
            config(where)
            raise AssertionError("Compose started without the secrets")
        except ValueError as refusal:
            assert "is required" in str(refusal), str(refusal)
        env = where / ".env"
        env.write_text(env.read_text().rstrip("\n") + "\nLAST=value")
        setup(where)
        rows = dict(line.split("=", 1) for line in env.read_text().splitlines() if "=" in line and not line.startswith("#"))
        assert rows["LAST"] == "value" and all(len(rows[n]) == 64 for n in names), "the last line was spoiled or a secret is missing"
        before = env.read_text()
        setup(where)
        assert env.read_text() == before, "a second run changed .env"
    return "three secrets added on their own lines after a last line with no newline; Compose refuses to start without them"


def local_port(s: Stack) -> str:
    with copy(s) as where:
        setup(where)
        seen = published(config(where, LOCAL_PORT="127.0.0.1:9000"))
        assert seen["front"] == [("127.0.0.1", "9000")] and seen["postgres"] == [(None, "9003")], str(seen)
        (where / "compose.override.yaml").write_text('services:\n  postgres:\n    ports: !override\n      - "127.0.0.1:9003:5432"\n')
        after = published(config(where))
        assert after["postgres"] == [("127.0.0.1", "9003")], f"with the documented override: {after}"
        (where / "compose.override.yaml").write_text('services:\n  postgres:\n    ports:\n      - "127.0.0.1:9103:5432"\n')
        added = published(config(where))
        assert len(added["postgres"]) == 2, f"without !override: {added}"
    return "LOCAL_PORT binds front to the machine and leaves 9003; !override replaces a port and without it the port is added"


def unsafe_hosts(s: Stack) -> str:
    name = "SITMUN_CLIENT_UNSAFE_ALLOWED_HOSTS"
    with copy(s) as where:
        setup(where)
        services = config(where, **{name: "a.test"})
        assert {k for k, v in services.items() if v.get("environment", {}).get(name) == "a.test"} == {"backend", "proxy"}
        assert not config(where)["backend"]["environment"][name], "it is not empty by default"
    return "it reaches backend and proxy, and is empty by default (the certificate check itself is not tried here)"


def no_force_proxy(s: Stack) -> str:
    done = subprocess.run(["git", "-C", str(s.source), "grep", "-l", "FORCE_USE_OF_PROXY", "--", "compose*.yaml", "profiles", "setup.*",
                           "sitmun-backend/src/main", "sitmun-proxy/src/main"], capture_output=True, text=True)
    assert not done.stdout, f"FORCE_USE_OF_PROXY is still in {done.stdout.split()}"
    return "no FORCE_USE_OF_PROXY in Compose, profiles, backend or proxy"


def urls(s: Stack) -> str:
    assert s.admin
    health = requests.get(f"{s.base}/backend/api/dashboard/health")
    status = requests.get(f"{s.base}/backend/api/setup/status")
    pages = [requests.get(f"{s.base}/{p}/").status_code for p in ("admin", "viewer")]
    assert health.ok and status.json()["firstRun"] is False and pages == [200, 200], f"{health.status_code} {status.text[:80]} {pages}"
    return f"health {health.text[:60]}; firstRun false once the admin has a password; admin and viewer answer"


def frame_headers(s: Stack) -> str:
    headers = requests.get(f"{s.base}/viewer/").headers
    assert "X-Frame-Options" not in headers and "frame-ancestors" not in headers.get("Content-Security-Policy", ""), str(dict(headers))
    return "/viewer/ has neither header"


def first_run(s: Stack) -> str:
    """Only a stack nobody has set up yet can show it: run this before any other check."""
    status = requests.get(f"{s.base}/backend/api/setup/status").json()
    if not status["firstRun"]:
        raise Unavailable("the admin already has a password; start the stack again with new volumes and run this check first")
    no_password = requests.post(f"{s.base}/backend/api/authenticate/admin", json={"username": "admin", "password": "admin"})
    assert no_password.status_code == 401, f"admin/admin on a new installation: {no_password.status_code}"
    page = s.page()
    page.goto(f"{s.base}/admin/")
    page.wait_for_selector("input[type=password]", state="attached")
    shot = s.evidence(page, "first-run")
    assert s.admin and requests.get(f"{s.base}/backend/api/setup/status").json()["firstRun"] is False
    again = requests.post(f"{s.base}/backend/api/setup/first-run", json={"language": "es", "password": s.secrets["ADMIN_PASSWORD"]})
    assert again.status_code >= 400, f"the wizard could run twice: {again.status_code}"
    return f"firstRun true with no admin password, then false; a second run answers {again.status_code}; {shot}"


def forwarded_cookie(s: Stack) -> str:
    """Asked of the backend itself, because front replaces these headers with its own public address."""
    assert s.admin
    credentials = json.dumps({"username": "admin", "password": s.secrets["ADMIN_PASSWORD"]})
    seen = {}
    for proto in ("https", "http", ""):
        headers = ["-H", f"X-Forwarded-Proto: {proto}"] if proto else []
        answer = s.docker("exec", "-i", s.container("front"), "curl", "-s", "-D", "-", "-o", "/dev/null", "-H", "Content-Type: application/json",
                          *headers, "--data-binary", "@-", "http://backend:8080/api/authenticate/admin", stdin=credentials)
        cookie = [line for line in answer.splitlines() if line.lower().startswith("set-cookie: admin_access_token=")]
        assert cookie, f"{proto or 'no header'}: {answer[:200]}"
        seen[proto or "none"] = "; secure" in cookie[0].lower()
    assert seen == {"https": True, "http": False, "none": False}, f"Secure in the session cookie: {seen}"
    return "the backend marks the session cookie Secure only when X-Forwarded-Proto says https"
