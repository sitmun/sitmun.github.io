"""Claims on what the proxy lets through."""
from __future__ import annotations

import re
import time
import uuid

from .params import GETFEATURE, GETMAP, equals, saved
from .stack import NS, Client, Stack

WFS2 = f'service="WFS" version="2.0.0" xmlns:wfs="http://www.opengis.net/wfs/2.0" xmlns:fes="http://www.opengis.net/fes/2.0" xmlns:menorca="{NS}"'
XML = {"Content-Type": "application/xml"}
BODY = f'<wfs:GetFeature {WFS2} outputFormat="application/json"><wfs:Query typeNames="menorca:faros"/></wfs:GetFeature>'


def editable(s: Stack, name: str, access: str = "write", **data) -> tuple[int, int]:
    service = s.service(name, "WFS", authenticationMode="HTTP Basic authentication", user="admin", password=s.secrets["GEOSERVER_PASSWORD"], **data)
    saved(s.row("service", service, "NAMESPACES", f"xmlns(menorca,{NS})", "WFS"))
    return service, s.layer(s.world, name, service, ["menorca:faros"], access)


def by_id(fid: str) -> str:
    return f'<fes:Filter><fes:ResourceId rid="{fid}"/></fes:Filter>'


def update(field: str, value: str, chosen: str) -> str:
    return (f'<wfs:Update typeName="menorca:faros"><wfs:Property><wfs:ValueReference>{field}</wfs:ValueReference><wfs:Value>{value}'
            f"</wfs:Value></wfs:Property>{chosen}</wfs:Update>")


def transact(s: Stack, client: Client, service: int, layer: int | None, action: str, space: str = WFS2):
    return s.world.ask(client, "WFS", service, layer, "POST", data=f"<wfs:Transaction {space}>{action}</wfs:Transaction>".encode(), headers=XML)


def fid(s: Stack, client: Client, service: int, layer: int, code: str) -> str:
    answer = s.world.ask(client, "WFS", service, layer, params=GETFEATURE | {"FILTER": equals("codi", code)})
    assert answer.ok, f"GetFeature of {code}: {answer.status_code} {answer.text[:300]}"
    return answer.json()["features"][0]["id"]


def codes(checks: dict[str, tuple[int, set[int]]]) -> str:
    wrong = {k: got for k, (got, want) in checks.items() if got not in want}
    assert not wrong, f"unexpected answers: {wrong} (wanted { {k: checks[k][1] for k in wrong} })"
    return "; ".join(f"{k} {got}" for k, (got, _) in checks.items())


REFUSED = {400, 401, 403, 405, 415}


def transaction(s: Stack) -> str:
    w = s.world
    on, layer = editable(s, "Validación edición", allowTransaction=True, acceptPost="OFF")
    s.link("cartography-groups", w.groups["read"], "members", s.ref("cartographies", layer))
    off, closed = editable(s, "Validación edición cerrada", allowTransaction=False, acceptPost="EVERYONE")
    writer, reader = w.client("write"), w.client("read")
    action = update("alcada", "13", by_id(fid(s, writer, on, layer, "F1")))
    return codes({
        "write access, switch on, Aceptar POST off": (transact(s, writer, on, layer, action).status_code, {200}),
        "read access": (transact(s, reader, on, layer, action).status_code, REFUSED),
        "the service's address": (transact(s, writer, on, None, action).status_code, REFUSED),
        "switch off": (transact(s, writer, off, closed, action).status_code, REFUSED),
        "no login": (transact(s, Client(s.base), on, layer, action).status_code if public_token(s) else 401, REFUSED)})


def public_token(s: Stack) -> str:
    answer = Client(s.base).post(f"{s.base}/backend/api/authenticate/proxy")
    return answer.json().get("proxy_token", "") if answer.ok else ""


def accept_post(s: Stack) -> str:
    w, seen = s.world, {}
    signed = w.client("read")
    s.link("applications", w.app, "availableRoles", s.ref("roles", 1))
    for value in ("OFF", "AUTHENTICATED", "EVERYONE"):
        service, layer = editable(s, f"Validación POST {value}", "read", acceptPost=value)
        # The public user signs in to nothing; its roles come from the seed, so the layer joins their permission too.
        public_group(s, layer)
        seen[f"{value} signed in"] = (w.ask(signed, "WFS", service, layer, "POST", data=BODY, headers=XML).status_code, REFUSED if value == "OFF" else {200})
        anonymous = w.ask(Client(s.base), "WFS", service, layer, "POST", token=public_token(s) or "none", data=BODY, headers=XML)
        seen[f"{value} public"] = (anonymous.status_code, {200} if value == "EVERYONE" else REFUSED)
    capabilities = f'<wfs:GetCapabilities {WFS2}/>'
    seen["GetCapabilities body"] = (w.ask(signed, "WFS", service, layer, "POST", data=capabilities, headers=XML).status_code, REFUSED)
    wms = s.service("Validación POST WMS")
    drawn = s.layer(w, "Validación POST WMS", wms, ["menorca:zones"])
    seen["WMS body"] = (w.ask(signed, "WMS", wms, drawn, "POST", data="<GetMap/>", headers=XML).status_code, REFUSED)
    for rule, want in (("NARROW", {200}), ("FIXED", REFUSED)):
        filtered, one = editable(s, f"Validación POST filtro {rule}", "read", acceptPost="EVERYONE")
        saved(s.row("service", filtered, "FILTER", equals("codi", "F1"), "WFS", rule=rule))
        answer = w.ask(signed, "WFS", filtered, one, "POST", data=BODY, headers=XML)
        seen[f"body beside a {rule} FILTER"] = (answer.status_code, want)
        if rule == "NARROW" and answer.ok:
            assert [f["properties"]["codi"] for f in answer.json()["features"]] == ["F1"], f"the filter was not applied: {answer.text[:300]}"
    return codes(seen)


