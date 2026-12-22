#!/usr/bin/env python3
"""Create the test layers in the local GeoServer. A second run changes nothing.

Workspace menorca (namespace http://sitmun.validation/menorca), EPSG:25831:
    faros     points, editable; "secret" is the field nobody should see
    zones     polygons, one over each group of faros
    camins    lines
    illa      group of zones and camins
Workspace privat: zones_privades, which needs the user and password.
Workspace cat: municipis, what sitmun's two GeoServer E2E specs expect.
"""
from __future__ import annotations

import argparse
import json
import time
import urllib.error
import urllib.request
from base64 import b64encode
from pathlib import Path

NAMESPACES = {"menorca": "http://sitmun.validation/menorca", "privat": "http://sitmun.validation/privat",
              "cat": "http://sitmun.e2e/catalunya"}
STRING, INT, DOUBLE, DATE = "java.lang.String", "java.lang.Integer", "java.lang.Double", "java.sql.Date"
JTS = "org.locationtech.jts.geom."

Rows = list[tuple[str, dict]]


def square(x: float, y: float, side: float) -> str:
    return " ".join(f"{a} {b}" for a, b in
                    [(x, y), (x + side, y), (x + side, y + side), (x, y + side), (x, y)])


FAROS: Rows = [(f"{x} {y}", dict(codi=c, nom=n, alcada=h, revisat=d, secret=f"intern-{c}")) for c, n, h, d, x, y in [
    ("F1", "Far de Punta Nati", 13, "2025-03-10", 571500, 4434300),
    ("F2", "Far de Ciutadella", 13, "2025-04-22", 569300, 4427400),
    ("F3", "Far d'Artrutx", 34, "2024-11-05", 568900, 4419800),
    ("F4", "Far de Cavalleria", 15, "2025-06-18", 591900, 4438000),
    ("F5", "Far de Favàritx", 28, "2025-09-30", 605300, 4427900),
    ("F6", "Far de Sant Carles", 13, "2024-02-14", 608700, 4413700)]]
ZONES: Rows = [(square(x, y, 9000), dict(codi=c, nom=n, superficie=8100.0)) for c, n, x, y in [
    ("Z1", "Ponent", 567000, 4419000), ("Z2", "Centre", 584000, 4422000), ("Z3", "Llevant", 599500, 4413000)]]
CAMINS: Rows = [("569300 4427400 580000 4425000 591000 4424000 608700 4413700", dict(codi="C1", nom="Camí de ponent a llevant"))]
MUNICIPIS: Rows = [(square(x, y, 4000), dict(codimuni=c, nommuni=n, nomcomar=k, aream5000=a)) for c, n, k, a, x, y in [
    ("080018", "Abrera", "Baix Llobregat", 19.9, 407000, 4594000),
    ("081141", "Martorell", "Baix Llobregat", 12.8, 411500, 4591000)]]

TYPES = [  # workspace, name, geometry, attributes, rows
    ("menorca", "faros", "Point", dict(codi=STRING, nom=STRING, alcada=INT, revisat=DATE, secret=STRING), FAROS),
    ("menorca", "zones", "Polygon", dict(codi=STRING, nom=STRING, superficie=DOUBLE), ZONES),
    ("menorca", "camins", "LineString", dict(codi=STRING, nom=STRING), CAMINS),
    ("privat", "zones_privades", "Polygon", dict(codi=STRING, nom=STRING, superficie=DOUBLE), ZONES),
    ("cat", "municipis", "MultiPolygon", dict(codimuni=STRING, nommuni=STRING, nomcomar=STRING, aream5000=DOUBLE), MUNICIPIS),
]


def polygon(fill: str, opacity: float, stroke: str, label: bool = False) -> str:
    text = ('<TextSymbolizer><Label><ogc:PropertyName>nom</ogc:PropertyName></Label><Font><CssParameter name="font-size">16'
            '</CssParameter></Font><Fill><CssParameter name="fill">#222222</CssParameter></Fill></TextSymbolizer>') if label else ""
    return (f'<PolygonSymbolizer><Fill><CssParameter name="fill">{fill}</CssParameter><CssParameter name="fill-opacity">{opacity}'
            f'</CssParameter></Fill><Stroke><CssParameter name="stroke">{stroke}</CssParameter><CssParameter name="stroke-width">3'
            f'</CssParameter></Stroke></PolygonSymbolizer>{text}')


