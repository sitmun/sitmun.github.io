"""Claims on upgrading from 1.3.0. `run.py --before` runs before() on 1.3.0, which saves what it made and saw in before.json; the
checks compare after the switch."""
from __future__ import annotations

import json
import subprocess
import time

from .params import GETFEATURE, GETMAP, sent
from .proxy import REFUSED, XML, BODY, by_id, transact, update
from .stack import MENORCA, NS, Client, Stack, Unavailable, World

ROWS = [  # service type, row type, name, value, and the use and rule the documentation promises
    ("WMS", "WMS", "FORMAT_OPTIONS", "dpi:96", ("REQUEST", "FIXED")), ("WMS", "GETMAP", "BUFFER", "10", ("REQUEST", "FIXED")),
    ("WMS", "INFO", "FEATURE_COUNT", "5", ("REQUEST", "FIXED")), ("WFS", "WFS", "MAXFEATURES", "100", ("REQUEST", "FIXED")),
    ("WMS", "OLPARAM", "singleTile", "true", ("UI", "FIXED")), ("WMTS", "WMTS", "matrixSet", "EPSG:25831", ("UI", "FIXED")),
    ("WMS", "WMS", "nombre con espacios", "1", ("UI", "FIXED")), ("WMS", "VARY", "TIME", "1", ("", "")),
    ("WMS", "WFS", "SOBRA", "1", ("", "")), ("WMS", "WMS", "LARGO", "x" * 300, ("REQUEST", "FIXED"))]


def file(s: Stack):
    return s.results / "before.json"


def before(s: Stack) -> None:
    w, made = s.world, {}
    login = {"authenticationMode": "HTTP Basic authentication", "user": "admin", "password": s.secrets["GEOSERVER_PASSWORD"]}
    wms, wfs = s.service("Antes WMS"), s.service("Antes WFS", "WFS", **login)
    wmts = s.service("Antes WMTS", "WMTS", s.geoserver + "/geoserver/gwc/service/wmts", isProxied=False)
    kinds = {"WMS": wms, "WFS": wfs, "WMTS": wmts}
    for kind, type_, name, value, _ in ROWS:
        refused = type_ == "VARY" or (kind, type_) == ("WMS", "WFS")
        row = s.create("service-parameters", name=name, value=value, type=kind if refused else type_, service=s.ref("services", kinds[kind]))
        if refused:  # 1.3.0 does not accept them: only older databases have them
            s.sql(f"UPDATE stm_par_ser SET pse_type = '{type_}' WHERE pse_id = {row}")
    layer = s.layer(w, "Antes con estilo", wms, ["menorca:zones"])
    s.create("cartography-styles", name="label", title="Etiqueta", defaultStyle=True, cartography=s.ref("cartographies", layer))
    gone = s.layer(w, "Antes con estilo retirado", wms, ["menorca:zones"])
    s.create("cartography-styles", name="retirado", title="Retirado", defaultStyle=True, cartography=s.ref("cartographies", gone))
    points = s.layer(w, "Antes puntos", wfs, ["menorca:faros"])
    for id_, name in ((layer, "Con estilo"), (gone, "Con estilo retirado"), (points, "Puntos")):
        w.node(id_, name)
    client = w.client("read")
    feature = w.ask(client, "WFS", wfs, points, params=GETFEATURE).json()["features"][0]["id"]
    action = update("alcada", "13", by_id(feature))
    kept = s.create("applications", name="Antes mantenimiento", title="Antes mantenimiento", type="I", srs="EPSG:25831", appPrivate=False,
                    isUnavailable=True)
    s.create("application-trees", application=s.ref("applications", kept), tree=s.ref("trees", w.tree), order=1)
    s.link("applications", kept, "availableRoles", s.ref("roles", w.roles["read"]))
    blocked = s.create("territories", name="Antes bloqueado", code="ANTES", blocked=True)
    user = int(s.sql(f"SELECT use_id FROM stm_user WHERE use_user = '{w.users['read']}'")[0][0])
    s.create("user-configurations", user=s.ref("users", user), role=s.ref("roles", w.roles["read"]), territory=s.ref("territories", blocked),
             appliesToChildrenTerritories=False)
    s.create("cartography-availabilities", cartography=s.ref("cartographies", layer), territory=s.ref("territories", blocked))
    made |= dict(wms=wms, wfs=wfs, layer=layer, gone=gone, points=points, action=action, maintenance=kept, blocked=blocked, app=w.app,
                 users=w.users, roles=w.roles, groups=w.groups)
    made["seen"] = {"blocked": blocked in territories(s, client), "maintenance": profile(s, client, kept),
                    "transaction": transact(s, client, wfs, points, action).status_code,
                    "body": w.ask(client, "WFS", wfs, points, "POST", data=BODY, headers=XML).status_code,
                    "rows": s.sql("SELECT pse_id, pse_name, pse_value FROM stm_par_ser ORDER BY 1")}
    file(s).write_text(json.dumps(made, indent=1))


