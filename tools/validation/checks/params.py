"""Claims on the parameter rows of services and layers. The oracle is the request GeoServer received."""
from __future__ import annotations

import random
import re
import time
from urllib.parse import parse_qsl, urlsplit

from .stack import Stack

# The width marks the requests of this run in the log.
WIDTH = str(random.randint(200, 1999))
GETMAP = {"SERVICE": "WMS", "VERSION": "1.3.0", "REQUEST": "GetMap", "LAYERS": "menorca:zones", "STYLES": "", "CRS": "EPSG:25831",
          "BBOX": "564669,4405298,628044,4439292", "WIDTH": WIDTH, "HEIGHT": "137", "FORMAT": "image/png"}
GETFEATURE = {"SERVICE": "WFS", "VERSION": "2.0.0", "REQUEST": "GetFeature", "TYPENAMES": "menorca:faros", "OUTPUTFORMAT": "application/json"}
FES = 'xmlns:fes="http://www.opengis.net/fes/2.0"'


def equals(field: str, value: str) -> str:
    return (f"<fes:Filter {FES}><fes:PropertyIsEqualTo><fes:ValueReference>{field}</fes:ValueReference><fes:Literal>{value}</fes:Literal>"
            "</fes:PropertyIsEqualTo></fes:Filter>")


def sent(s: Stack, call) -> tuple[object, dict[str, str]]:
    """The proxy's answer, and the parameters of the last request that reached GeoServer because of it."""
    since = time.time()
    answer = call()
    asked = s.asked(since, f"WIDTH={WIDTH}")
    return answer, {k.upper(): v for k, v in parse_qsl(urlsplit(asked[-1]["uri"]).query, keep_blank_values=True)} if asked else {}


def saved(answer) -> None:
    assert answer.status_code == 201, f"the row was refused: {answer.status_code} {answer.text[:300]}"


def refused(answer, text: str = "") -> str:
    assert answer.status_code in (400, 409, 422) and text in answer.text, f"expected a refusal with {text!r}: {answer.status_code} {answer.text[:300]}"
    return answer.text


def rules(s: Stack) -> str:
    w = s.world
    service = s.service("Validación reglas")
    layer = s.layer(w, "Validación reglas", service, ["menorca:zones"])
    one = {"type": "enum", "values": [{"value": "a", "label": "A"}, {"value": "b", "label": "B"}]}
    saved(s.row("service", service, "FIJO", "x", "WMS", rule="FIXED"))
    saved(s.row("service", service, "DEFECTO", "a", "WMS", rule="DEFAULT", allowed=one))
    saved(s.row("service", service, "LIMITES", None, "WMS", rule="CLIENT", allowed={"type": "range", "min": 1, "max": 5}))
    saved(s.row("service", service, "PATRON", None, "WMS", rule="CLIENT", allowed={"type": "pattern", "value": "[a-z]+"}))
    saved(s.row("service", service, "NEGADO", None, "WMS", rule="DENY"))
    client = w.client("read")

    def ask(**more: str):
        return sent(s, lambda: w.ask(client, "WMS", service, layer, params=GETMAP | more))

    _, none = ask()
    assert none.get("FIJO") == "x" and none.get("DEFECTO") == "a" and "LIMITES" not in none, f"nothing sent: {none}"
    answer, got = ask(FIJO="y", DEFECTO="b", LIMITES="3", PATRON="abc", NEGADO="1")
    assert answer.ok, f"{answer.status_code} {answer.text[:300]}"
    want = {"FIJO": "x", "DEFECTO": "b", "LIMITES": "3", "PATRON": "abc"}
    assert {k: got.get(k) for k in want} == want and "NEGADO" not in got, f"sent {got}"
    for wrong in ({"DEFECTO": "c"}, {"LIMITES": "9"}, {"PATRON": "A1"}):
        answer, got = ask(**wrong)
        if "DEFECTO" in wrong:
            assert answer.status_code == 400 or got.get("DEFECTO") == "a", f"DEFAULT with a value not allowed: {answer.status_code} {got}"
            default = f"{answer.status_code}, upstream {got.get('DEFECTO')}"
        else:
            assert answer.status_code == 400 and not got, f"{wrong}: {answer.status_code}, upstream {got}"
    return f"FIXED, DEFAULT, CLIENT and DENY as documented; CLIENT outside its limits is 400; DEFAULT with a value not allowed: {default}"


