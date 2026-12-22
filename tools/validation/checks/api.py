"""Claims on the administration API."""
from __future__ import annotations

from .stack import Stack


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