def profile(s: Stack, client: Client, app: int, territory: int = MENORCA) -> int:
    return client.get(f"{s.base}/backend/api/config/client/profile/{app}/{territory}").status_code


def territories(s: Stack, client: Client) -> set[int]:
    answer = client.get(f"{s.base}/backend/api/config/client/territory?size=200")
    assert answer.ok, f"territories of the user: {answer.status_code}"
    return {t["id"] for t in answer.json()["content"]}


def old(s: Stack) -> dict:
    if not file(s).exists():
        raise Unavailable("nothing was saved on 1.3.0: run.py --before")
    if s.sql("SELECT count(*) FROM information_schema.columns WHERE table_name = 'stm_par_ser' AND column_name = 'pse_use'") == [["0"]]:
        raise Unavailable("the stack is still on 1.3.0")
    made = json.loads(file(s).read_text())
    world = World.__new__(World)
    world.s, world.app, world.users, world.roles, world.groups = s, made["app"], made["users"], made["roles"], made["groups"]
    world.password = s.secrets["USER_PASSWORD"]
    s.__dict__["world"] = world
    return made


def blocked_territories(s: Stack) -> str:
    made = old(s)
    listed = s.sql("SELECT ter_id, ter_name FROM stm_territory WHERE ter_blocked = true")
    assert [str(made["blocked"]), "Antes bloqueado"] in listed, f"the documented query lists {listed}"
    now = made["blocked"] in territories(s, s.world.client("read"))
    assert made["seen"]["blocked"] and not now, f"seen in 1.3.0: {made['seen']['blocked']}, in 1.3.1: {now}"
    return "seen in 1.3.0, not in 1.3.1; still blocked in the database and listed by the query"


def layer_styles(s: Stack) -> str:
    made = old(s)
    listed = s.sql("SELECT g.geo_id, g.geo_name, g.geo_layers, s.sgi_name FROM stm_geoinfo g JOIN stm_sty_gi s ON s.sgi_giid = g.geo_id"
                   " WHERE s.sgi_default = true")
    assert {str(made["layer"]), str(made["gone"])} <= {r[0] for r in listed}, f"the documented query lists {listed}"
    page, since = s.viewer(), time.time()
    from .styles import tick
    seen = set()
    for title in ("Con estilo", "Con estilo retirado"):
        tick(page, title)
    for _ in range(40):
        page.wait_for_timeout(300)
        seen = {word for word in ("label", "retirado") for a in s.asked(since, f"STYLES={word}") if "getmap" in a["uri"].lower()}
        if len(seen) == 2:
            break
    shot = s.evidence(page, "upgrade-styles")
    assert seen == {"label", "retirado"}, f"STYLES received: {seen}"
    return f"the default style is asked for after the upgrade, the removed one too; {shot}"