def use(s: Stack) -> str:
    w, seen = s.world, {}
    for proxied in (True, False):
        service = s.service(f"Validación uso {proxied}", isProxied=proxied)
        layer = s.layer(w, f"Validación uso {proxied}", service, ["menorca:zones"])
        w.node(layer, f"Uso {proxied}")
        for name in ("REQUEST", "UI", "BOTH"):
            saved(s.row("service", service, f"USO_{name}", "1", "WMS", use=name))
        client = w.client("read")
        profile = client.get(f"{s.base}/backend/api/config/client/profile/{w.app}/3").json()
        entry = next(x for x in profile["services"] if x["id"] == f"service/{service}")
        seen[proxied] = {n for n in ("REQUEST", "UI", "BOTH") if f"USO_{n}" in str(entry)}
        if proxied:
            _, got = sent(s, lambda: w.ask(client, "WMS", service, layer, params=GETMAP))
            up = {n for n in ("REQUEST", "UI", "BOTH") if f"USO_{n}" in got}
            assert up == {"REQUEST", "BOTH"}, f"the server received {up}"
    assert seen == {True: {"UI", "BOTH"}, False: {"REQUEST", "UI", "BOTH"}}, f"the viewer received {seen}"
    return "server: REQUEST and BOTH; viewer: UI and BOTH, plus REQUEST without proxy"


def narrow(s: Stack) -> str:
    w = s.world
    client = w.client("read")
    wfs = s.service("Validación filtro", "WFS")
    layer = s.layer(w, "Validación filtro", wfs, ["menorca:faros"])
    saved(s.row("service", wfs, "FILTER", equals("alcada", "13"), "WFS", rule="NARROW"))

    def names(**more: str) -> set[str]:
        answer = w.ask(client, "WFS", wfs, layer, params=GETFEATURE | more)
        assert answer.ok, f"{answer.status_code} {answer.text[:300]}"
        return {f["properties"]["codi"] for f in answer.json()["features"]}

    alone, joined = names(), names(FILTER=equals("codi", "F1"))
    outside = names(FILTER=equals("codi", "F3"))
    assert (alone, joined, outside) == ({"F1", "F2", "F6"}, {"F1"}, set()), f"alone {alone}, joined {joined}, outside {outside}"
    refused(s.row("service", wfs, "OTRO", "1", "WFS", rule="NARROW"))
    wms = s.service("Validación pares")
    drawn = s.layer(w, "Validación pares", wms, ["menorca:zones"])
    refused(s.row("service", wms, "FILTER", equals("codi", "Z1"), "WMS", rule="NARROW"))
    seen = []
    for name in ("ENV", "VIEWPARAMS"):
        saved(s.row("service", wms, name, "fijo:1", "WMS", rule="NARROW", allowed={"type": "enum", "values": [{"value": "libre", "label": "Libre"}]}))
        answer, got = sent(s, lambda: w.ask(client, "WMS", wms, drawn, params=GETMAP | {name: "libre:2"}))
        assert answer.ok and set(re.split("[;,]", got.get(name, ""))) == {"fijo:1", "libre:2"}, f"{name}: {answer.status_code} {got.get(name)}"
        answer, got = sent(s, lambda: w.ask(client, "WMS", wms, drawn, params=GETMAP | {name: "fijo:9;ajeno:3"}))
        assert "ajeno" not in got.get(name, "") and "fijo:9" not in got.get(name, ""), f"{name} let {got.get(name)} through"
        seen.append(f"{name} other keys: {answer.status_code}")
    return f"FILTER joined with And, alone without one; pairs plus allowed keys; {'; '.join(seen)}"


