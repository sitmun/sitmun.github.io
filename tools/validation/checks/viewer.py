"""The viewer's pages and its map."""
from __future__ import annotations

import re
import uuid

from .admin import text
from .stack import BACKGROUND, MENORCA, Client, Stack

CHILD = 4  # Ciutadella, a municipality of Menorca in the showcase
PROFILE = "backend/api/config/client/profile"
EXTENT = """() => { const e = document.querySelector('.tc-map'); const m = e && window.TC && TC.Map.get(e);
    return m && m.isLoaded ? m.getExtent() : null; }"""


def loaded(page) -> None:
    page.wait_for_function(EXTENT, timeout=60_000)
    page.locator(".map-loading-overlay").wait_for(state="hidden", timeout=60_000)


def signed_in(s: Stack, username: str = "", language: str = "es-ES"):
    """The dashboard of a user, by default the world's reader."""
    page = s.page(language)
    page.set_default_timeout(15_000)
    page.goto(f"{s.base}/viewer/#/auth/login")
    page.fill("input[name=username]", username or s.world.users["read"])
    page.fill("input[name=password]", s.world.password)
    with page.expect_response(lambda r: r.url.endswith("/backend/api/account") and r.ok):
        page.click("form .login-button button")
    page.wait_for_url("**/user/dashboard")
    return page


def application(s: Stack, title: str, role: int, background: bool = True, **data) -> int:
    """A public application for one role, with the world's tree."""
    app = s.create("applications", **{"name": f"{title} {uuid.uuid4().hex[:6]}", "title": title, "type": "I", "srs": "EPSG:25831", "appPrivate": False, **data})
    s.create("application-trees", application=s.ref("applications", app), tree=s.ref("trees", s.world.tree), order=1)
    if background:
        s.create("application-backgrounds", application=s.ref("applications", app), background=s.ref("backgrounds", BACKGROUND), order=1)
    s.link("applications", app, "availableRoles", s.ref("roles", role))
    return app


def maintenance(s: Stack) -> str:
    w = s.world
    app = application(s, "En obras", w.roles["read"], isUnavailable=True, maintenanceInformation="Volvemos el lunes")
    service = s.service(f"Obras {app}")
    layer = s.layer(w, f"Obras {app}", service, ["zones"])
    client = w.client("read")
    page = signed_in(s)
    item = page.locator(".dashboard-item-maintenance", has_text="En obras").first
    item.wait_for()
    shot = s.evidence(page, "maintenance")
    profile = client.get(f"{s.base}/{PROFILE}/{app}/{MENORCA}").status_code
    params = {"SERVICE": "WMS", "VERSION": "1.3.0", "REQUEST": "GetMap", "LAYERS": "zones", "STYLES": "", "CRS": "EPSG:25831",
              "BBOX": "560000,4400000,630000,4445000", "WIDTH": 10, "HEIGHT": 10, "FORMAT": "image/png"}
    headers = {"Authorization": f"Bearer {client.proxy_token()}"}
    proxy = [client.get(f"{s.base}/middleware/proxy/{a}/{MENORCA}/WMS/{service}/{layer}", params=params, headers=headers).status_code for a in (w.app, app)]
    assert profile == 403 and proxy == [200, 403], f"profile {profile}; proxy without and with maintenance {proxy}"
    assert "Volvemos el lunes" in item.inner_text() or "mantenimiento" in item.inner_text().lower(), item.inner_text()
    return f"listed as {text(item)!r}; map {profile}; proxy {proxy[1]}; {shot}"


def language_warning(s: Stack) -> str:
    page = s.viewer()
    loaded(page)
    page.locator("button.language-toolbar-button").first.click()
    page.locator(".mat-mdc-menu-panel").get_by_role("menuitem").filter(has_not_text="ES").first.click()
    dialog = page.get_by_role("dialog")
    dialog.wait_for()
    said = text(dialog)
    assert "estado inicial" in said and "capas añadidas" in said and "mediciones" in said, said
    return f"{said!r}; {s.evidence(page, 'language-warning')}"


