"""The administration forms."""
from __future__ import annotations

import re
import uuid

from .stack import MENORCA, WFS_URL, Stack

WMTS = "https://www.ign.es/wmts/ign-base"


def text(target) -> str:
    return re.sub(r"\s*\n\s*", " | ", target.inner_text())


def columns(page) -> list[str]:
    """The headers of the visible table."""
    return page.evaluate("""() => [...document.querySelectorAll('mat-sidenav-content .ag-header-cell')]
        .filter(e => e.offsetParent && e.innerText.trim()).map(e => e.innerText.trim())""")


def icon(page, name: str):
    return page.locator(f"mat-sidenav-content button:visible:has(:text-is('{name}'))").first


def signed_in(s: Stack):
    """An administrator's page and its helper from the screenshots tool."""
    page = s.page()
    ctx, login = s.ctx(page)
    login()
    page.set_default_timeout(15_000)
    return page, ctx


def pick(page, ctx, route: str, name: str) -> None:
    """Select the only row of a list that has this name."""
    ctx.admin(route)
    page.locator(".ag-center-cols-container .ag-row").first.wait_for()  # a search typed before the rows arrive is lost
    page.locator("mat-sidenav-content input[type=text]:visible").first.press_sequentially(name)
    row = page.locator(".ag-center-cols-container .ag-row", has_text=name)
    row.first.wait_for()
    assert row.count() == 1, f"{route}: {row.count()} rows named {name}"
    row.locator(".ag-checkbox-input").first.click()


def duplicate(s: Stack) -> str:
    w, stamp = s.world, uuid.uuid4().hex[:6]
    service = s.service(f"Dup servicio {stamp}")
    assert s.row("service", service, "TRAZA", "t", "WMS").status_code == 201
    layer = s.layer(w, f"Dup capa {stamp}", service, ["zones"], "write")
    s.fields(layer, nom={"show": True, "edit": False})
    s.create("cartography-styles", name="border", title="T", description="D", defaultStyle=True, cartography=s.ref("cartographies", layer))
    role = s.create("roles", name=f"Dup rol {stamp}")
    user = s.create("users", username=f"dup-{stamp}", password=w.password, administrator=False, blocked=False)
    s.create("user-configurations", user=s.ref("users", user), role=s.ref("roles", role), territory=s.ref("territories", MENORCA),
             appliesToChildrenTerritories=False)
    s.link("tasks", int(s.sql("SELECT min(tas_id) FROM stm_task WHERE tas_tuiid IS NOT NULL")[0][0]), "roles", s.ref("roles", role))
    app = s.create("applications", name=f"Dup aplicación {stamp}", title="Dup", type="I", srs="EPSG:25831", appPrivate=False)
    s.create("application-parameters", name="p", value="v", type="MOBILE", application=s.ref("applications", app))
    s.link("applications", app, "availableRoles", s.ref("roles", role))
    kind = s.sql(f"SELECT ter_typid FROM stm_territory WHERE ter_id = {MENORCA}")[0][0]
    territory = s.create("territories", name=f"Dup territorio {stamp}", code=stamp, blocked=False, type=s.ref("territory-types", int(kind)))
    s.create("user-configurations", user=s.ref("users", user), role=s.ref("roles", role), territory=s.ref("territories", territory),
             appliesToChildrenTerritories=False)
    # list, name, table with the element, its id and name columns, and the tables with its rows and whether the copy gets them
    elements = [
        ("service", f"Dup servicio {stamp}", service, "stm_service", "ser_id", "ser_name", [("stm_par_ser", "pse_serid", 1), ("stm_geoinfo", "geo_serid", 0)]),
        ("layers", f"Dup capa {stamp}", layer, "stm_geoinfo", "geo_id", "geo_name",
         [("stm_par_gi", "pgi_giid", 1), ("stm_sty_gi", "sgi_giid", 1), ("stm_avail_gi", "agi_giid", 1)]),
        ("role", f"Dup rol {stamp}", role, "stm_role", "rol_id", "rol_name", [("stm_usr_conf", "uco_roleid", 1), ("stm_rol_tsk", "rts_roleid", 1), ("stm_app_rol", "aro_roleid", 1)]),
        ("user", f"dup-{stamp}", user, "stm_user", "use_id", "use_user", [("stm_usr_conf", "uco_userid", 1)]),
        ("application", f"Dup aplicación {stamp}", app, "stm_app", "app_id", "app_name", [("stm_par_app", "pap_appid", 1), ("stm_app_rol", "aro_appid", 1)]),
        ("territory", f"Dup territorio {stamp}", territory, "stm_territory", "ter_id", "ter_name", [("stm_usr_conf", "uco_terid", 1)]),
    ]
    page, ctx = signed_in(s)
    done, wrong = [], []

    def count(table: str, column: str, id_: int) -> int:
        return int(s.sql(f"SELECT count(*) FROM {table} WHERE {column} = {id_}")[0][0])

    for route, name, id_, table, key, label, rows in elements:
        before = {t: count(t, c, id_) for t, c, _ in rows}
        try:
            pick(page, ctx, route, name)
            icon(page, "content_copy").click()
            page.wait_for_url(re.compile(rf"/-1/.*/{id_}$"))
            ctx.settle()
            if route == "layers":  # only the rows of the opened tabs are copied, as the page says
                for tab in ("Territorios", "Información de la feature", "Estilos"):
                    ctx.tab(tab)
                    page.locator(".mat-mdc-tab-body-active .ag-center-cols-container .ag-row").first.wait_for()
            assert not s.sql(f"SELECT 1 FROM {table} WHERE {label} LIKE '%{name}' AND {key} <> {id_}"), "the copy exists before Guarda"
            if route == "user":
                page.locator("[formcontrolname=newPassword]").first.fill(w.password)
            page.get_by_role("button", name="Guarda").first.click()
            page.wait_for_url(re.compile(r"/[1-9]\d*/\w+Form$"))
            copy = int(re.search(r"/(\d+)/\w+Form$", page.url)[1])
            want = {t: before[t] if copied else 0 for t, _, copied in rows}
            for _ in range(20):  # the rows are created one by one after the copy
                page.wait_for_timeout(500)
                got = {t: count(t, c, copy) for t, c, _ in rows}
                if got == want:
                    break
            after = {t: count(t, c, id_) for t, c, _ in rows}
            if got != want or after != before:
                wrong.append(f"{route}: copy {got}, original {before} -> {after}")
            done.append(f"{route} {got}")
        except Exception as reason:  # one broken element must not hide the others
            wrong.append(f"{route}: {str(reason)[:200]} {s.evidence(page, f'duplicate-{route}')}")
    assert not wrong, "; ".join(wrong)
    return "; ".join(done)