def variables(s: Stack) -> str:
    w = s.world
    names = ("TERR_ID", "TERR_COD", "USER_ID", "APP_ID")
    service = s.service("Validación variables")
    layer = s.layer(w, "Validación variables", service, ["menorca:zones"])
    for name in names:
        saved(s.row("service", service, f"V_{name}", f"#{{{name}}}", "WMS"))
    saved(s.row("service", service, "CAPA", "servicio", "WMS", rule="DEFAULT"))
    saved(s.row("layer", layer, "CAPA", "capa", "WMS", rule="DEFAULT"))
    saved(s.row("service", service, "CERRADO", "servicio", "WMS", rule="FIXED"))
    opened = s.row("layer", layer, "CERRADO", None, "WMS", rule="CLIENT")
    _, got = sent(s, lambda: w.ask(w.client("read"), "WMS", service, layer, params=GETMAP | {"CERRADO": "cliente"}))
    assert got.get("V_TERR_ID") == "3" and got.get("V_APP_ID") == str(w.app) and "#{" not in str(got), f"sent {got}"
    assert got.get("CAPA") == "capa", f"the layer row did not replace the service's: {got.get('CAPA')}"
    assert opened.status_code != 201 or got.get("CERRADO") == "servicio", f"a layer row opened a fixed value: {got.get('CERRADO')}"
    return f"variables: { {k: got.get('V_' + k) for k in names} }; layer row wins; opening a fixed value: save {opened.status_code}, sent {got.get('CERRADO')}"


def need_proxy(s: Stack) -> str:
    service = s.service("Validación sin proxy", isProxied=False)
    keys = ("CQL_FILTER", "FEATUREID", "RESOURCEID", "ENV", "VIEWPARAMS", "MAP", "SLD", "SLD_BODY")
    for name in keys:
        refused(s.row("service", service, name, "a:1", "WMS"), f"{name} needs a proxied service")
    refused(s.row("service", s.service("Validación WFS sin proxy", "WFS", isProxied=False), "FILTER", equals("codi", "F1"), "WFS"), "needs a proxied service")
    refused(s.row("service", service, "TERRITORIO", "#{TERR_ID}", "WMS"), "needs a proxied service")
    proxied = s.service("Validación con proxy")
    saved(s.row("service", proxied, "ENV", "a:1", "WMS"))
    refused(s.api("PATCH", f"services/{proxied}", json={"isProxied": False}))
    return f"{', '.join(keys)}, FILTER and #{{…}} refused with the documented reason; the proxy cannot be turned off (the text on screen is checked by hand)"


def rows_in_admin(s: Stack) -> str:
    """The table of a service's rows, a row with no use and no rule, and the length of a value."""
    from .admin import columns, signed_in, text
    service = s.service("Filas en el formulario")
    for name in ("FORMAT", "STYLES"):
        saved(s.row("service", service, name, "x", "WMS"))
    s.sql(f"UPDATE stm_par_ser SET pse_use = NULL, pse_rule = NULL WHERE pse_serid = {service} AND pse_name = 'FORMAT'")
    lengths = [s.row("service", service, name, "x" * size, "WMS").status_code for name, size in (("A", 4000), ("B", 4001))]
    page, ctx = signed_in(s)
    ctx.admin(f"service/{service}/serviceForm")
    ctx.tab("Parámetros de configuración")
    rows = {name: text(page.locator(".ag-center-cols-container .ag-row:visible", has=page.locator("[col-id=name]", has_text=name)).first)
            for name in ("FORMAT", "STYLES")}
    shot = s.evidence(page, "parameter-rows")
    assert lengths[0] == 201 and lengths[1] in (400, 422), f"4000 and 4001 characters: {lengths}"
    assert "Inactivo" in rows["FORMAT"] and "Inactivo" not in rows["STYLES"], rows
    assert "⚠" in rows["STYLES"] or "warning" in rows["STYLES"], rows
    asked = s.world.client("read").get(f"{s.base}/backend/api/config/client/profile/{s.world.app}/3")
    assert asked.ok
    return f"{columns(page)}; {rows}; {shot}"
