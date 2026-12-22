"""One validation stack as the checks see it: its API, its proxy, its browser and what GeoServer was asked."""
from __future__ import annotations

import json
import os
import subprocess
import time
import uuid
from functools import cached_property
from pathlib import Path

import requests

HOME = Path(os.environ.get("SITMUN_VALIDATION_HOME", Path.home() / ".cache/sitmun-validation"))
PORT = int(os.environ.get("SITMUN_VALIDATION_PORT", "9200"))
REF = "http://localhost/api"
MENORCA = 3
BACKGROUND = 10  # a showcase background in EPSG:25831, available in Menorca
NS = "http://sitmun.validation/menorca"
WMS_URL, WFS_URL = "/geoserver/menorca/wms", "/geoserver/menorca/wfs"


class Unavailable(Exception):
    """The check could not be tried. The claim stays not verified."""


class Client(requests.Session):
    """A signed-in user, or the public one with no credentials."""

    def __init__(self, base: str, path: str = "", username: str = "", password: str = ""):
        super().__init__()
        self.base = base
        self.public = not username
        if username:
            answer = self.post(f"{base}/backend/api/authenticate{path}", json={"username": username, "password": password})
            assert answer.ok, f"login of {username}: {answer.status_code} {answer.text[:200]}"

    def proxy_token(self) -> str:
        answer = self.post(f"{self.base}/backend/api/authenticate/proxy")
        assert answer.ok, f"proxy token: {answer.status_code} {answer.text[:200]}"
        return answer.json()["proxy_token"]


