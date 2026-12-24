"""Claims on the style the viewer asks for. The oracle is the GetMap that the open map sends or that GeoServer receives."""
from __future__ import annotations

import time
from urllib.parse import parse_qs, urlsplit

from .params import saved
from .stack import Stack

THREE = ["menorca:zones", "menorca:camins", "menorca:faros"]


def styled(s: Stack, title: str, layers: list[str], styles: dict[str, bool] | None = None, node: str | None = None, row: str = "",
           proxied: bool = True) -> tuple[int, int]:
    """A layer in the tree, with its Estilos table ({name: default}), its node's style and its STYLES row."""
    service = s.service(title, isProxied=proxied)
    # Other runs share GeoServer's log: this parameter marks the requests of this layer.
    saved(s.row("service", service, "TRAZA", f"t{service}t", "WMS"))
    layer = s.layer(s.world, title, service, layers)
    for name, default in (styles or {}).items():
        s.create("cartography-styles", name=name, title=f"Título {name}", description=f"Descripción {name}", defaultStyle=default,
                 cartography=s.ref("cartographies", layer))
    if row:
        saved(s.row("layer", layer, "STYLES", row, "WMS"))
    s.world.node(layer, title, **({"style": node} if node else {}))
    return service, layer


def tick(page, title: str) -> None:
    """Load a tree leaf. The click goes to its box even inside a closed folder: these checks are not about the tree."""
    leaf = page.locator("#tc-slot-toc li").filter(has=page.get_by_text(title, exact=True)).last.locator("input.sitmun-lcat-leaf-load")
    leaf.wait_for(state="attached", timeout=60_000)
    leaf.evaluate("box => box.click()")


def drawn(s: Stack, page, title: str) -> str:
    """The STYLES of the first GetMap that asks GeoServer for the leaf when it is loaded."""
    service = s.sql(f"SELECT max(ser_id) FROM stm_service WHERE ser_name = '{title}'")[0][0]
    since = time.time()
    page.asked.clear()
    tick(page, title)
    for _ in range(100):
        page.wait_for_timeout(300)
        # With no proxy the browser calls GeoServer itself and does not send the marker.
        direct = [url for _, url, _ in page.asked if url.startswith(s.geoserver)]
        for url in [line["uri"] for line in s.asked(since, f"TRAZA=t{service}t")] + direct:
            query = {k.upper(): v[0] for k, v in parse_qs(urlsplit(url).query, keep_blank_values=True).items()}
            if query.get("REQUEST", "").lower() == "getmap":
                assert "STYLES" in query, f"{title}: GetMap has no STYLES: {url[:300]}"
                return query["STYLES"]
    raise AssertionError(f"{title}: GeoServer received no GetMap")


def table(s: Stack, cases: dict[str, tuple[dict, str]]) -> str:
    for title, (options, _) in cases.items():
        styled(s, title, **options)
    page = s.viewer()
    seen = {title: drawn(s, page, title) for title in cases}
    page.context.close()
    wrong = {t: (seen[t], want) for t, (_, want) in cases.items() if seen[t] != want}
    assert not wrong, f"STYLES received and wanted: {wrong}"
    return "; ".join(f"{t}: STYLES={v}" for t, v in seen.items())


def getmap(s: Stack) -> str:
    one, two = ["menorca:zones"], {"border": False, "label": False}
    marked = {"border": False, "label": True}
    return table(s, {
        "Sin estilos una": (dict(layers=one), ""), "Sin estilos tres": (dict(layers=THREE), ",,"),
        "Sin marcar una": (dict(layers=one, styles=two), ""), "Sin marcar tres": (dict(layers=THREE, styles=two), ",,"),
        "Marcado una": (dict(layers=one, styles=marked), "label"), "Marcado tres": (dict(layers=THREE, styles=marked), "label,label,label"),
        "Marcado directo": (dict(layers=one, styles=marked, proxied=False), "label")})


def row(s: Stack) -> str:
    text = table(s, {"Fila gana": (dict(layers=["menorca:zones"], styles={"border": False, "label": True}, node="label", row="border"), "border")})
    profile = s.world.client("read").get(f"{s.base}/backend/api/config/client/profile/{s.world.app}/3").text
    assert "Título border" not in profile and "Descripción label" not in profile, "the profile carries titles or descriptions of styles"
    return text + "; the profile has no titles or descriptions of styles"


def node(s: Stack) -> str:
    options = dict(layers=["menorca:zones"], styles={"border": False, "label": True})
    text = table(s, {"Nodo gana": (options | {"node": "border"}, "border")})
    # The API refuses to save such a node or to delete a style in use, so an old one is made by hand.
    _, layer = styled(s, "Nodo sin ese estilo", node="border", **options)
    s.sql(f"DELETE FROM stm_sty_gi WHERE sgi_giid = {layer} AND sgi_name = 'border'")
    page = s.viewer()
    got = drawn(s, page, "Nodo sin ese estilo")
    page.context.close()
    assert got == "label", f"a node whose style the layer lost: STYLES={got}"
    return f"{text}; a node whose style the layer lost: STYLES={got}"


def composite(s: Stack) -> str:
    text = table(s, {"Compuesta por fila": (dict(layers=THREE, row="label,cami,vermell"), "label,cami,vermell")})
    since = time.time()
    styled(s, "Compuesta sin estilo común", THREE, {"inexistente": True})
    page = s.viewer()
    drawn(s, page, "Compuesta sin estilo común")
    page.wait_for_timeout(2000)
    shot = s.evidence(page, "style-not-defined")
    page.context.close()
    answers = {a["status"] for a in s.asked(since) if "getmap" in a["uri"].lower()}
    return f"{text}; a style no name has: GeoServer answered {answers} (StyleNotDefined comes in the body), {shot}"


def legend(s: Stack) -> str:
    styled(s, "Leyenda marcada", ["menorca:zones"], {"border": False, "label": True})
    styled(s, "Leyenda sin estilo", ["menorca:zones"])
    seen = {}
    # GeoServer names the style in a LegendURL only when it is not its own default, here border, which it also lists first.
    for title, want in (("Leyenda marcada", ["label"]), ("Leyenda sin estilo", [])):
        page = s.viewer()
        drawn(s, page, title)
        item = page.locator("#tc-slot-wlm li.tc-ctl-wlm-elm[data-layer-id]").first
        item.locator("sitna-toggle.tc-ctl-wlm-cb-info").evaluate("toggle => toggle.click()")
        swatch = item.locator(".tc-ctl-wlm-legend img").first
        swatch.wait_for(state="attached")
        seen[title] = swatch.get_attribute("data-img") or swatch.get_attribute("src") or ""
        s.evidence(page, f"legend-{title.split()[-1]}")
        page.context.close()
        asked = parse_qs(urlsplit(seen[title]).query)
        assert asked.get("layer") == ["zones"] and asked.get("style", []) == want, f"{title}: legend {seen[title]}"
    return "WMS legend of the style asked for, and of the first one listed when there is none (WMTS is checked by hand)"
