"""Images that need a service with editable features and several styles, about an example map of lighthouses.

No public service allows editing, so shots.py takes them only with --geoserver, the GeoServer of
tools/validation. The first step creates the records; the steps after it use them.
"""
from __future__ import annotations

import json
import secrets

from lib import Ctx, shot
from steps import open_section, search, table_rows, tool_panel

TERRITORY, BACKGROUND = 3, 10  # Menorca, and a background map of the showcase available there
NAMESPACE = "xmlns(menorca,http://sitmun.validation/menorca)"
FAROS, ZONAS = "Faros de Menorca", "Zonas de Menorca"
FIELDS = {"codi": ("Código", True, False), "nom": ("Nombre", True, True), "alcada": ("Altura (m)", True, True),
          "revisat": ("Última revisión", True, True), "secret": ("Nota interna", False, False)}
ID: dict[str, int] = {}
USER = {"name": "editora", "password": secrets.token_hex(12)}


def api(c: Ctx, method: str, path: str, data=None, kind: str = "application/json", existing: bool = False):
    answer = c.page.request.fetch(f"{c.base}/backend/api/{path}", method=method,
                                  data=data if isinstance(data, str) else json.dumps(data) if data else None,
                                  headers={"x-sitmun-client": "admin", "content-type": kind})
    assert answer.ok or (existing and answer.status == 409), f"{method} {path}: {answer.status} {answer.text()[:300]}"
    return answer


def create(c: Ctx, path: str, **data) -> int:
    id_ = api(c, "POST", path, data).headers["location"].rstrip("/").rsplit("/", 1)[1]
    return int(id_) if id_.isdigit() else 0


def link(c: Ctx, path: str, id_: int, relation: str, *targets: str) -> None:
    api(c, "POST", f"{path}/{id_}/{relation}", "\n".join(targets), "text/uri-list")


def made_before(c: Ctx) -> bool:
    """Read the ids of the records of an earlier run, and give the user and the services this run's passwords."""
    names = {"wms": ("services", "name", "Señales marítimas (WMS)"), "wfs": ("services", "name", "Señales marítimas (WFS)"),
             "role": ("roles", "name", "Mantenimiento de señales marítimas"), "user": ("users", "username", USER["name"]),
             "group": ("cartography-groups", "name", "Señales marítimas"), "tree": ("trees", "name", "Señales marítimas"),
             "app": ("applications", "name", "Señales marítimas"), "faros": ("cartographies", "name", FAROS),
             "zonas": ("cartographies", "name", ZONAS)}
    for key, (path, field, value) in names.items():
        rows = next(iter(api(c, "GET", f"{path}?size=2000").json().get("_embedded", {"": []}).values()))
        found = [row for row in rows if row.get(field) == value]
        if not found:
            return False
        ID[key] = found[0].get("id") or int(found[0]["_links"]["self"]["href"].split("{")[0].rsplit("/", 1)[1])
    api(c, "PATCH", f"users/{ID['user']}", {"password": USER["password"]}, "application/merge-patch+json")
    for key in ("wms", "wfs"):  # GeoServer may have a new password too
        api(c, "PATCH", f"services/{ID[key]}", {"password": c.geoserver_password}, "application/merge-patch+json")
    return True


