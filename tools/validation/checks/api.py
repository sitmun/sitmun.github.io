"""Claims on the administration API."""
from __future__ import annotations

from .stack import MENORCA, Stack


def ids(s: Stack) -> str:
    first = s.create("roles", name="Validación id A")
    second = s.api("POST", "roles", json={"id": first, "name": "Validación id B"})
    new = int(second.headers["Location"].rsplit("/", 1)[1])
    assert second.status_code == 201 and new != first, f"POST with id {first}: {second.status_code} {second.headers.get('Location')}"
    kept = s.api("GET", f"roles/{first}").json()["name"]
    assert kept == "Validación id A", f"the posted id overwrote the row: {kept}"
    changed = s.api("PUT", f"roles/{new}", json={"name": "Validación id C"})
    assert changed.ok, f"PUT to a known id: {changed.status_code}"
    unknown = s.api("PUT", "roles/99999999", json={"name": "Validación id D"})
    assert unknown.status_code == 405, f"PUT to an unknown id: {unknown.status_code}"
    return f"POST with id {first} created {new}; PUT to an unknown id answered 405"


def delete_translations(s: Stack) -> str:
    language = s.api("GET", "languages").json()["_embedded"]["languages"][0]["_links"]["self"]["href"].rsplit("/", 1)[1]
    service = s.service("Validación traducciones")
    layer = s.create("cartographies", name="Validación traducciones", layers=["menorca:zones"], blocked=False,
                     queryableFeatureAvailable=False, queryableFeatureEnabled=False,
                     service=s.ref("services", service))
    style = s.create("cartography-styles", name="border", title="Contorno", defaultStyle=False, cartography=s.ref("cartographies", layer))
    for column, element in (("Cartography.name", layer), ("CartographyStyle.title", style)):
        s.create("translations", element=element, column=column, language=s.ref("languages", int(language)), translation="traducido")
    count = f"SELECT count(*) FROM stm_translation WHERE tra_eleid IN ({layer}, {style}) AND tra_name = 'traducido'"
    assert s.sql(count) == [["2"]], "the two translations were not stored"
    assert s.api("DELETE", f"cartographies/{layer}").ok, "the layer was not deleted"
    left = s.sql(count)
    assert left == [["0"]], f"{left[0][0]} translations left after deleting the layer"
    return "deleting a layer deleted its translation and its style's"


def proxy_parameter(s: Stack) -> str:
    """The `proxy` system parameter replaces the public proxy address of the layers' services, and not that of tasks."""
    service = s.service("Dirección del proxy")
    s.world.node(s.layer(s.world, "Dirección del proxy", service, ["zones"]), "Dirección del proxy")
    reader, other = s.world.client("read"), "https://proxy.example.org/middleware"

    def addresses() -> tuple[set[str], set[str]]:
        profile = reader.get(f"{s.base}/backend/api/config/client/profile/{s.world.app}/{MENORCA}").json()
        host = lambda url: url.split("/proxy/")[0]
        return ({host(x["url"]) for x in profile["services"] if "/proxy/" in (x.get("url") or "")},
                {host(x["url"]) for x in profile["tasks"] if "/proxy/" in (x.get("url") or "")})

    before = addresses()
    row = s.create("configuration-parameters", name="proxy", value=other)
    try:
        after = addresses()
    finally:
        s.api("DELETE", f"configuration-parameters/{row}")
    assert before[0] == {f"{s.base}/middleware"} and after[0] == {other}, f"services before {before[0]}, after {after[0]}"
    assert after[1] == before[1], f"tasks before {before[1]}, after {after[1]}"
    return f"services {before[0]} -> {after[0]}; tasks {before[1]} stay"
