"""The layer form: names, fields and styles."""
from __future__ import annotations

import uuid

import requests

from .admin import WMTS, columns, icon, new_service, signed_in, text
from .stack import Stack
from .styles import styled, tick


def warning(page) -> str:
    """The warning under the layer names, or nothing. It arrives after the capabilities."""
    page.wait_for_timeout(2500)
    found = page.get_by_text("El servicio no publica estos nombres de capa")
    return found.first.inner_text() if found.count() else ""


def unknown_name(s: Stack) -> str:
    """The admin warns and still saves; the viewer says which names are missing and asks for the others."""
    stamp = uuid.uuid4().hex[:6]
    page, ctx = signed_in(s)
    seen = []
    for proxied in (False, True):
        title = f"Falta un nombre {'con' if proxied else 'sin'} proxy {stamp}"
        _, layer = styled(s, title, ["zones", "noexiste"], proxied=proxied)
        ctx.admin(f"layers/{layer}/layersForm")
        shown = warning(page)
        assert "noexiste" in shown and "zones" not in shown, f"admin warning: {shown!r}"
        page.locator("[formcontrolname=joinedLayers]").first.fill("zones,noexiste,tampoco")
        page.get_by_role("button", name="Guarda").first.click()
        ctx.settle(1500)
        names = s.api("GET", f"cartographies/{layer}").json()["layers"]
        assert names == ["zones", "noexiste", "tampoco"], f"saved names: {names}"
        view = s.viewer()
        answers = []
        view.on("response", lambda r: answers.append(r.status) if "getmap" in r.url.lower() and "zones" in r.url else None)
        tick(view, title)
        toast = view.locator(".tc-toast", has_text="no publica")
        toast.first.wait_for(state="attached")
        said = text(toast.first)
        view.wait_for_timeout(2500)
        shot = s.evidence(view, f"unknown-name-{'proxy' if proxied else 'direct'}")
        view.context.close()
        want = 403 if proxied else 200  # the proxy only accepts GetMap with every name of the layer
        assert answers and set(answers) == {want}, f"proxied {proxied}: GetMap answered {answers}, documented {want}; {shot}"
        seen.append(f"{'proxied' if proxied else 'direct'}: {said!r}, GetMap answered {answers}, {shot}")
    down = s.service(f"Caído {stamp}", url="http://localhost:9/wms")
    layer = s.layer(s.world, f"Servicio caído {stamp}", down, ["zones"])
    ctx.admin(f"layers/{layer}/layersForm")
    assert not warning(page), "a service that does not answer shows the warning"
    return "; ".join(seen) + "; no warning when the service does not answer"


def field_rows(s: Stack) -> str:
    service = s.service(f"Campos {uuid.uuid4().hex[:6]}", "WFS")
    layer = s.layer(s.world, f"Campos {service}", service, ["menorca:faros"], "write")
    page, ctx = signed_in(s)
    ctx.admin(f"layers/{layer}/layersForm")
    ctx.tab("Información de la feature")
    want = ["Nombre", "Etiqueta (es)", "Mostrar", "Editar", "Formato", "Opciones de formato", "Orden"]
    assert columns(page) == want, columns(page)
    page.get_by_role("button", name="Cargar propiedades del servicio").click()
    page.locator("mat-dialog-container button", has_text="check").click()
    rows = page.locator(".ag-center-cols-container .ag-row:visible")
    rows.first.wait_for()

    def boxes(name: str) -> tuple[bool, bool]:
        row = rows.filter(has=page.locator("[col-id=name]", has_text=name))
        return tuple(row.locator(f"[col-id={box}] input").is_checked() for box in ("show", "edit"))

    def click(name: str, box: str) -> None:
        rows.filter(has=page.locator("[col-id=name]", has_text=name)).locator(f"[col-id={box}] input").click()
        page.wait_for_timeout(300)

    assert boxes("nom") == (True, False) and boxes("geom") == (False, False), f"new rows: nom {boxes('nom')}, geom {boxes('geom')}"
    click("codi", "show")
    click("codi", "edit")
    assert boxes("codi") == (True, True), f"Editar does not tick Mostrar: {boxes('codi')}"
    click("codi", "show")
    assert boxes("codi") == (False, False), f"clearing Mostrar does not clear Editar: {boxes('codi')}"
    assert "http://sitmun.validation/menorca" in ctx.content.inner_text(), "no namespace on the tab"
    return f"columns {want}; new rows shown, the geometry not; the two boxes follow each other; namespace shown; {s.evidence(page, 'field-rows')}"