def mark(shape: str, fill: str) -> str:
    return (f'<PointSymbolizer><Graphic><Mark><WellKnownName>{shape}</WellKnownName><Fill><CssParameter name="fill">{fill}'
            '</CssParameter></Fill><Stroke><CssParameter name="stroke">#ffffff</CssParameter></Stroke></Mark><Size>18</Size>'
            '</Graphic></PointSymbolizer>')


LINE = ('<LineSymbolizer><Stroke><CssParameter name="stroke">#8e24aa</CssParameter><CssParameter name="stroke-width">4'
        '</CssParameter></Stroke></LineSymbolizer>')
STYLES = {"border": ("Contorn", polygon("#ffffff", 0.05, "#1565c0")), "label": ("Amb etiqueta", polygon("#ffb300", 0.45, "#e65100", True)),
          "blau": ("Cercle blau", mark("circle", "#1565c0")), "vermell": ("Triangle vermell", mark("triangle", "#d32f2f")),
          "cami": ("Camí", LINE)}
LAYER_STYLES = {"menorca:zones": ("border", ["label"]), "menorca:faros": ("blau", ["vermell"]), "menorca:camins": ("cami", []),
                "privat:zones_privades": ("label", ["border"]), "cat:municipis": ("polygon", [])}


class GeoServer:
    def __init__(self, url: str, password: str):
        self.url = url.rstrip("/")
        self.auth = "Basic " + b64encode(f"admin:{password}".encode()).decode()

    def call(self, method: str, path: str, body: str | dict | None = None, kind: str = "application/json") -> tuple[int, str]:
        data = json.dumps(body).encode() if isinstance(body, dict) else body.encode() if body else None
        request = urllib.request.Request(self.url + path, data, {"Authorization": self.auth, "Content-Type": kind}, method=method)
        try:
            with urllib.request.urlopen(request, timeout=60) as answer:
                return answer.status, answer.read().decode()
        except urllib.error.HTTPError as error:
            return error.code, error.read().decode()

    def ensure(self, path: str, collection: str, body: str | dict, kind: str = "application/json") -> bool:
        if self.call("GET", f"/rest/{path}.json")[0] == 200:
            return False
        status, text = self.call("POST", f"/rest/{collection}", body, kind)
        assert status in (200, 201), f"{collection}: {status} {text[:300]}"
        return True

    def wait(self) -> None:
        for _ in range(90):
            try:
                if self.call("GET", "/rest/about/version.json")[0] == 200:
                    return
            except OSError:
                pass
            time.sleep(2)
        raise SystemExit("GeoServer does not answer")


def sld(name: str, title: str, symbols: str) -> str:
    return ('<StyledLayerDescriptor version="1.0.0" xmlns="http://www.opengis.net/sld" xmlns:ogc="http://www.opengis.net/ogc">'
            f"<NamedLayer><Name>{name}</Name><UserStyle><Title>{title}</Title><Abstract>Estil {name} de les proves</Abstract>"
            f"<FeatureTypeStyle><Rule><Title>{title}</Title>{symbols}</Rule></FeatureTypeStyle></UserStyle></NamedLayer></StyledLayerDescriptor>")


def geometry(kind: str, positions: str) -> str:
    srs = 'srsName="urn:ogc:def:crs:EPSG::25831"'
    if kind == "Point":
        return f"<gml:Point {srs}><gml:pos>{positions}</gml:pos></gml:Point>"
    if kind == "LineString":
        return f"<gml:LineString {srs}><gml:posList>{positions}</gml:posList></gml:LineString>"
    body = f"<gml:exterior><gml:LinearRing><gml:posList>{positions}</gml:posList></gml:LinearRing></gml:exterior>"
    if kind == "Polygon":
        return f"<gml:Polygon {srs}>{body}</gml:Polygon>"
    return f"<gml:MultiSurface {srs}><gml:surfaceMember><gml:Polygon>{body}</gml:Polygon></gml:surfaceMember></gml:MultiSurface>"


