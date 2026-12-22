"""Run the checks and write one result per claim.

    run.py --stack fresh [--area layers ...] [--since 1.3.1] [--id ID ...] --results DIR

A check is a function `<module>.<name>` in checks/, given a Stack. It returns
the evidence (a short text) or raises: AssertionError means the claim is
false, Unavailable means it could not be tried. Several claims can share one
check, which then runs once.

Results are kept in DIR/results.yaml. A claim that nothing ran for stays
"not verified". Results of manual and e2e claims are recorded by hand:

    run.py --record ID verified "what was seen" --results DIR
"""
from __future__ import annotations

import argparse
import datetime
import importlib
import sys
import traceback
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "screenshots")]

import claims as checklist  # noqa: E402

STATES = ("verified", "docs wrong", "bug", "not verified")


def entry(state: str, evidence: str, how: str) -> dict:
    return {"state": state, "evidence": evidence, "how": how,
            "when": datetime.datetime.now().isoformat(timespec="seconds")}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--results", required=True, type=Path)
    ap.add_argument("--stack", choices=("fresh", "upgrade"), default="fresh")
    ap.add_argument("--area", nargs="*", default=[])
    ap.add_argument("--id", nargs="*", default=[])
    ap.add_argument("--since", default="")
    ap.add_argument("--check", nargs="*", default=[], help="only checks whose name starts with one of these, such as proxy.")
    ap.add_argument("--before", action="store_true", help="on the old release: make the data the upgrade checks compare")
    ap.add_argument("--record", nargs=3, metavar=("ID", "STATE", "EVIDENCE"))
    args = ap.parse_args()

    args.results.mkdir(parents=True, exist_ok=True)
    out = args.results / "results.yaml"
    results = yaml.safe_load(out.read_text()) or {} if out.exists() else {}
    every = [(f.stem, c) for f, group in checklist.load().items() for c in group]

    def save() -> None:
        out.write_text(yaml.safe_dump(results, allow_unicode=True, sort_keys=False, width=110))

    for _, c in every:
        results.setdefault(c["id"], entry("not verified", "nothing ran", next(iter(c["check"]))))
    if args.record:
        claim, state, evidence = args.record
        if claim not in results or state not in STATES:
            sys.exit(f"unknown claim, or a state that is not one of {STATES}")
        results[claim] = entry(state, evidence, "by hand")
        save()
        return 0

    chosen = [c for area, c in every if (not args.area or area in args.area) and (not args.id or c["id"] in args.id)
              and (not args.since or c["since"] == args.since)]
    checks: dict[str, list[str]] = {}
    for c in chosen:
        script = c["check"].get("script", "")
        # The upgrade checks compare with data made on the old release, which only that stack has.
        if script and script.startswith(tuple(args.check) or "") and script.startswith("upgrade.") <= (args.stack == "upgrade"):
            checks.setdefault(c["check"]["script"], []).append(c["id"])

    from checks.stack import Stack, Unavailable
    with Stack(args.stack, args.results) as stack:
        if args.before:
            from checks import upgrade
            upgrade.before(stack)
            return 0
        for name, ids in checks.items():
            module, _, function = name.partition(".")
            try:
                check = getattr(importlib.import_module(f"checks.{module}"), function)
            except (ModuleNotFoundError, AttributeError):
                state, evidence = "not verified", f"no check {name} yet"
            else:
                try:
                    state, evidence = "verified", check(stack) or "passed"
                except Unavailable as reason:
                    state, evidence = "not verified", str(reason)
                except AssertionError as failure:
                    state, evidence = "bug", f"to classify: {failure}"
                except Exception:
                    state, evidence = "not verified", "the check broke: " + traceback.format_exc(limit=-2)
            print(f"{state:13} {name}: {evidence.strip().splitlines()[-1][:400]}")
            for i in ids:
                results[i] = entry(state, evidence, name)
            save()
    count = {s: sum(results[c["id"]]["state"] == s for c in chosen) for s in STATES}
    print(count)
    return 0 if count["verified"] == len(chosen) else 1


if __name__ == "__main__":
    sys.exit(main())