def permission_access(s: Stack) -> str:
    w = s.world
    page, ctx = signed_in(s)
    ctx.admin(f"layersPermits/{w.groups['write']}/layersPermitsForm")
    ctx.tab("Roles")
    row = page.locator(".ag-row:visible", has_text="Validación write")
    assert "Lectura y escritura" in row.inner_text(), row.inner_text()
    icon(page, "add_circle_outline").click()
    dialog = page.locator("mat-dialog-container")
    dialog.locator("input[type=text]:visible").first.fill(s.api("GET", f"roles/{w.roles['read']}").json()["name"])
    dialog.locator(".ag-center-cols-container .ag-row", has_text="Validación read").first.locator(".ag-checkbox-input").first.click()
    dialog.locator("button[aria-label=Añadir]").click()
    ctx.settle()
    added = page.locator(".ag-row:visible", has_text="Validación read").inner_text()
    shot = s.evidence(page, "permission-access")
    assert "Lectura" in added and "escritura" not in added, f"added role: {added}"
    return f"{columns(page)}; Lectura y escritura for one, Lectura for the role just added; {shot}"


def role_tabs(s: Stack) -> str:
    page, ctx = signed_in(s)
    seen = []
    for tab, want in (("Permisos", ["Nombre", "Tipo"]), ("Árboles", ["Nombre", "Descripción"])):
        ctx.admin("role/1/roleForm")
        ctx.tab(tab)
        assert columns(page) == want, f"{tab}: {columns(page)}"
        assert not icon(page, "add_circle_outline").count() and not icon(page, "delete").count(), f"{tab} can add or remove"
        page.locator(".ag-row:visible a, .ag-row:visible button").first.click()
        page.wait_for_url(re.compile("layersPermitsForm|treesForm"))
        seen.append(f"{tab} {want}, a name opens {page.url.split('#')[1]}")
    return "; ".join(seen)


def user_roles(s: Stack) -> str:
    page, ctx = signed_in(s)
    user = s.sql(f"SELECT use_id FROM stm_user WHERE use_user = '{s.world.users['read']}'")[0][0]
    ctx.admin(f"user/{user}/userForm")
    ctx.tab("Roles por Territorio")
    assert "Tipo de territorio" in columns(page), columns(page)
    head = page.locator(".ag-header-cell:visible", has_text="Tipo de territorio")
    head.locator(".ag-header-cell-label").click()
    page.wait_for_timeout(400)
    sort = head.get_attribute("aria-sort")
    filters = head.locator(".ag-header-cell-menu-button, .ag-header-cell-filter-button").count()
    assert sort in ("ascending", "descending") and filters, f"sort {sort}, filter buttons {filters}"
    return f"{columns(page)}; the column sorts ({sort}) and filters"