def public_group(s: Stack, layer: int) -> None:
    group = s.create("cartography-groups", name=f"Validación público {layer}", type="C")
    s.link("cartography-groups", group, "members", s.ref("cartographies", layer))
    roles = {row[0] for row in s.sql("SELECT DISTINCT uco_roleid FROM stm_usr_conf JOIN stm_user ON use_id = uco_userid WHERE use_user = 'public'")}
    for role in roles:
        s.create("cartography-group-roles", permission=s.ref("cartography-groups", group), role=s.ref("roles", int(role)), access="read")
        s.link("applications", s.world.app, "availableRoles", s.ref("roles", int(role)))


def form_post(s: Stack) -> str:
    w, seen = s.world, []
    client = w.client("read")
    for upstream in (True, False):
        service = s.service(f"Validación formulario {upstream}", formPostUpstream=upstream)
        layer = s.layer(w, f"Validación formulario {upstream}", service, ["menorca:zones"])
        since = time.time()
        answer = w.ask(client, "WMS", service, layer, "POST", data=GETMAP)
        assert answer.ok, f"form: {answer.status_code} {answer.text[:300]}"
        asked = s.asked(since)[-1]
        assert asked["method"] == ("POST" if upstream else "GET"), f"formPostUpstream={upstream}: {asked['method']}"
        assert not upstream or "x-www-form-urlencoded" in asked["type"], asked["type"]
        for method, where in (("GET", "params"), ("POST", "data")):
            other = w.ask(client, "WMS", service, layer, method, **{where: GETMAP | {"LAYERS": "menorca:camins"}})
            assert other.status_code in REFUSED, f"{method} for another layer: {other.status_code}"
            seen.append(f"{method} {other.status_code}")
    return f"sent on as form when on, as GET when off; another layer refused both ways ({', '.join(seen)})"


def namespaces(s: Stack) -> str:
    w = s.world
    writer = w.client("write")
    service, layer = editable(s, "Validación espacios", allowTransaction=True)
    chosen = by_id(fid(s, writer, service, layer, "F2"))
    seen = {"declared": (transact(s, writer, service, layer, update("alcada", "13", chosen)).status_code, {200}),
            "another namespace": (transact(s, writer, service, layer, update("alcada", "13", chosen), WFS2.replace(NS, "http://otro.test")).status_code, REFUSED)}
    for rows, stored, want in ((f"xmlns(menorca,{NS})", "faros", {200}), (f"xmlns(menorca,{NS}),xmlns(cat,http://sitmun.e2e/catalunya)", "menorca:faros", {200}),
                               (f"xmlns(menorca,{NS}),xmlns(cat,http://sitmun.e2e/catalunya)", "faros", REFUSED)):
        other = s.service(f"Validación espacios {uuid.uuid4().hex[:4]}", "WFS", allowTransaction=True, authenticationMode="HTTP Basic authentication",
                          user="admin", password=s.secrets["GEOSERVER_PASSWORD"])
        saved(s.row("service", other, "NAMESPACES", rows, "WFS"))
        one = s.layer(w, "Validación espacios", other, [stored], "write")
        seen[f"{rows.count('xmlns(')} prefix, stored as {stored}"] = (transact(s, writer, other, one, update("alcada", "13", chosen)).status_code, want)
    return codes(seen)