class Stack:
    def __init__(self, name: str, results: Path):
        self.name, self.results = name, results
        self.port = PORT + (100 if name == "upgrade" else 0)
        self.base = f"http://localhost:{self.port}"
        self.edge = f"http://localhost:{self.port + 1}"
        self.geoserver = f"http://geoserver.localhost:{self.port + 80}"
        self.source = Path(os.environ.get("SITMUN_SOURCE", HOME / "stacks" / name))
        self._playwright = self._browser = None
        self.pages: list = []

    def __enter__(self) -> "Stack":
        return self

    def __exit__(self, *_: object) -> None:
        if self._browser:
            self._browser.close()
            self._playwright.stop()

    # --- the stack itself -----------------------------------------------------
    @cached_property
    def secrets(self) -> dict[str, str]:
        file = HOME / f"{self.name}.secrets"
        if not file.exists():
            raise Unavailable(f"the {self.name} stack is not up")
        return dict(line.split("=", 1) for line in file.read_text().splitlines())

    def container(self, service: str) -> str:
        return f"sitmun-val-{self.name}-{service}-1"

    def docker(self, *args: str, stdin: str = "") -> str:
        done = subprocess.run(["docker", *args], capture_output=True, text=True, input=stdin)
        if done.returncode:
            raise Unavailable(f"docker {args[0]}: {done.stderr[-300:]}")
        return done.stdout + done.stderr

    def sql(self, query: str) -> list[list[str]]:
        out = self.docker("exec", self.container("postgres"), "psql", "-U", "sitmun3", "-d", "sitmun3", "-AtF", "\t", "-c", query)
        return [line.split("\t") for line in out.splitlines()]

    def asked(self, since: float, marker: str = "") -> list[dict]:
        """The requests that reached GeoServer since a time.time(), as logged by the nginx in front. Other runs share the log, and
        SITMUN asks for GetCapabilities on its own, so a marker picks the lines that hold it in the address or the body."""
        time.sleep(0.5)
        out = self.docker("logs", "--since", str(since), self.container("edge"))
        lines = [json.loads(line) for line in out.splitlines() if line.startswith("{")]
        return [line for line in lines if marker in line["uri"] + line["body"]]

    def restart(self, service: str) -> None:
        self.docker("restart", self.container(service))
        for _ in range(90):
            try:
                if requests.get(f"{self.base}/backend/api/dashboard/health", timeout=5).ok:
                    return
            except requests.RequestException:
                pass
            time.sleep(2)
        raise Unavailable(f"{service} did not come back")

    # --- administration API ---------------------------------------------------
    @cached_property
    def admin(self) -> Client:
        password = self.secrets["ADMIN_PASSWORD"]
        try:
            status = requests.get(f"{self.base}/backend/api/setup/status", timeout=10).json()
        except requests.RequestException as reason:
            raise Unavailable(f"the {self.name} stack does not answer: {reason}") from None
        if status["firstRun"]:
            done = requests.post(f"{self.base}/backend/api/setup/first-run", json={"language": "es", "password": password})
            assert done.ok, f"first run: {done.status_code} {done.text[:200]}"
        client = Client(self.base, "/admin", "admin", password)
        client.headers["X-SITMUN-Client"] = "admin"
        return client

    def api(self, method: str, path: str, **kwargs) -> requests.Response:
        return self.admin.request(method, f"{self.base}/backend/api/{path}", **kwargs)

    def ref(self, path: str, id_: int) -> str:
        return f"{REF}/{path}/{id_}"

    def create(self, path: str, **data) -> int:
        answer = self.api("POST", path, json=data)
        assert answer.status_code == 201, f"POST {path}: {answer.status_code} {answer.text[:300]}"
        id_ = answer.headers["Location"].rstrip("/").rsplit("/", 1)[1]
        return int(id_) if id_.isdigit() else 0  # a link such as cartography-group-roles has a compound id

    def patch(self, path: str, id_: int | str, **data) -> None:
        answer = self.api("PATCH", f"{path}/{id_}", json=data)
        assert answer.ok, f"PATCH {path}/{id_}: {answer.status_code} {answer.text[:300]}"

    def link(self, path: str, id_: int, relation: str, *targets: str) -> None:
        answer = self.api("POST", f"{path}/{id_}/{relation}", data="\n".join(targets), headers={"Content-Type": "text/uri-list"})
        assert answer.ok, f"link {path}/{id_}/{relation}: {answer.status_code} {answer.text[:300]}"

    def children(self, path: str, id_: int, relation: str) -> list[dict]:
        answer = self.api("GET", f"{path}/{id_}/{relation}")
        assert answer.ok, f"GET {path}/{id_}/{relation}: {answer.status_code}"
        return next(iter(answer.json().get("_embedded", {}).values()), [])

    # --- what the checks work on ----------------------------------------------
    def service(self, name: str, kind: str = "WMS", url: str = "", **data) -> int:
        url = url or self.geoserver + (WFS_URL if kind == "WFS" else WMS_URL)
        return self.create("services", **{"name": name, "type": kind, "serviceURL": url, "blocked": False, "isProxied": True, **data})

    def row(self, owner: str, id_: int, name: str, value: str | None, kind: str, use: str = "REQUEST", rule: str = "FIXED",
            allowed: dict | None = None) -> requests.Response:
        """A parameter row of a service or a layer. The answer is returned: some rows must be refused."""
        path, field, parent = (("service-parameters", "service", "services") if owner == "service"
                               else ("cartography-service-parameters", "cartography", "cartographies"))
        return self.api("POST", path, json={"name": name, "value": value, "type": kind, "use": use, "rule": rule,
                                            "allowed": json.dumps(allowed) if allowed else None, field: self.ref(parent, id_)})

    def layer(self, world: "World", name: str, service: int, layers: list[str], access: str = "read", **data) -> int:
        """A layer the world's role reaches in Menorca, with the given access."""
        id_ = self.create("cartographies", **{"name": name, "layers": layers, "service": self.ref("services", service), "blocked": False,
                                              "queryableFeatureAvailable": True, "queryableFeatureEnabled": True, **data})
        self.create("cartography-availabilities", cartography=self.ref("cartographies", id_), territory=self.ref("territories", MENORCA))
        self.link("cartography-groups", world.groups[access], "members", self.ref("cartographies", id_))
        return id_

    def fields(self, layer: int, **options: dict | None) -> None:
        for order, (name, option) in enumerate(options.items(), 1):
            self.create("cartography-parameters", name=name, value=f"Etiqueta {name}", order=order, type="INFO", options=option,
                        cartography=self.ref("cartographies", layer))

    @cached_property
    def world(self) -> "World":
        return World(self)

    # --- browser --------------------------------------------------------------
    def page(self, language: str = "es-ES"):
        from playwright.sync_api import sync_playwright
        if not self._browser:
            self._playwright = sync_playwright().start()
            self._browser = self._playwright.chromium.launch()
        page = self._browser.new_context(viewport={"width": 1440, "height": 1000}, locale=language).new_page()
        page.set_default_timeout(30_000)
        self.pages.append(page)
        return page

    def failed(self, check: str) -> str:
        """Pictures of the pages the failed check left open."""
        shots = []
        for i, page in enumerate(p for p in self.pages if not p.is_closed()):
            try:
                shots.append(self.evidence(page, f"failed-{check}-{i}"))
            except Exception:
                continue
        return ", ".join(shots)

    def viewer(self, access: str = "read", language: str = "es-ES"):
        """The world's application, open on Menorca by one of its users. The requests the page makes are in page.asked."""
        page = self.page(language)
        page.asked = []
        page.on("request", lambda r: page.asked.append((r.method, r.url, r.post_data if r.method == "POST" else None)))
        page.goto(f"{self.base}/viewer/#/auth/login")
        page.fill("input[name=username]", self.world.users[access])
        page.fill("input[name=password]", self.world.password)
        with page.expect_response(lambda r: r.url.endswith("/backend/api/account") and r.ok):
            page.click("form .login-button button")
        page.goto(f"{self.base}/viewer/#/user/map/{self.world.app}/{MENORCA}", wait_until="domcontentloaded")
        page.wait_for_selector(".tc-map", timeout=90_000)
        return page

    def ctx(self, page):
        from lib import Ctx, login_admin
        ctx = Ctx(page, self.base, self.secrets["ADMIN_PASSWORD"], set())
        return ctx, lambda: login_admin(page, self.base, ctx.password)

    def evidence(self, page, name: str) -> str:
        folder = self.results / "evidence"
        folder.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=folder / f"{name}.png")
        return f"evidence/{name}.png"


