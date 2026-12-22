"""Claims on the tasks and controls of the viewer."""
from __future__ import annotations

import claims as checklist

from .stack import Stack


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