def fields(s: Stack) -> str:
    w = s.world
    writer = w.client("write")
    service, layer = editable(s, "Validación campos", allowTransaction=True)
    chosen = by_id(fid(s, writer, service, layer, "F3"))
    s.fields(layer, codi={"show": True}, nom={"show": True, "edit": True}, alcada=None)
    got = w.ask(writer, "WFS", service, layer, params=GETFEATURE)
    assert got.ok, f"GetFeature: {got.status_code} {got.text[:300]}"
    first = got.json()["features"][0]
    assert set(first["properties"]) <= {"codi", "nom"} and first["geometry"], f"GetFeature returned {first['properties']}, geometry {bool(first['geometry'])}"
    described = w.ask(writer, "WFS", service, layer, params=GETFEATURE | {"REQUEST": "DescribeFeatureType", "OUTPUTFORMAT": "text/xml; subtype=gml/3.2"})
    listed = set(re.findall(r'element[^>]*name="(\w+)"', described.text))
    assert {"codi", "nom", "geom"} <= listed and not {"alcada", "secret", "revisat"} & listed, f"DescribeFeatureType: {described.status_code} {listed}"
    wms = s.service("Validación campos WMS")
    drawn = s.layer(w, "Validación campos WMS", wms, ["menorca:faros"])
    s.fields(drawn, codi={"show": True})
    info = GETMAP | {"REQUEST": "GetFeatureInfo", "LAYERS": "menorca:faros", "QUERY_LAYERS": "menorca:faros", "BBOX": "568500,4419400,569300,4420200",
                     "WIDTH": "101", "HEIGHT": "101", "I": "50", "J": "50"}
    json_info = w.ask(writer, "WMS", wms, drawn, params=info | {"INFO_FORMAT": "application/json"})
    found = json_info.json()["features"] if json_info.ok else []
    assert found and set(found[0]["properties"]) == {"codi"}, f"GetFeatureInfo: {json_info.status_code} {json_info.text[:300]}"
    seen = {
        "filter by a hidden field": (w.ask(writer, "WFS", service, layer, params=GETFEATURE | {"FILTER": equals("secret", "intern-F1")}).status_code, REFUSED),
        "sort by a hidden field": (w.ask(writer, "WFS", service, layer, params=GETFEATURE | {"SORTBY": "alcada"}).status_code, REFUSED),
        "GetFeatureInfo as HTML": (w.ask(writer, "WMS", wms, drawn, params=info | {"INFO_FORMAT": "text/html"}).status_code, REFUSED),
        "update an unlisted field": (transact(s, writer, service, layer, update("secret", "x", chosen)).status_code, REFUSED),
        "update not by id": (transact(s, writer, service, layer, update("nom", "x", equals("codi", "F3"))).status_code, REFUSED),
        "update an editable field by id": (transact(s, writer, service, layer, update("nom", "Far d'Artrutx", chosen)).status_code, {200})}
    both = update("nom", "Far d'Artrutx", chosen).replace("</wfs:Property>", "</wfs:Property><wfs:Property><wfs:ValueReference>codi</wfs:ValueReference>"
                                                           "<wfs:Value>CAMBIADO</wfs:Value></wfs:Property>", 1)
    mixed = transact(s, writer, service, layer, both)
    after = w.ask(writer, "WFS", service, layer, params=GETFEATURE).text
    assert mixed.ok and "CAMBIADO" not in after, f"a field without Editar: {mixed.status_code}, stored: {'CAMBIADO' in after}"
    return codes(seen) + "; the value of a field without Editar was dropped"


def password_change(s: Stack) -> str:
    name, old, new = f"val-{uuid.uuid4().hex[:8]}", s.secrets["USER_PASSWORD"], uuid.uuid4().hex
    user = s.create("users", username=name, password=old, administrator=False, blocked=False)
    session = Client(s.base, "", name, old)
    token = session.proxy_token()
    time.sleep(1.1)
    s.patch("users", user, password=new)
    account = session.get(f"{s.base}/backend/api/account").status_code
    fresh = session.post(f"{s.base}/backend/api/authenticate/proxy").status_code
    service = s.service("Validación contraseña")
    layer = s.layer(s.world, "Validación contraseña", service, ["menorca:zones"])
    proxied = s.world.ask(session, "WMS", service, layer, token=token, params=GETMAP).status_code
    assert Client(s.base, "", name, new), "the new password does not sign in"
    return codes({"session": (account, {401, 403}), "new proxy token": (fresh, {401, 403}), "old proxy token": (proxied, {401, 403})})


def admin_token(s: Stack) -> str:
    """The admin of a new installation got its password from the first-run wizard (see Stack.admin)."""
    s.create("user-configurations", user=s.ref("users", 1), role=s.ref("roles", s.world.roles["read"]), territory=s.ref("territories", 3),
             appliesToChildrenTerritories=False)
    service = s.service("Validación administrador")
    layer = s.layer(s.world, "Validación administrador", service, ["menorca:zones"])
    client = Client(s.base, "", "admin", s.secrets["ADMIN_PASSWORD"])
    answer = s.world.ask(client, "WMS", service, layer, params=GETMAP)
    assert answer.ok and answer.headers["Content-Type"] == "image/png", f"{answer.status_code} {answer.text[:200]}"
    return "the admin whose password comes from the first-run wizard gets a proxied layer"