def territory_page(s: Stack) -> str:
    """The information button of the two lists of territories opens the page with the description."""
    w, words = s.world, f"Descripción de prueba {uuid.uuid4().hex[:6]}"
    before = s.api("GET", f"territories/{MENORCA}").json().get("description")
    user = f"val-dos-{uuid.uuid4().hex[:6]}"
    id_ = s.create("users", username=user, password=w.password, administrator=False, blocked=False)
    for territory in (MENORCA, CHILD):
        s.create("user-configurations", user=s.ref("users", id_), role=s.ref("roles", w.roles["read"]), territory=s.ref("territories", territory),
                 appliesToChildrenTerritories=False)
    s.patch("territories", MENORCA, description=words)
    try:
        page, seen = signed_in(s, user), []
        card = page.locator(".dashboard-item, mat-card", has_text="Validación").first
        for place in ("dialog", "application"):
            page.goto(f"{s.base}/viewer/#/user/dashboard")
            card.wait_for()
            if place == "dialog":
                card.get_by_role("button", name="Abrir mapa").click()
                area = page.locator("mat-dialog-container")
            else:
                card.get_by_role("button", name="Ver detalles").click()
                page.wait_for_url(re.compile("/user/application/"))
                area = page.locator("body")
            area.get_by_text("Menorca", exact=True).first.wait_for()
            s.evidence(page, f"territory-{place}")
            row = area.locator("li, mat-list-item, .territory-item, .mat-mdc-list-item, tr", has_text="Menorca").first
            row.locator("button", has_text="info").first.click()
            page.wait_for_url(re.compile(f"/user/territory/{MENORCA}"))
            page.get_by_text(words).wait_for()
            seen.append(place)
        return f"opened from {seen}; {s.evidence(page, 'territory-page')}"
    finally:
        s.patch("territories", MENORCA, description=before)


def blocked_territory(s: Stack) -> str:
    from .admin import signed_in as admin_in
    w, client = s.world, s.world.client("read")
    page, ctx = admin_in(s)
    ctx.admin("territory/-1/territoryForm")
    new = page.locator("[formcontrolname=blocked] button[role=switch]").get_attribute("aria-checked")
    service = s.service(f"Bloqueo {uuid.uuid4().hex[:6]}")
    layer = s.layer(w, f"Bloqueo {service}", service, ["zones"])
    params = {"SERVICE": "WMS", "VERSION": "1.3.0", "REQUEST": "GetMap", "LAYERS": "zones", "STYLES": "", "CRS": "EPSG:25831",
              "BBOX": "560000,4400000,630000,4445000", "WIDTH": 10, "HEIGHT": 10, "FORMAT": "image/png"}

    def seen() -> tuple:
        listed = client.get(f"{s.base}/backend/api/config/client/application/{w.app}/territories")
        return (any(t["id"] == MENORCA for t in listed.json().get("content", [])) if listed.ok else listed.status_code,
                client.get(f"{s.base}/{PROFILE}/{w.app}/{MENORCA}").status_code,
                w.ask(client, "WMS", service, layer, params=params).status_code)

    before = seen()
    s.patch("territories", MENORCA, blocked=True)
    try:
        after = seen()
    finally:
        s.patch("territories", MENORCA, blocked=False)
    assert before == (True, 200, 200), f"before blocking: {before}"
    assert after[0] is not True and after[1] in (403, 404) and after[2] in (401, 403, 404), f"blocked: {after}"
    assert new == "true", f"a new territory starts with blocked={new}"
    return f"listed, profile, layer: {before} -> {after}; a new territory starts blocked"