@shot
def example_records(c: Ctx) -> None:
    """Create the services, layers, permission, user and application (setup, no images)."""
    def ref(path: str, id_: int) -> str:
        return f"{c.base}/backend/api/{path}/{id_}"

    if made_before(c):
        grant_controls(c, ref)
        return
    login = {"authenticationMode": "HTTP Basic authentication", "user": "admin", "password": c.geoserver_password,
             "isProxied": True, "blocked": False}
    wms = ID["wms"] = create(c, "services", name="Señales marítimas (WMS)", type="WMS",
                             serviceURL=f"{c.geoserver}/geoserver/menorca/wms", **login)
    wfs = ID["wfs"] = create(c, "services", name="Señales marítimas (WFS)", type="WFS",
                             serviceURL=f"{c.geoserver}/geoserver/menorca/wfs", acceptPost="AUTHENTICATED", allowTransaction=True, **login)
    create(c, "service-parameters", name="NAMESPACES", value=NAMESPACE, type="WFS", use="REQUEST", rule="FIXED", service=ref("services", wfs))
    for name, value, kind, use, rule, allowed in (
            ("TILED", "true", "WMS", "REQUEST", "FIXED", None),
            ("FORMAT", "image/png", "WMS", "REQUEST", "DEFAULT", {"type": "enum", "values": [{"value": v, "label": v} for v in ("image/png", "image/jpeg")]}),
            ("CQL_FILTER", "codi <> 'Z9'", "WMS", "REQUEST", "FIXED", None)):
        create(c, "service-parameters", name=name, value=value, type=kind, use=use, rule=rule, service=ref("services", wms),
               allowed=json.dumps(allowed) if allowed else None)

    role = ID["role"] = create(c, "roles", name="Mantenimiento de señales marítimas")
    reader = ID["reader"] = create(c, "roles", name="Consulta de señales marítimas")
    user = ID["user"] = create(c, "users", username=USER["name"], password=USER["password"], firstName="Joana", lastName="Pons",
                               administrator=False, blocked=False)
    create(c, "user-configurations", user=ref("users", user), role=ref("roles", role), territory=ref("territories", TERRITORY),
           appliesToChildrenTerritories=False)
    group = ID["group"] = create(c, "cartography-groups", name="Señales marítimas", type="C")
    for id_, access in ((role, "readWrite"), (reader, "read")):
        create(c, "cartography-group-roles", permission=ref("cartography-groups", group), role=ref("roles", id_), access=access)

    app = ID["app"] = create(c, "applications", name="Señales marítimas", title="Señales marítimas", type="I", srs="EPSG:25831", appPrivate=False)
    tree = ID["tree"] = create(c, "trees", name="Señales marítimas", type="cartography")
    folder = create(c, "tree-nodes", name="Costa", type="folder", order=1, tree=ref("trees", tree))
    create(c, "application-trees", application=ref("applications", app), tree=ref("trees", tree), order=1)
    create(c, "application-backgrounds", application=ref("applications", app), background=ref("backgrounds", BACKGROUND), order=1)
    link(c, "applications", app, "availableRoles", ref("roles", role))
    link(c, "trees", tree, "availableRoles", ref("roles", role))
    background = api(c, "GET", f"backgrounds/{BACKGROUND}/cartographyGroup").json()["_links"]["self"]["href"].rstrip("/").rsplit("/", 1)[1]
    create(c, "cartography-group-roles", permission=ref("cartography-groups", int(background)), role=ref("roles", role), access="read")

    def layer(key: str, name: str, service: int, layers: list[str]) -> int:
        id_ = ID[key] = create(c, "cartographies", name=name, layers=layers, service=ref("services", service), blocked=False,
                               queryableFeatureAvailable=True, queryableFeatureEnabled=True)
        create(c, "cartography-availabilities", cartography=ref("cartographies", id_), territory=ref("territories", TERRITORY))
        link(c, "cartography-groups", group, "members", ref("cartographies", id_))
        return id_

    faros = layer("faros", FAROS, wfs, ["menorca:faros"])
    for order, (name, (label, show, edit)) in enumerate(FIELDS.items(), 1):
        create(c, "cartography-parameters", name=name, value=label, order=order, type="INFO", options={"show": show, "edit": edit},
               cartography=ref("cartographies", faros))
    zonas = layer("zonas", ZONAS, wms, ["zones"])
    for name, title, default in (("label", "Con etiqueta", True), ("border", "Contorno", False)):
        create(c, "cartography-styles", name=name, title=title, defaultStyle=default, cartography=ref("cartographies", zonas))
    for order, (name, id_, style) in enumerate(((FAROS, faros, None), (ZONAS, zonas, None), (f"{ZONAS} (contorno)", zonas, "border")), 1):
        create(c, "tree-nodes", name=name, type="cartography", order=order, loadData=False, active=False, queryableActive=True,
               tree=ref("trees", tree), parent=ref("tree-nodes", folder), cartography=ref("cartographies", id_), style=style)
    grant_controls(c, ref)


