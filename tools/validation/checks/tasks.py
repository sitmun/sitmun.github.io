"""Claims on the tasks and controls of the viewer."""
from __future__ import annotations

import json
import tempfile
from pathlib import Path

import claims as checklist

from .stack import Stack
from .viewer import loaded


def declaring_controls(s: Stack) -> str:
    """The page lists, by the Spanish name of their task, the controls that have an options schema."""
    rows = s.sql("SELECT DISTINCT tui_name, tra_name FROM stm_tsk_ui JOIN stm_task ON tas_tuiid = tui_id"
                 " JOIN stm_translation ON tra_eleid = tas_id AND tra_column = 'Task.name'"
                 " JOIN stm_language ON lan_id = tra_lanid AND lan_shortname = 'es' WHERE tui_schema IS NOT NULL")
    names: dict[str, set[str]] = {}
    for control, name in rows:
        names.setdefault(control, set()).add(name)
    declared = {row[0] for row in s.sql("SELECT tui_name FROM stm_tsk_ui WHERE tui_schema IS NOT NULL")}
    page = checklist.HERE.parents[1] / "docs/usuario/manual/administrador/tareas/basicas/index.md"
    sentence = next(line for line in page.read_text().splitlines() if line.startswith("Declaran sus opciones "))
    missing = {c: names.get(c, "no Spanish name") for c in declared if not any(n in sentence for n in names.get(c, ()))}
    assert declared and not missing, f"not listed on the page: {missing}"
    return f"{len(declared)} controls have a schema and the page lists them all"


POINTS = '{"type":"FeatureCollection","features":[{"type":"Feature","properties":{"nom":"a"},"geometry":{"type":"Point","coordinates":[4.05,39.95]}}]}'


def drop_file(s: Stack) -> str:
    """A GeoJSON dropped on the map becomes a work layer only when the task allows it."""
    task, stored = s.sql("SELECT tas_id, coalesce(tas_params::text, '') FROM stm_task JOIN stm_tsk_ui ON tui_id = tas_tuiid"
                         " WHERE tui_name = 'sitna.dataLoader' ORDER BY tas_id LIMIT 1")[0]
    seen = {}
    file = Path(tempfile.mkdtemp()) / "puntos.geojson"
    file.write_text(POINTS)
    try:
        for allowed in (False, True):
            s.patch("tasks", task, properties={"parameters": [{"name": "enableDragAndDrop", "type": "boolean", "value": str(allowed).lower()}]})
            page = s.viewer()
            loaded(page)
            # A drop made in the page has no real file, and the map refuses it.
            box = page.locator(".tc-map").first.bounding_box()
            at = {"x": box["x"] + box["width"] / 2, "y": box["y"] + box["height"] / 2}
            data = {"items": [], "files": [str(file)], "dragOperationsMask": 1}
            browser = page.context.new_cdp_session(page)
            for event in ("dragEnter", "dragOver", "drop"):
                browser.send("Input.dispatchDragEvent", {"type": event, **at, "data": data})
            page.wait_for_timeout(4000)
            seen[allowed] = page.evaluate("() => TC.Map.get(document.querySelector('.tc-map')).workLayers.map(l => l.title || l.id)")
            s.evidence(page, f"drop-file-{allowed}")
    finally:
        s.patch("tasks", task, properties=json.loads(stored) if stored else None)
    new = [title for title in seen[True] if title not in seen[False]]
    assert any("puntos" in title for title in new) and not any("puntos" in title for title in seen[False]), seen
    return f"work layers without and with the option: {seen}"