def broken_background(s: Stack) -> str:
    """A WMTS background with no matrixSet, and with a wrong one: left out with a warning, the others load."""
    w, seen = s.world, []
    for case, value in (("no matrixSet", None), ("wrong matrixSet", "NoExiste")):
        stamp = uuid.uuid4().hex[:6]
        service = s.service(f"Fondo {stamp}", "WMTS", "https://www.ign.es/wmts/ign-base", isProxied=False)
        if value:
            assert s.row("service", service, "matrixSet", value, "WMTS", use="UI").status_code == 201
        layer = s.create("cartographies", name=f"Fondo roto {stamp}", layers=["IGNBaseTodo"], service=s.ref("services", service), blocked=False,
                         queryableFeatureAvailable=False, queryableFeatureEnabled=False)
        s.create("cartography-availabilities", cartography=s.ref("cartographies", layer), territory=s.ref("territories", MENORCA))
        group = s.create("cartography-groups", name=f"Fondo {stamp}", type="F")
        s.link("cartography-groups", group, "members", s.ref("cartographies", layer))
        w.grant(group, w.roles["read"], "read")
        background = s.create("backgrounds", name=f"Fondo roto {stamp}", active=True, cartographyGroup=s.ref("cartography-groups", group))
        app = application(s, f"Fondos {stamp}", w.roles["read"], background=False)
        for order, one in enumerate((background, BACKGROUND), 1):
            s.create("application-backgrounds", application=s.ref("applications", app), background=s.ref("backgrounds", one), order=order)
        page = signed_in(s)
        page.goto(f"{s.base}/viewer/#/user/map/{app}/{MENORCA}")
        said = page.get_by_text("No se ha podido cargar el mapa de fondo").first
        said.wait_for(timeout=60_000)
        words = said.inner_text()
        loaded(page)
        page.wait_for_timeout(2500)
        assert f"Fondo roto {stamp}" in words and "se ha omitido" in words, words
        seen.append(f"{case}: {words!r}, {s.evidence(page, 'background-' + case.split()[0])}")
        page.context.close()
    return "; ".join(seen)


def territorial_role(s: Stack) -> str:
    """Rol territorial with each of the two application options, in the assigned territory and in its child."""
    stamp = uuid.uuid4().hex[:6]
    role = s.create("roles", name=f"Territorial {stamp}")
    user = s.create("users", username=f"ter-{stamp}", password=s.world.password, administrator=False, blocked=False)
    s.create("user-configurations", user=s.ref("users", user), role=s.ref("roles", role), territory=s.ref("territories", MENORCA),
             appliesToChildrenTerritories=True)
    s.link("trees", s.world.tree, "availableRoles", s.ref("roles", role))
    client = Client(s.base, "", f"ter-{stamp}", s.world.password)
    seen = {}
    for name, parent, children in (("neither", False, False), ("assigned", True, False), ("children", False, True), ("both", True, True)):
        app = application(s, f"Territorial {name}", role, accessParentTerritory=parent, accessChildrenTerritory=children)
        listed = client.get(f"{s.base}/backend/api/config/client/dashboard/applications?size=200").json()["content"]
        where = client.get(f"{s.base}/backend/api/config/client/application/{app}/territories")
        seen[name] = (any(a["id"] == app for a in listed), sorted(t["id"] for t in where.json().get("content", [])) if where.ok else [])
    want = {"neither": (False, []), "assigned": (True, [MENORCA]), "children": (True, [CHILD]), "both": (True, [MENORCA, CHILD])}
    page = s.page()
    page.goto(f"{s.base}/viewer/#/auth/login")
    page.fill("input[name=username]", f"ter-{stamp}")
    page.fill("input[name=password]", s.world.password)
    page.click("form .login-button button")
    page.wait_for_url("**/user/dashboard")
    page.goto(f"{s.base}/viewer/#/user/map/{app}/{CHILD}")
    message = page.get_by_text("No hay capas definidas como base")
    message.first.wait_for()
    shot = s.evidence(page, "territorial-role-child")
    assert seen == want, f"listed and territories: {seen}"
    return f"listed and territories: {seen}; a child missing from the layers: {message.first.inner_text()!r}, {shot}"