def insert(ws: str, name: str, kind: str, rows: Rows) -> str:
    members = "".join(
        f"<{ws}:{name}><{ws}:geom>{geometry(kind, at)}</{ws}:geom>"
        + "".join(f"<{ws}:{k}>{v}</{ws}:{k}>" for k, v in values.items()) + f"</{ws}:{name}>" for at, values in rows)
    return ('<wfs:Transaction service="WFS" version="1.1.0" xmlns:wfs="http://www.opengis.net/wfs" xmlns:gml="http://www.opengis.net/gml" '
            f'xmlns:{ws}="{NAMESPACES[ws]}"><wfs:Insert>{members}</wfs:Insert></wfs:Transaction>')


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--url", required=True)
    ap.add_argument("--secrets", required=True, type=Path)
    args = ap.parse_args()
    secrets = dict(line.split("=", 1) for line in args.secrets.read_text().splitlines())
    gs = GeoServer(args.url, secrets["GEOSERVER_PASSWORD"])
    gs.wait()

    for ws, uri in NAMESPACES.items():
        gs.ensure(f"namespaces/{ws}", "namespaces", {"namespace": {"prefix": ws, "uri": uri}})
        gs.ensure(f"workspaces/{ws}/datastores/{ws}", f"workspaces/{ws}/datastores", {"dataStore": {
            "name": ws, "connectionParameters": {"entry": [{"@key": "dbtype", "$": "geopkg"}, {"@key": "namespace", "$": uri},
                                                           {"@key": "database", "$": f"file:{ws}.gpkg"}]}}})
    for name, (title, symbols) in STYLES.items():
        gs.ensure(f"styles/{name}", f"styles?name={name}", sld(name, title, symbols), "application/vnd.ogc.sld+xml")
    for ws, name, kind, fields, rows in TYPES:
        attributes = [{"name": "geom", "binding": JTS + kind, "nillable": True}] + [
            {"name": k, "binding": v, "nillable": True} for k, v in fields.items()]
        created = gs.ensure(f"workspaces/{ws}/datastores/{ws}/featuretypes/{name}", f"workspaces/{ws}/datastores/{ws}/featuretypes", {
            "featureType": {"name": name, "title": name.replace("_", " ").capitalize(), "srs": "EPSG:25831",
                            "nativeBoundingBox": {"minx": 400000, "maxx": 630000, "miny": 4400000, "maxy": 4600000, "crs": "EPSG:25831"},
                            "latLonBoundingBox": {"minx": 1.8, "maxx": 4.6, "miny": 39.7, "maxy": 41.6, "crs": "EPSG:4326"},
                            "attributes": {"attribute": attributes}}})
        default, others = LAYER_STYLES[f"{ws}:{name}"]
        gs.call("PUT", f"/rest/layers/{ws}:{name}.json", {"layer": {"defaultStyle": {"name": default},
                                                                  "styles": {"style": [{"name": s} for s in others]}}})
        if created:
            status, text = gs.call("POST", "/wfs", insert(ws, name, kind, rows), "text/xml")
            assert "totalInserted" in text and f">{len(rows)}<" in text, f"{name}: {status} {text[:500]}"
    gs.ensure("workspaces/menorca/layergroups/illa", "workspaces/menorca/layergroups", {"layerGroup": {
        "name": "illa", "title": "Illa", "mode": "SINGLE",
        "publishables": {"published": [{"@type": "layer", "name": "menorca:zones"}, {"@type": "layer", "name": "menorca:camins"}]},
        "bounds": {"minx": 564669, "maxx": 628044, "miny": 4405298, "maxy": 4439292, "crs": "EPSG:25831"}}})
    for kind in ("wms", "wfs"):  # the administrator copies the title and the abstract of a service
        status, text = gs.call("PUT", f"/rest/services/{kind}/settings.json", {kind: {
            "title": f"Menorca de prueba ({kind.upper()})", "abstrct": "Datos inventados para las comprobaciones"}})
        assert status == 200, f"{kind} title: {status} {text[:300]}"
    gs.call("POST", "/rest/security/acl/layers.json", {"privat.*.r": "ADMIN"})
    print("GeoServer ready: " + ", ".join(f"{t[0]}:{t[1]}" for t in TYPES))


if __name__ == "__main__":
    main()
