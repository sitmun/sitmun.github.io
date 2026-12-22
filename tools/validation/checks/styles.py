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
    layer = s.layer(s.world, title, service, layers)
    for name, default in (styles or {}).items():
        s.create("cartography-styles", name=name, title=f"Título {name}", description=f"Descripción {name}", defaultStyle=default,
                 cartography=s.ref("cartographies", layer))
    if row:
        saved(s.row("layer", layer, "STYLES", row, "WMS"))
    s.world.node(layer, title, **({"style": node} if node else {}))
    return service, layer


def tick(page, title: str) -> None:
    """Load a tree leaf, opening the folders above it."""
    page.wait_for_selector("#tc-slot-toc li", state="attached", timeout=90_000)
    page.evaluate("document.querySelectorAll('.tc-tools-panel').forEach(p => p.classList.remove('tc-collapsed-right'))")
    leaf = page.locator("#tc-slot-toc li").filter(has_text=title).last
    for button in page.get_by_role("button", name="Desplegar").or_(page.get_by_role("button", name="Expandir")).all():
        if leaf.is_visible():
            break
        if button.is_visible():
            button.click()
    leaf.locator("input.sitmun-lcat-leaf-load").click()


def drawn(s: Stack, page, title: str) -> tuple[str, str]:
    """(STYLES the viewer sent, STYLES GeoServer received) when the leaf is loaded."""
    page.asked.clear()
    since = time.time()
    tick(page, title)
    for _ in range(60):
        page.wait_for_timeout(500)
        sent = [parse_qs(urlsplit(u).query, keep_blank_values=True) for _, u, _ in page.asked if "request=getmap" in u.lower() and "styles=" in u.lower()]
        got = [parse_qs(urlsplit(a["uri"]).query, keep_blank_values=True) for a in s.asked(since) if "getmap" in a["uri"].lower()]
        if sent and got:
            upper = [{k.upper(): v[0] for k, v in q.items()} for q in (sent[-1], got[-1])]
            return upper[0]["STYLES"], upper[1]["STYLES"]
    raise AssertionError(f"{title}: no GetMap in 30 s (viewer {len(sent)}, GeoServer {len(got)})")


def table(s: Stack, cases: dict[str, tuple[dict, str]]) -> str:
    for title, (options, _) in cases.items():
        styled(s, title, **options)
    page = s.viewer()
    seen = {title: drawn(s, page, title)[1] for title in cases}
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
    return table(s, {"Nodo gana": (options | {"node": "border"}, "border"), "Nodo sin ese estilo": (options | {"node": "blau"}, "label")})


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
    for title, want in (("Leyenda marcada", "label"), ("Leyenda sin estilo", "border")):
        page = s.viewer()
        drawn(s, page, title)
        item = page.locator("#tc-slot-wlm li.tc-ctl-wlm-elm[data-layer-id]").first
        item.locator("sitna-toggle.tc-ctl-wlm-cb-info").click()
        swatch = item.locator(".tc-ctl-wlm-legend img").first
        swatch.wait_for(state="attached")
        seen[title] = swatch.get_attribute("data-img") or swatch.get_attribute("src") or ""
        s.evidence(page, f"legend-{want}")
        page.context.close()
        assert want in seen[title].lower(), f"{title}: legend {seen[title][:200]}"
    return "WMS legend of the style asked for, and of the first one listed when there is none (WMTS is checked by hand)"
