"""The first-project guide, followed in the administration as it is written, up to the public viewer."""
from __future__ import annotations

import uuid

from .admin import new_service, pick, signed_in, text
from .stack import Stack
from .viewer import EXTENT, loaded

EXTENT_MENORCA = {"extentMinX": "566000", "extentMaxX": "616000", "extentMinY": "4405000", "extentMaxY": "4440000"}
BASEMAP = "https://www.ign.es/wms-inspire/ign-base"
TOOLS = ("Catálogo de capas", "Selector de mapa base", "Gestor de capas de trabajo", "Información de entidad", "Mapa de situación", "Barra de navegación")


def first_project(s: Stack) -> str:
    from steps import add_in_tab, choose, confirm_dialog, fill, save_form, tool, type_in
    stamp = uuid.uuid4().hex[:6]
    name = {key: f"{key} {stamp}" for key in ("Municipio", "Rol", "Trabajo", "Fondo", "Capa", "Base", "Grupo", "Árbol", "App")}
    page, ctx = signed_in(s)

    def toggle(control: str, on: bool) -> None:
        box = page.locator(f"mat-sidenav-content mat-slide-toggle[formcontrolname={control}] button").first
        if (box.get_attribute("aria-checked") == "true") != on:
            box.click()

    def is_on(control: str) -> bool:
        return page.locator(f"mat-sidenav-content mat-slide-toggle[formcontrolname={control}] button").first.get_attribute("aria-checked") == "true"

    def id_of(table: str, key: str, column: str, value: str) -> int:
        rows = s.sql(f"SELECT {key} FROM {table} WHERE {column} = '{value}'")
        assert len(rows) == 1, f"{table}: {len(rows)} rows named {value}"
        return int(rows[0][0])

    # 1. Territory, role and public user
    ctx.admin("territory/-1/territoryForm")
    assert is_on("blocked"), "a new territory is not blocked"
    type_in(ctx, "name", name["Municipio"])
    type_in(ctx, "code", stamp)
    choose(ctx, "typeId", "Ayuntamiento")
    toggle("blocked", False)
    for control, value in EXTENT_MENORCA.items():
        fill(ctx, control, value)
    fill(ctx, "srs", "EPSG:25831")
    save_form(ctx)
    territory = id_of("stm_territory", "ter_id", "ter_name", name["Municipio"])
    ctx.admin("role/-1/roleForm")
    type_in(ctx, "name", name["Rol"])
    save_form(ctx)
    role = id_of("stm_role", "rol_id", "rol_name", name["Rol"])
    ctx.admin("user/2/userForm")
    ctx.tab("Roles por Territorio")
    tool(ctx, "add_circle_outline").click()
    ctx.settle()
    dialog = page.locator("mat-dialog-container")
    for tab, wanted in (("Rol", name["Rol"]), ("Territorio", name["Municipio"])):
        dialog.get_by_role("tab", name=tab, exact=True).click()
        page.wait_for_timeout(700)
        box = dialog.locator("input:not([type=checkbox]):visible").first
        box.click()
        box.press_sequentially(wanted, delay=20)
        page.wait_for_timeout(700)
        dialog.locator("[role=row]:visible", has_text=wanted).first.locator("input[type=checkbox]").check()
    dialog.locator("button:has(mat-icon:text-is('add_circle_outline'))").last.click()
    ctx.settle()
    save_form(ctx)
    assert s.sql(f"SELECT count(*) FROM stm_usr_conf WHERE uco_userid = 2 AND uco_roleid = {role} AND uco_terid = {territory}") == [["1"]], "public has no role"

    # 2 and 3. Services, and their layers: from the service, and by hand
    new_service(page, ctx, "WMS", s.geoserver + "/geoserver/menorca/wms")
    page.get_by_role("button", name="Obtener detalles del servicio").click()
    confirm_dialog(ctx)
    page.wait_for_timeout(2000)
    fill(ctx, "name", name["Trabajo"])
    save_form(ctx)
    page.wait_for_url("**/service/*/serviceForm")
    ctx.tab("Capas")
    page.get_by_role("button", name="Actualizar capas del servicio").click()
    confirm_dialog(ctx)
    row = page.locator("mat-sidenav-content .ag-center-cols-container [role=row]:has([title='Capa no registrada'])", has_text="zones").first
    row.locator("input[type=checkbox]").check()
    tool(ctx, "add_circle_outline").click()
    page.locator("mat-sidenav-content [title='Pendiente registrar']").first.wait_for()
    save_form(ctx)
    work = id_of("stm_service", "ser_id", "ser_name", name["Trabajo"])
    page.wait_for_timeout(1500)
    layer, enabled, queryable = s.sql(f"SELECT geo_id, NOT geo_blocked, geo_queryact FROM stm_geoinfo WHERE geo_serid = {work}")[0]
    assert (enabled, queryable) == ("t", "f"), f"registered layer: available {enabled}, queryable {queryable}"
    ctx.admin(f"layers/{layer}/layersForm")
    fill(ctx, "name", name["Capa"])
    toggle("queryableFeatureEnabled", True)
    add_in_tab(ctx, "Territorios", name["Municipio"])
    save_form(ctx)

    new_service(page, ctx, "WMS", BASEMAP)
    fill(ctx, "name", name["Fondo"])
    save_form(ctx)
    ctx.admin("layers/-1/layersForm")
    by_hand = "off" if not is_on("availableForClients") else "on"
    assert by_hand == "off", "a layer made by hand is available from the start"
    fill(ctx, "name", name["Base"])
    pick_option(page, "serviceId", name["Fondo"])
    fill(ctx, "joinedLayers", "IGNBaseTodo")
    toggle("availableForClients", True)
    add_in_tab(ctx, "Territorios", name["Municipio"])
    save_form(ctx)

    # 4. Permission group and background
    ctx.admin("layersPermits/-1/layersPermitsForm")
    fill(ctx, "name", name["Grupo"])
    choose(ctx, "type", "Grupo de cartografía")
    add_in_tab(ctx, "Capas", name["Capa"])
    add_in_tab(ctx, "Roles", name["Rol"])
    save_form(ctx)
    ctx.admin("backgroundLayers/-1/backgroundLayersForm")
    assert not is_on("active"), "a new background is active from the start"
    fill(ctx, "name", name["Fondo"])
    toggle("active", True)
    add_in_tab(ctx, "Capas", name["Base"])
    add_in_tab(ctx, "Roles", name["Rol"])
    save_form(ctx)
    group = s.sql(f"SELECT ggi_type FROM stm_backgrd JOIN stm_grp_gi ON ggi_id = bac_ggiid WHERE bac_name = '{name['Fondo']}'")
    assert group == [["F"]], f"group of the background: {group}"

    # 5. Tree
    ctx.admin("trees/-1/treesForm")
    fill(ctx, "name", name["Árbol"])
    choose(ctx, "type", "Cartograf")
    ctx.tab("Estructura del árbol")
    panel = page.locator("mat-sidenav-content mat-card:has(mat-expansion-panel)").first
    for folder in ("Carpeta A", "Carpeta B"):
        page.locator("mat-sidenav-content button:has(mat-icon:text-is('folder'))").first.click()
        ctx.settle(500)
        panel.locator("input[formcontrolname=name]").fill(folder)
        panel.locator("button:has(mat-icon:text-is('save'))").click()
        ctx.settle(500)
        branch = page.locator("mat-tree-node:visible", has_text=folder).first
        branch.hover()
        branch.locator("button[aria-label='Cartografía']").click()
        ctx.settle(500)
        panel.locator("input[formcontrolname=name]").fill(f"Zonas {folder[-1]}")
        expand(panel, "Configuración de cartografía")
        field = panel.locator("input[formcontrolname=cartography]")
        field.click()
        field.press_sequentially(name["Capa"], delay=20)
        page.get_by_role("option").filter(has_text=name["Capa"]).first.click()
        if folder == "Carpeta A":
            expand(panel, "Opciones de visualización")
            for option in ("active", "queryableActive"):
                switch = panel.locator(f"mat-slide-toggle[formcontrolname={option}] button")
                if switch.get_attribute("aria-checked") != "true":
                    switch.click()
        panel.locator("button:has(mat-icon:text-is('save'))").click()
        ctx.settle(500)
    add_in_tab(ctx, "Roles", name["Rol"])
    save_form(ctx)

    # 6. Tools
    for title in TOOLS:
        pick_link(page, ctx, "tasksBasic", title)
        add_in_tab(ctx, "Roles", name["Rol"])
        add_in_tab(ctx, "Territorios", name["Municipio"])
        save_form(ctx)

    # 7. Application
    ctx.admin("application/-1/applicationForm")
    fill(ctx, "name", name["App"])
    choose(ctx, "type", "Aplicación interna")
    fill(ctx, "title", name["App"])
    fill(ctx, "srs", "EPSG:25831")
    for tab, value in (("Roles", name["Rol"]), ("Mapas de fondo", name["Fondo"]), ("Árboles", name["Árbol"])):
        add_in_tab(ctx, tab, value)
    save_form(ctx)
    app = id_of("stm_app", "app_id", "app_name", name["App"])

    # 8. The public viewer
    page = s.page()
    asked: list[str] = []
    page.on("response", lambda r: asked.append(r.url) if r.ok and "GetMap" in r.url else None)
    page.goto(f"{s.base}/viewer/#/public/dashboard")
    page.get_by_text(name["App"]).first.wait_for()
    page.goto(f"{s.base}/viewer/#/public/map/{app}/{territory}")
    page.wait_for_selector(".tc-map", timeout=60_000)
    loaded(page)
    for _ in range(30):
        if any("IGNBaseTodo" in url for url in asked) and any("zones" in url for url in asked):
            break
        page.wait_for_timeout(1000)
    page.wait_for_timeout(1500)
    extent = page.evaluate(EXTENT)
    centre = ((extent[0] + extent[2]) / 2, (extent[1] + extent[3]) / 2)
    toc = text(page.locator("#tc-slot-toc"))
    shot = s.evidence(page, "smoke-first-project")
    assert abs(centre[0] - 591000) < 3000 and abs(centre[1] - 4422500) < 3000, f"the map opens at {centre}"
    assert "Carpeta A" in toc and "Carpeta B" in toc, toc
    assert any("IGNBaseTodo" in url for url in asked) and any("zones" in url for url in asked), f"drawn: {asked[:4]}"
    for control in ("nav", "nav-home-btn", "bms", "ovmap"):
        if not page.locator(f".tc-ctl-{control}").count():
            raise AssertionError(f"no {control} control in the map")
    return f"application {app} on territory {territory} opens at {centre} with its background, tree and layer; {shot}"


def expand(panel, title: str) -> None:
    """Open a folded section, which stays open from one node to the next."""
    header = panel.locator("mat-expansion-panel-header", has_text=title)
    if header.get_attribute("aria-expanded") != "true":
        header.click()


def pick_option(page, control: str, option: str) -> None:
    """A choice of a list, or of a field that searches as you type."""
    field = page.locator(f"mat-sidenav-content [formcontrolname={control}]").first
    field.click(force=True)
    if field.evaluate("e => e.tagName") == "INPUT":
        field.press_sequentially(option, delay=20)
    page.get_by_role("option").filter(has_text=option).first.click()


def pick_link(page, ctx, route: str, name: str) -> None:
    """Open the form of the element with exactly this name."""
    from steps import search
    ctx.admin(route)
    page.locator(".ag-center-cols-container .ag-row").first.wait_for()
    search(ctx, name)
    page.locator("mat-sidenav-content [role=row]").get_by_role("link", name=name, exact=True).first.click()
    ctx.settle()