def new_service(page, ctx, kind: str, url: str) -> None:
    from steps import choose, fill
    ctx.admin("service/-1/serviceForm")
    fill(ctx, "name", "Nombre escrito")
    choose(ctx, "type", kind)
    fill(ctx, "serviceURL", url)
    page.wait_for_timeout(500)


def service_details(s: Stack) -> str:
    page, ctx = signed_in(s)
    seen, wrong = [], []
    for kind, url in (("WMS", s.geoserver + "/geoserver/menorca/wms"), ("WFS", s.geoserver + WFS_URL), ("WMTS", WMTS)):
        new_service(page, ctx, kind, url)
        button = page.get_by_role("button", name="Obtener detalles del servicio")
        if not button.count():
            wrong.append(f"{kind}: no button")
            continue
        button.click()
        dialog = page.locator("mat-dialog-container")
        dialog.wait_for()
        assert "Peligro" in dialog.inner_text(), dialog.inner_text()
        dialog.locator("button", has_text="check").click()
        ctx.settle(2000)
        name = page.locator("[formcontrolname=name]").first.input_value()
        about = page.locator("[formcontrolname=description]").first.input_value()
        shot = s.evidence(page, f"service-details-{kind}")
        seen.append(f"{kind}: name {name!r}, description {about[:40]!r}, {shot}")
        if name == "Nombre escrito" or not name:
            wrong.append(f"{kind}: name {name!r}")
    assert not wrong, "; ".join(wrong) + " | " + "; ".join(seen)
    return "; ".join(seen)


def service_proxy_options(s: Stack) -> str:
    from steps import choose
    page, ctx = signed_in(s)
    new_service(page, ctx, "WFS", s.geoserver + WFS_URL)
    order = page.locator("mat-sidenav-content [formcontrolname]").evaluate_all("e => e.map(x => x.getAttribute('formcontrolname'))")
    want = ["authenticationMode", "acceptPost", "allowTransaction", "formPostUpstream"]
    assert [c for c in order if c in want] == want, order
    choose(ctx, "acceptPost", "Todos")
    switch = page.locator("[formcontrolname=allowTransaction] button[role=switch]")
    switch.click()
    assert switch.get_attribute("aria-checked") == "true"
    choose(ctx, "type", "WMS")
    assert not page.locator("[formcontrolname=acceptPost]:visible").count(), "a WMS service offers Aceptar POST"
    choose(ctx, "type", "WFS")
    post, checked = page.locator("[formcontrolname=acceptPost]").inner_text().strip(), switch.get_attribute("aria-checked")
    assert post == "No" and checked == "false", f"after changing the type: Aceptar POST {post}, Transaction {checked}"
    return f"three options under the authentication; after WFS -> WMS -> WFS: Aceptar POST {post}, Permitir Transaction {checked}"


def service_load(s: Stack) -> str:
    page, ctx = signed_in(s)
    seen = []
    for kind, url, tab, button, name in (
            ("WMS", s.geoserver + "/geoserver/menorca/wms", "Capas", "Obtener capas del servicio", "zones"),
            ("WFS", s.geoserver + WFS_URL, "Tipos de entidad", "Obtener tipos de entidad del servicio", "zones"),
            ("WMTS", WMTS, "Capas", "Obtener capas del servicio", "IGNBaseTodo")):
        new_service(page, ctx, kind, url)
        ctx.tab(tab)
        page.get_by_role("button", name=button).click()
        dialog = page.locator("mat-dialog-container")
        page.wait_for_timeout(500)
        if dialog.count():
            dialog.locator("button", has_text="check").click()
        page.locator(".ag-center-cols-container .ag-row:visible", has_text=name).first.wait_for()
        seen.append(f"{kind}: {tab}, {button}, {page.locator('.ag-center-cols-container .ag-row:visible').count()} rows; {s.evidence(page, f'service-load-{kind}')}")
    service = s.service(f"WFS guardado {uuid.uuid4().hex[:6]}", "WFS")
    ctx.admin(f"service/{service}/serviceForm")
    ctx.tab("Tipos de entidad")
    assert page.get_by_role("button", name="Actualizar tipos de entidad del servicio").count(), "no update button on a saved WFS"
    return "; ".join(seen)