def extent_history(s: Stack) -> str:
    page = s.viewer()
    loaded(page)
    back, forward = page.get_by_role("button", name="Vista anterior"), page.get_by_role("button", name="Vista siguiente")
    home = page.locator(".tc-ctl-nav-home-btn")
    assert back.is_disabled() and forward.is_disabled(), "enabled before any move"
    boxes = [b.bounding_box() for b in (home, back, forward)]
    assert boxes[0]["y"] < boxes[1]["y"] < boxes[2]["y"] and len({round(b["x"]) for b in boxes}) == 1, f"not one under the other: {boxes}"

    def move(target) -> list[float]:
        before = page.evaluate(EXTENT)
        target.click()
        page.wait_for_timeout(1500)
        assert page.evaluate(EXTENT) != before, "the map did not move"
        return page.evaluate(EXTENT)

    start = page.evaluate(EXTENT)
    near = move(page.locator(".tc-ctl-nav .tc-ctl-nav-btn-zoomin"))
    again = move(back)
    shot = s.evidence(page, "extent-history")
    assert all(abs(a - b) < 50 for a, b in zip(start, again)) and back.is_disabled(), f"{start} {again}"
    assert all(abs(a - b) < 50 for a, b in zip(near, move(forward))) and forward.is_disabled()
    source = (s.source / "sitmun-viewer/src/app")
    limit = [line.strip() for f in source.rglob("*extent-history*.ts") if "spec" not in f.name for line in f.read_text().splitlines() if re.search(r"= 50\b", line)]
    assert limit, "no limit of 50 in the source"
    return f"under Home, back and forward restore the view; limit: {limit[0]}; {shot}"


def scale_controls(s: Stack) -> str:
    page = s.viewer()
    loaded(page)
    bar = page.locator(".tc-ctl-sb")
    bar.wait_for()
    top = bar.bounding_box()
    seen = {}
    for name in ("tc-ctl-scl", "tc-ctl-ss"):
        control = page.locator(f".{name}")
        if control.count() and control.first.is_visible():
            seen[name] = control.first.bounding_box()
    assert seen, "neither the scale nor the scale selector is on the map"
    assert all(top["y"] + top["height"] <= box["y"] + 1 for box in seen.values()), f"bar {top}, others {seen}"
    return f"the bar is above {sorted(seen)}; {s.evidence(page, 'scale-controls')}"


def embedded(s: Stack) -> str:
    seen = []
    page = s.page("en-US")
    host = "http://otro.localhost:9999/"
    frame = f'<iframe src="{s.base}/viewer/#/embedded-map/2/{MENORCA}/es" width="1000" height="700"></iframe>'
    page.route(host, lambda r: r.fulfill(content_type="text/html", body=f"<!doctype html><h1>Otra web</h1>{frame}"))
    page.goto(host)
    inside = page.frame_locator("iframe")
    inside.get_by_text("Capas disponibles").first.wait_for(state="attached", timeout=60_000)
    page.wait_for_timeout(4000)
    assert not inside.locator("input[name=password]").count() and not inside.locator("a[href*=dashboard], button.language-toolbar-button").count()
    seen.append(f"another site shows it in Spanish with no login: {s.evidence(page, 'embedded-iframe')}")
    app = application(s, "Privada", s.world.roles["read"], appPrivate=True)
    page = s.page()
    page.goto(f"{s.base}/viewer/#/embedded-map/{app}/{MENORCA}/es")
    page.get_by_text("No puede abrir este mapa.").wait_for()
    assert not page.evaluate(EXTENT), "a private application loads its map"
    seen.append(f"a private one: No puede abrir este mapa. {s.evidence(page, 'embedded-private')}")
    return "; ".join(seen)