def grant_controls(c: Ctx, ref) -> None:
    """Give the example role every basic control on the territory."""
    tasks = api(c, "GET", "tasks?size=500&projection=view").json()["_embedded"]["tasks"]
    for task in tasks:
        if task.get("uiId"):  # every basic control
            link(c, "tasks", task["id"], "roles", ref("roles", ID["role"]))
            api(c, "POST", "task-availabilities", {"task": ref("tasks", task["id"]), "territory": ref("territories", TERRITORY)}, existing=True)


# --- Administrator ---------------------------------------------------------------------------

def tab_card(c: Ctx):
    """The open tab with its table, without the empty page below."""
    return c.page.locator("mat-sidenav-content")


@shot
def example_admin(c: Ctx) -> None:
    p = c.page
    c.admin(f"layers/{ID['zonas']}/layersForm")
    c.tab("Estilos")
    c.save("capas-estilos", tab_card(c))

    c.admin(f"layers/{ID['faros']}/layersForm")
    c.tab("Información de la feature")
    c.save("capas-campos", tab_card(c))

    c.admin(f"layers/{ID['zonas']}/layersForm")
    c.tab("Información general")
    p.locator("[formcontrolname=joinedLayers]").first.fill("zones,zonas_antiguas")
    p.locator("[formcontrolname=joinedLayers]").first.blur()
    notice = p.get_by_test_id("unpublished-layers-warning")
    notice.wait_for()
    names = p.locator("mat-form-field:has([formcontrolname=joinedLayers])").first
    top, end = names.bounding_box(), notice.bounding_box()
    c.mark(notice)
    c.save("capas-nombre-no-publicado", clip={"x": top["x"] - 12, "y": top["y"] - 12, "width": top["width"] + 24,
                                             "height": end["y"] + end["height"] - top["y"] + 24})

    c.admin(f"service/{ID['wfs']}/serviceForm")
    options = p.locator("mat-form-field:has([formcontrolname=acceptPost])"), p.locator("[formcontrolname=allowTransaction]")
    options[1].scroll_into_view_if_needed()
    c.highlight(*options)
    c.save("servicios-peticiones-proxy", p.locator("mat-sidenav-content mat-card:has([formcontrolname=acceptPost])").first)

    c.admin(f"service/{ID['wms']}/serviceForm")
    c.tab("Parámetros de configuración")
    rows = p.locator("mat-sidenav-content .ag-center-cols-container .ag-row:visible")
    rows.first.wait_for()
    c.save("servicios-parametros", tab_card(c))

    c.admin(f"trees/{ID['tree']}/treesForm")
    c.tab("Estructura del árbol")
    p.locator("mat-tree-node:visible").filter(has_text="Costa").first.locator("button").first.click()
    p.locator("mat-tree-node:visible").filter(has_text="(contorno)").first.get_by_text("(contorno)").click()
    p.locator("mat-expansion-panel-header", has_text="Configuración de cartografía").first.wait_for()
    if p.locator("mat-expansion-panel-header", has_text="Configuración de cartografía").first.get_attribute("aria-expanded") != "true":
        p.locator("mat-expansion-panel-header", has_text="Configuración de cartografía").first.click()
    style = p.locator("mat-form-field:has([formcontrolname=style])").first
    style.get_by_text("border").or_(style.get_by_text("Contorno")).first.wait_for()
    style.scroll_into_view_if_needed()
    c.highlight(style)
    c.save("arboles-nodo-estilo", c.content)

    c.admin(f"layersPermits/{ID['group']}/layersPermitsForm")
    c.tab("Roles")
    c.save("permisos-roles", tab_card(c))

    c.admin(f"user/{ID['user']}/userForm")
    c.tab("Roles por Territorio")
    c.save("usuarios-roles-territorio", tab_card(c))

    c.admin("layers")
    search(c, FAROS)
    row = table_rows(c).filter(has_text=FAROS).first
    row.locator("input[type=checkbox]").check()
    c.highlight(p.locator("mat-sidenav-content button:visible:has(mat-icon:text-is('content_copy'))"))
    c.save("general-duplicar", tab_card(c))


# --- Viewer ----------------------------------------------------------------------------------