class World:
    """A role with a reader and an editor, and a public application on Menorca with one tree folder."""

    def __init__(self, s: Stack):
        self.s = s
        stamp = uuid.uuid4().hex[:8]
        password = s.secrets["USER_PASSWORD"]
        self.roles, self.groups, self.users = {}, {}, {}
        for access, link in (("read", "read"), ("write", "readWrite")):
            self.roles[access] = s.create("roles", name=f"Validación {access} {stamp}")
            self.users[access] = f"val-{access}-{stamp}"
            user = s.create("users", username=self.users[access], password=password, administrator=False, blocked=False)
            s.create("user-configurations", user=s.ref("users", user), role=s.ref("roles", self.roles[access]),
                     territory=s.ref("territories", MENORCA), appliesToChildrenTerritories=False)
            self.groups[access] = s.create("cartography-groups", name=f"Validación {access} {stamp}", type="C")
            self.grant(self.groups[access], self.roles[access], link)
        self.password = password
        self.app = s.create("applications", name=f"Validación {stamp}", title="Validación", type="I", srs="EPSG:25831", appPrivate=False)
        self.tree = s.create("trees", name=f"Validación {stamp}", type="cartography")
        self.folder = s.create("tree-nodes", name="Pruebas", type="folder", order=1, tree=s.ref("trees", self.tree))
        s.create("application-trees", application=s.ref("applications", self.app), tree=s.ref("trees", self.tree), order=1)
        s.create("application-backgrounds", application=s.ref("applications", self.app), background=s.ref("backgrounds", BACKGROUND), order=1)
        for role in self.roles.values():
            s.link("applications", self.app, "availableRoles", s.ref("roles", role))
            s.link("trees", self.tree, "availableRoles", s.ref("roles", role))
        background = s.api("GET", f"backgrounds/{BACKGROUND}/cartographyGroup").json()["_links"]["self"]["href"].rstrip("/").rsplit("/", 1)[1]
        # The controls of the showcase viewer, which the showcase already gives to role 1 in Menorca.
        controls = [int(row[0]) for row in s.sql("SELECT tas_id FROM stm_task JOIN stm_rol_tsk ON rts_taskid = tas_id"
                                                 " WHERE rts_roleid = 1 AND tas_tuiid IS NOT NULL")]
        for role in self.roles.values():
            self.grant(int(background), role, "read")
            for task in controls:
                s.link("tasks", task, "roles", s.ref("roles", role))

    def grant(self, group: int, role: int, access: str) -> None:
        """1.3.0 links a role to a permission with no access; 1.3.1 stores the access in the link."""
        s = self.s
        if s.api("GET", "cartography-group-roles?size=1").status_code == 404:
            s.link("cartography-groups", group, "roles", s.ref("roles", role))
        else:
            s.create("cartography-group-roles", permission=s.ref("cartography-groups", group), role=s.ref("roles", role), access=access)

    def client(self, access: str) -> Client:
        return Client(self.s.base, "", self.users[access], self.password)

    def node(self, layer: int, name: str, **data) -> int:
        return self.s.create("tree-nodes", **{"name": name, "type": "cartography", "order": 1, "loadData": True, "active": False,
                                              "queryableActive": True, "tree": self.s.ref("trees", self.tree),
                                              "parent": self.s.ref("tree-nodes", self.folder),
                                              "cartography": self.s.ref("cartographies", layer), **data})

    def ask(self, client: Client, kind: str, service: int, layer: int | None, method: str = "GET", token: str = "", **request) -> requests.Response:
        """One request to the proxy, on the layer's address or on the service's."""
        path = f"{self.s.base}/middleware/proxy/{self.app}/{MENORCA}/{kind}/{service}" + (f"/{layer}" if layer else "")
        # A request with no token is the public user's.
        headers = {} if client.public and not token else {"Authorization": f"Bearer {token or client.proxy_token()}"}
        headers |= request.pop("headers", {})
        return requests.request(method, path, headers=headers, timeout=60, **request)
