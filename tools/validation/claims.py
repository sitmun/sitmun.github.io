"""Compare the checklist in claims/ with the documentation it was written from.

A passage is one paragraph, list item, table row, admonition title or code
block of a page. A claim quotes a passage and keeps the hash of its text.

    claims.py --base origin/main     report the gaps, exit 1 if there are any
    claims.py --base ... --passages  list the changed passages, to write claims
    claims.py --base ... --mentions 1.3.0
                                     list the unchanged passages that name a version:
                                     notes on its behavior that may be out of date
    claims.py --stamp ID ...         accept the current text of those claims
    claims.py --stamp                fill in the claims that have no hash yet

It reports changed passages with no claim, claims whose text changed, claims
whose passage is gone, and known-bug notes that were removed with no claim
saying the bug is fixed. A passage that says nothing to check goes in
claims/ignored.yaml with the reason.
"""
from __future__ import annotations

import argparse
import hashlib
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CLAIMS = HERE / "claims"
ITEM = re.compile(r"^\s*([-*]|\d+\.)\s")
STRUCTURE = re.compile(r"^(#|\[\]\(\)\{|\|[\s:|-]+\|?$|\{ |</?div|</?figure)")
BUG_NOTE = re.compile(r"!!! bug .*?\(sitmun/sitmun#(\d+)\)")
CHECKS = ("script", "e2e", "manual")


@dataclass(frozen=True)
class Passage:
    page: str
    section: str
    text: str

    @property
    def hash(self) -> str:
        return hashlib.sha256(self.text.encode()).hexdigest()[:12]


def passages(page: str, markdown: str) -> list[Passage]:
    out: list[Passage] = []
    section, block, fence = "", [], None

    def flush() -> None:
        text = " ".join(" ".join(block).split())
        block.clear()
        if text and not STRUCTURE.match(text):
            out.append(Passage(page, section, text))

    body = re.sub(r"\A---\n(.*?)\n---\n", lambda m: m.group(1) + "\n\n", markdown, flags=re.S)
    for line in body.splitlines():
        bare = line.strip()
        if fence:
            block.append(bare)
            if bare == fence:
                fence = None
                flush()
            continue
        if bare.startswith("```"):
            flush()
            block.append(bare)
            fence = "```"
        elif bare.startswith("#"):
            flush()
            section = re.sub(r"\s*\{.*\}$", "", bare.lstrip("# "))
        elif not bare:
            flush()
        elif bare.startswith("|"):
            flush()
            block.append(bare)
            flush()
        elif ITEM.match(line) or bare.startswith("!!!") or bare.startswith("==="):
            flush()
            block.append(bare)
            if not ITEM.match(line):
                flush()
        else:
            block.append(bare)
    flush()
    return out


def git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, check=True).stdout


def current() -> dict[str, list[Passage]]:
    docs = ROOT / "docs"
    return {str(p.relative_to(docs)): passages(str(p.relative_to(docs)), p.read_text(encoding="utf-8"))
            for p in sorted(docs.rglob("*.md"))}


def at(ref: str) -> dict[str, list[Passage]]:
    names = [n for n in git("ls-tree", "-r", "--name-only", ref, "docs").splitlines() if n.endswith(".md")]
    return {n.removeprefix("docs/"): passages(n.removeprefix("docs/"), git("show", f"{ref}:{n}")) for n in names}


def load() -> dict[Path, list[dict]]:
    files = {f: yaml.safe_load(f.read_text(encoding="utf-8")) or [] for f in sorted(CLAIMS.glob("*.yaml"))
             if f.name != "ignored.yaml"}
    seen: set[str] = set()
    for f, claims in files.items():
        for c in claims:
            missing = {"id", "page", "quote", "since", "claim", "check"} - c.keys()
            if missing or c["id"] in seen or len(c["check"]) != 1 or next(iter(c["check"])) not in CHECKS:
                sys.exit(f"{f.name}: {c.get('id')}: bad claim (missing {sorted(missing)}, repeated id or check)")
            seen.add(c["id"])
    return files


def ignored() -> list[dict]:
    f = CLAIMS / "ignored.yaml"
    return yaml.safe_load(f.read_text(encoding="utf-8")) or [] if f.exists() else []


def find(docs: dict[str, list[Passage]], claim: dict) -> Passage | None:
    """The passage a claim is about: by hash, or by its quote when the text moved on."""
    page = docs.get(claim["page"], [])
    by_hash = next((p for p in page if p.hash == claim.get("hash")), None)
    return by_hash or next((p for p in page if " ".join(claim["quote"].split()) in p.text), None)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", default="origin/main")
    ap.add_argument("--passages", action="store_true")
    ap.add_argument("--mentions", metavar="VERSION")
    ap.add_argument("--stamp", nargs="*", metavar="ID")
    args = ap.parse_args()

    docs, files = current(), load()
    if args.stamp is not None:
        for f, claims in files.items():
            for c in claims:
                if c["id"] in args.stamp or (not args.stamp and "hash" not in c):
                    p = find(docs, {**c, "hash": None})
                    if not p:
                        sys.exit(f"{c['id']}: no passage in {c['page']} contains its quote")
                    c["section"], c["hash"] = p.section, p.hash
            order = ("id", "page", "section", "since", "fixes", "claim", "quote", "hash", "check")
            f.write_text(yaml.safe_dump([{k: c[k] for k in order if k in c} for c in claims],
                                        allow_unicode=True, sort_keys=False, width=110), encoding="utf-8")
        return 0

    base = git("merge-base", args.base, "HEAD").strip()
    old = at(base)
    known = {(p.page, p.text) for page in old.values() for p in page}
    changed = [p for page in docs.values() for p in page if (p.page, p.text) not in known]
    if args.passages:
        for p in changed:
            print(f"{p.page} § {p.section}\n  {p.text}")
        return 0

    if args.mentions:
        for page in docs.values():
            for p in page:
                if args.mentions in p.text and (p.page, p.text) in known:
                    print(f"{p.page} § {p.section}\n  {p.text}")
        return 0

    claims = [c for group in files.values() for c in group]
    covered: set[tuple[str, str]] = set()
    problems: list[str] = []
    for c in claims + ignored():
        p = find(docs, c)
        name = c.get("id", f"ignored: {c['quote'][:50]}")
        if not p:
            problems.append(f"GONE      {name}: {c['page']} no longer has its passage")
            continue
        covered.add((p.page, p.hash))
        if "id" in c and p.hash != c.get("hash"):
            problems.append(f"CHANGED   {name}: {c['page']} § {p.section}")
    problems += [f"NO CLAIM  {p.page} § {p.section}: {p.text[:110]}" for p in changed
                 if (p.page, p.hash) not in covered]

    fixed = {n for c in claims for n in c.get("fixes", [])}
    notes = lambda tree: {int(n) for page in tree.values() for p in page for n in BUG_NOTE.findall(p.text)}
    problems += [f"NO CLAIM  the note about sitmun/sitmun#{n} was removed: say in a claim that it is fixed"
                 for n in sorted(notes(old) - notes(docs) - fixed)]
    print("\n".join(problems))
    print(f"{len(claims)} claims, {len(changed)} changed passages since {base[:9]}, {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