def fields_no_proxy(s: Stack) -> str:
    """Without a proxy the service answers the browser itself, with every field."""
    w, stamp = s.world, uuid.uuid4().hex[:6]
    service = s.service(f"Campos directos {stamp}", isProxied=False)
    layer = s.layer(w, f"Campos directos {stamp}", service, ["faros"])
    s.fields(layer, nom={"show": True, "edit": False}, secret={"show": False, "edit": False})
    params = {"SERVICE": "WMS", "VERSION": "1.3.0", "REQUEST": "GetFeatureInfo", "LAYERS": "faros", "QUERY_LAYERS": "faros", "STYLES": "",
              "CRS": "EPSG:25831", "BBOX": "560000,4400000,630000,4445000", "WIDTH": 100, "HEIGHT": 100, "I": 50, "J": 50, "BUFFER": 100,
              "FEATURE_COUNT": 5, "INFO_FORMAT": "application/json"}
    direct = requests.get(s.geoserver + "/geoserver/menorca/wms", params=params, timeout=30).text
    assert "secret" in direct, f"GetFeatureInfo without proxy: {direct[:200]}"
    return "the response of a service without proxy holds the hidden field; what the viewer hides is checked in wfs.fields_in_viewer"


def styles_registered(s: Stack) -> str:
    from steps import fill
    stamp, seen = uuid.uuid4().hex[:6], []
    page, ctx = signed_in(s)
    for kind, url, name in (("WMS", s.geoserver + "/geoserver/menorca/wms", "zones"), ("WMTS", WMTS, "IGNBaseTodo")):
        new_service(page, ctx, kind, url)
        fill(ctx, "name", f"Registro {kind} {stamp}")
        ctx.tab("Capas")
        page.get_by_role("button", name="Obtener capas del servicio").click()
        page.locator("mat-dialog-container button", has_text="check").click()
        # The rows found are only registered once selected and marked with this button.
        page.locator(".ag-center-cols-container .ag-row:visible", has=page.locator(f"[col-id=layersFormatted], [col-id=layers]", has_text=name)
                     ).first.locator(".ag-checkbox-input").first.click()
        icon(page, "file_download").click()
        page.get_by_role("button", name="Guarda").first.click()
        ctx.settle(4000)
        rows = s.sql("SELECT geo_id, sgi_name, coalesce(sgi_title, ''), coalesce(sgi_abstract, ''), sgi_default FROM stm_sty_gi JOIN stm_geoinfo"
                     f" ON geo_id = sgi_giid JOIN stm_service ON ser_id = geo_serid WHERE ser_name = 'Registro {kind} {stamp}' AND geo_layers = '{name}'")
        styles = {row[1]: row[2:] for row in rows}
        if kind == "WMS":
            assert set(styles) == {"border", "label"} and all(row[0] and row[1] and row[2] == "f" for row in styles.values()), f"WMS: {styles}"
        else:
            assert [row[2] for row in styles.values()].count("t") == 1, f"WMTS: {styles}"
        ctx.admin(f"layers/{rows[0][0]}/layersForm")
        ctx.tab("Estilos")
        want = ["Nombre", "Estilo por defecto", "Título (es)", "Descripción (es)"]
        assert columns(page) == want, columns(page)
        assert page.locator(".ag-row:visible button[aria-label='Traducir etiqueta']").count(), "titles cannot be translated"
        seen.append(f"{kind}: {styles}, {s.evidence(page, f'styles-tab-{kind}')}")
    return "; ".join(seen)


def delete_style_in_use(s: Stack) -> str:
    title = f"Estilo en uso {uuid.uuid4().hex[:6]}"
    _, layer = styled(s, title, ["zones"], {"border": False, "label": False}, node="label")
    page, ctx = signed_in(s)
    ctx.admin(f"layers/{layer}/layersForm")
    ctx.tab("Estilos")
    page.locator(".ag-center-cols-container .ag-row:visible", has=page.locator("[col-id=name]", has_text="label")).locator(".ag-checkbox-input").first.click()
    icon(page, "delete").click()
    page.get_by_role("button", name="Guarda").first.click()
    page.wait_for_timeout(2000)
    said = [text(m) for m in page.locator("mat-dialog-container, mat-snack-bar-container, simple-snack-bar").all()]
    left = s.sql(f"SELECT count(*) FROM stm_sty_gi WHERE sgi_giid = {layer} AND sgi_name = 'label'")[0][0]
    shot = s.evidence(page, "delete-style-in-use")
    assert left == "1", f"the style was deleted; messages {said}"
    assert any(title in m or "Pruebas" in m or "Validación" in m or "label" in m for m in said), f"the message does not name it: {said} {shot}"
    return f"{said}; {shot}"
