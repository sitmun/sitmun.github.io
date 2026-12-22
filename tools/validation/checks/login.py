"""Claims on the limit of failed logins."""
from __future__ import annotations

import time
import uuid

import requests

from .stack import Client, Stack


def attempt(s: Stack, username: str, password: str = "wrong", path: str = "", base: str = "", **headers: str) -> requests.Response:
    return requests.post(f"{base or s.base}/backend/api/authenticate{path}", json={"username": username, "password": password}, headers=headers)


def limits(s: Stack) -> str:
    name = f"val-{uuid.uuid4().hex[:8]}"
    first = [attempt(s, name, path=p, **{"X-Forwarded-For": f"198.51.100.{i}"}).status_code
             for i, p in enumerate(["", "/admin", "/mobile"] * 3 + [""])]
    assert first == [401] * 10, f"ten failures from ten addresses: {first}"
    for path in ("", "/admin", "/mobile"):
        spent = attempt(s, name, path=path, **{"X-Forwarded-For": "198.51.100.99"})
        assert spent.status_code == 429 and int(spent.headers["Retry-After"]) > 0, f"{path or '/'}: {spent.status_code} {dict(spent.headers)}"
    return f"10 failures, then 429 with Retry-After {spent.headers['Retry-After']} s on the three endpoints, from any address"


def limits_per_client(s: Stack) -> str:
    address = {"X-Forwarded-For": "203.0.113.7"}
    codes = [attempt(s, f"val-{uuid.uuid4().hex[:8]}", **address).status_code for _ in range(51)]
    assert codes == [401] * 50 + [429], f"51 users from one address: {codes.count(401)} times 401, then {codes[-1]}"
    good = attempt(s, s.world.users["read"], s.world.password, **address)
    assert good.status_code == 429, f"the right password from that address: {good.status_code}"
    other = attempt(s, s.world.users["read"], s.world.password, Forwarded="for=203.0.113.8")
    assert other.ok, f"the same user from another address: {other.status_code}"
    return "50 failures from one address, then 429 even with the right password; another address still signs in"


def refill_and_restart(s: Stack) -> str:
    name = f"val-{uuid.uuid4().hex[:8]}"
    for _ in range(10):
        attempt(s, name)
    wait = int(attempt(s, name).headers["Retry-After"])
    assert 80 <= wait <= 91, f"Retry-After {wait} s, not about 90"
    time.sleep(wait + 1)
    back = [attempt(s, name).status_code for _ in range(2)]
    assert back == [401, 429], f"after {wait} s: {back}"
    s.restart("backend")
    assert attempt(s, name).status_code == 401, "the limit survived a restart"
    return f"one attempt came back after {wait} s; a restart emptied the counters"


def defaults_in_source(s: Stack) -> str:
    text = (s.source / "sitmun-backend/src/main/resources/application.yml").read_text()
    block = text.split("login-rate-limit:")[1][:200]
    for line in ("enabled: true", "window: 15m", "max-failures-per-username: 10", "max-failures-per-client: 50"):
        assert line in block, f"application.yml has no {line}"
    return "application.yml has the four documented defaults"


def behind_nginx(s: Stack) -> str:
    """The edge nginx sets X-Forwarded-For as the documentation says; front alone passes the client's on."""
    codes = [attempt(s, f"val-{uuid.uuid4().hex[:8]}", base=s.edge, **{"X-Forwarded-For": f"192.0.2.{i}", "Forwarded": f"for=192.0.2.{i}"}).status_code
             for i in range(51)]
    assert codes == [401] * 50 + [429], f"invented addresses behind nginx: {codes.count(401)} times 401, then {codes[-1]}"
    direct = attempt(s, f"val-{uuid.uuid4().hex[:8]}", **{"X-Forwarded-For": "192.0.2.200"})
    assert direct.status_code == 401, f"front did not pass the header on: {direct.status_code}"
    s.restart("backend")
    bare = [attempt(s, f"val-{uuid.uuid4().hex[:8]}").status_code for _ in range(51)]
    assert bare == [401] * 50 + [429], f"with no header everyone should share front's address: {bare.count(401)} times 401"
    s.restart("backend")
    return "behind nginx an invented address does not avoid the limit; with no header all share one address"


def message(s: Stack) -> str:
    text = "Demasiados intentos fallidos de inicio de sesión. Vuelva a intentarlo más tarde"
    seen = []
    user = s.world.users["read"]
    for _ in range(11):
        attempt(s, user)
    try:
        for where, address, selector in (("admin", "/admin/", "formcontrolname"), ("viewer", "/viewer/#/auth/login", "name")):
            page = s.page()
            page.goto(s.base + address)
            if where == "viewer":
                page.evaluate("localStorage.setItem('language', 'es')")
                page.reload()
            page.fill(f"input[{selector}=username]", user)
            page.fill(f"input[{selector}=password]", s.world.password)
            page.locator("form button[type=submit], form .login-button button").first.click()
            page.get_by_text(text).first.wait_for()
            seen.append(s.evidence(page, f"login-limit-{where}"))
            page.context.close()
    finally:
        s.restart("backend")
    assert Client(s.base, "", user, s.world.password), "the user cannot sign in after the restart"
    return "both show the message with the right password: " + ", ".join(seen)