def sign_in(c: Ctx):
    """The example map, open in a page of its own as the example user."""
    page = c.page.context.browser.new_context(viewport=c.page.viewport_size, locale="es-ES").new_page()
    page.goto(f"{c.base}/viewer/")
    page.evaluate("localStorage.setItem('language', 'es')")
    page.goto(f"{c.base}/viewer/#/auth/login")
    page.reload()
    page.fill("input[name=username]", USER["name"])
    page.fill("input[name=password]", USER["password"])
    with page.expect_response(lambda r: r.url.endswith("/backend/api/account") and r.ok):
        page.click("form .login-button button")
    page.goto(f"{c.base}/viewer/#/user/map/{ID['app']}/{TERRITORY}")
    page.wait_for_function("() => { const m = window.TC && TC.Map.get(document.querySelector('.tc-map')); return m && m.isLoaded; }",
                           timeout=90000)
    viewer = Ctx(page, c.base, c.password, c.only)
    viewer.written = c.written
    viewer.drawn()
    page.locator("h1.tc-panel-tab[title='Capas']").click()
    page.wait_for_timeout(1500)
    return viewer


def load(v: Ctx, name: str) -> None:
    leaf = v.page.locator("li.tc-ctl-lcat-leaf").filter(has=v.page.get_by_text(name, exact=True)).first
    leaf.locator("input.sitmun-lcat-leaf-load").evaluate("box => box.click()")
    v.page.wait_for_timeout(2000)
    v.drawn()


@shot
def example_styles(c: Ctx) -> None:
    """The same layer with its default style and with the style of a tree node."""
    for name, image in ((ZONAS, "capas-estilo-por-defecto"), (f"{ZONAS} (contorno)", "capas-estilo-nodo")):
        v = sign_in(c)
        load(v, name)
        v.center(4.10, 39.95, 60)
        v.save(image, clip={"x": 80, "y": 330, "width": 920, "height": 560})
        v.page.context.close()


def more(v: Ctx, name: str):
    """The row of a loaded layer, with its other tools open."""
    open_section(v, "tc-ctl-wlm")
    row = v.page.locator("li.tc-ctl-wlm-elm").filter(has_text=name).first
    row.locator("sitna-button.tc-ctl-wlm-btn-more").click()
    v.page.wait_for_timeout(600)
    return row


@shot
def example_wfs_query(c: Ctx) -> None:
    v = sign_in(c)
    p = v.page
    load(v, FAROS)
    v.center(4.10, 39.95, 60)
    more(v, FAROS).locator("sitna-button.tc-ctl-wfsquery-btn-open").click()
    dialog = p.locator(".tc-ctl-wfsquery-dialog")
    field = dialog.locator("select").filter(has=p.locator("option[value=alcada]")).first
    field.wait_for(state="attached", timeout=60000)
    field.select_option("alcada")
    value = dialog.locator(".tc-ctl-wfsquery-value input:visible").first
    value.fill("13")
    dialog.locator(".tc-ctl-wfsquery-value sitna-button:visible").first.click()
    p.wait_for_timeout(800)
    v.save("basicas-wfs-query-condiciones", p.locator(".tc-modal-window:visible").first)
    dialog.locator(".tc-ctl-wfsquery-btn-launch").click()
    p.locator(".tc-ctl-rpanel-table table.tc-table").wait_for(timeout=90000)
    v.drawn()
    v.save("basicas-wfs-query-resultado", clip={"x": 0, "y": 64, "width": 1440, "height": 760})
    p.context.close()


@shot
def example_wfs_edit(c: Ctx) -> None:
    v = sign_in(c)
    p = v.page
    load(v, FAROS)
    p.locator("h1.tc-panel-tab[title='Capas']").click()
    p.mouse.click(40, 148)  # tools button
    p.wait_for_timeout(1500)
    edit = tool_panel(v, "tc-ctl-edit, .tc-left-panel #tc-slot-wfsedit")
    edit.locator("select.tc-ctl-wfsedit-layer-sel").select_option(label=FAROS)
    edit.locator(".tc-ctl-wfsedit-edit").wait_for(timeout=30000)
    at = v.center(4.2667, 39.9970, 10)  # Far de Favàritx
    edit.locator(".tc-ctl-edit-btn-modify").click()
    p.mouse.click(at["x"], at["y"])
    edit.locator("tr[data-attribute-name] input").first.wait_for(timeout=30000)
    p.wait_for_timeout(1000)
    v.save("basicas-wfs-edit", clip={"x": 0, "y": 64, "width": 1100, "height": 860})
    p.context.close()