def parameter_rows(s: Stack) -> str:
    made = old(s)
    now = {r[0]: r[1:] for r in s.sql("SELECT pse_id, pse_name, pse_value, coalesce(pse_use, ''), coalesce(pse_rule, ''), pse_type FROM stm_par_ser")}
    changed = [r for r in made["seen"]["rows"] if now[r[0]][:2] != r[1:]]
    assert not changed, f"names or values changed: {changed}"
    owners = {"WMS": made["wms"], "WFS": made["wfs"]}
    wrong = []
    for kind, _, name, _, want in ROWS:
        row = s.sql(f"SELECT coalesce(pse_use, ''), coalesce(pse_rule, ''), length(pse_value) FROM stm_par_ser JOIN stm_service ON ser_id = pse_serid"
                    f" WHERE pse_name = '{name}' AND ser_name LIKE 'Antes%'")[0]
        if tuple(row[:2]) != want:
            wrong.append((kind, name, row, want))
        if name == "LARGO":
            length = row[2]
    assert not wrong and owners, f"use and rule after the upgrade: {wrong}"
    assert length == "250", f"a 300-character value was stored with {length}"
    report = (s.source / "docs/upgrade/1.3.0-to-1.3.1-parameter-report.sql").read_text()
    listed = {r[7] for r in s.sql(report) if len(r) > 7}
    assert {"singleTile", "nombre con espacios", "TIME", "SOBRA"} <= listed, f"the report lists {listed}"
    _, got = sent(s, lambda: s.world.ask(s.world.client("read"), "WMS", made["wms"], made["layer"], params=GETMAP))
    assert got.get("FORMAT_OPTIONS") == "dpi:96" and not {"TIME", "SOBRA", "NOMBRE CON ESPACIOS"} & set(got), f"sent {got}"
    return f"{len(ROWS)} kinds of row got the documented use and rule, no name or value changed; 300 characters were cut to 250 in 1.3.0"


def wfs_edit(s: Stack) -> str:
    made = old(s)
    w = s.world
    assert s.sql("SELECT count(*) FROM stm_service WHERE ser_accept_post <> 'OFF' OR ser_transaction") == [["0"]], "a service allows bodies"
    reader, writer = w.client("read"), w.client("write")
    after = transact(s, writer, made["wfs"], made["points"], made["action"]).status_code
    body = w.ask(reader, "WFS", made["wfs"], made["points"], "POST", data=BODY, headers=XML).status_code
    assert after in REFUSED and body in REFUSED, f"after the upgrade: transaction {after}, body {body}"
    s.patch("services", made["wfs"], allowTransaction=True, acceptPost="AUTHENTICATED")
    s.patch("cartography-group-roles", f"{made['groups']['write']}-{made['roles']['write']}", access="readWrite")
    s.link("cartography-groups", made["groups"]["write"], "members", s.ref("cartographies", made["points"]))
    s.create("service-parameters", name="NAMESPACES", value=f"xmlns(menorca,{NS})", type="WFS", use="REQUEST", rule="FIXED",
             service=s.ref("services", made["wfs"]))
    time.sleep(1)
    done = {"write": transact(s, w.client("write"), made["wfs"], made["points"], made["action"]).status_code,
            "read": transact(s, w.client("read"), made["wfs"], made["points"], made["action"]).status_code,
            "body": w.ask(w.client("read"), "WFS", made["wfs"], made["points"], "POST", data=BODY, headers=XML).status_code}
    assert done["write"] == 200 and done["read"] in REFUSED and done["body"] == 200, f"after the documented steps: {done}"
    return f"1.3.0: a reader's transaction {made['seen']['transaction']}; upgraded: {after}; after the documented steps: {done}"


def maintenance(s: Stack) -> str:
    made = old(s)
    listed = s.sql("SELECT app_id, app_name FROM stm_app WHERE app_unavailable = true")
    assert [str(made["maintenance"]), "Antes mantenimiento"] in listed, f"the documented query lists {listed}"
    now = profile(s, s.world.client("read"), made["maintenance"])
    assert now in (401, 403, 404, 503), f"the map of an application in maintenance: {now}"
    return f"profile {made['seen']['maintenance']} in 1.3.0, {now} in 1.3.1; listed by the query"


def task_parameters(s: Stack) -> str:
    old(s)
    line = [x for x in s.docker("logs", s.container("backend")).splitlines() if "Declared client parameters on tasks" in x]
    if not line:
        raise Unavailable("the log names no task; the showcase may have no locator or proxied API task: check stm_task by hand")
    return line[0][-200:]


def check_script(s: Stack) -> str:
    script = (s.source / "docs/upgrade/sql/upgrade-check.postgresql.sql").read_text()
    counts = "SELECT count(*), max(orderexecuted) FROM databasechangelog"
    first = s.sql(counts)
    done = subprocess.run(["docker", "exec", "-i", s.container("postgres"), "psql", "-U", "sitmun3", "-d", "sitmun3"],
                          input=script, capture_output=True, text=True)
    text = done.stdout + done.stderr
    assert "RESULT: READY" in text and "Installed version" in text and s.sql(counts) == first, f"the check says: {text[-500:]}"
    return next(x for x in text.splitlines() if "Installed version" in x).strip() + "; RESULT: READY; changelog unchanged"
