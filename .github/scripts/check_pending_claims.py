"""Report the doc claims whose sitmun/sitmun pull requests have reached dev.

A docs/<version> branch can describe behavior that is not on sitmun/sitmun dev
yet: it was merged into a feature branch, or its pull request is still open.
Such a claim is marked with an HTML comment naming the pull requests it depends
on, on the line before it:

    <!-- pending-pr: 585 592 -->

The marker covers the text up to the next marker or heading. For each pull
request this checks whether its merge commit is on dev:

- not merged yet, or merged but not on dev: the claim still waits (notice);
  a pull request merged into a branch whose own pull request reached dev, also
  by squash, counts as on dev;
- on dev: check the claim against dev and the pull request, then delete the
  marker (error);
- closed without merging: the claim may be wrong (error).

With --release every marker fails: a released page must not wait for anything.
It exits 1 when there are errors.

Usage: GITHUB_TOKEN=... python .github/scripts/check_pending_claims.py [--release] [docs_dir]
"""
import collections
import json
import os
import pathlib
import re
import sys
import urllib.request

args = [arg for arg in sys.argv[1:] if arg != "--release"]
release = "--release" in sys.argv[1:]
docs = pathlib.Path(args[0] if args else "docs")
MARKER = re.compile(r"<!--\s*pending-pr:\s*([\d\s]+?)\s*-->")

cited = collections.defaultdict(list)
for page in sorted(docs.rglob("*.md")):
    for number, line in enumerate(page.read_text(encoding="utf-8").splitlines(), 1):
        for match in MARKER.finditer(line):
            for pr in match.group(1).split():
                cited[int(pr)].append(f"{page}:{number}")

headers = {"Accept": "application/vnd.github+json", "User-Agent": "sitmun-docs-ci"}
if os.environ.get("GITHUB_TOKEN"):
    headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"


def get(path: str) -> dict:
    request = urllib.request.Request(f"https://api.github.com/repos/sitmun/sitmun/{path}", headers=headers)
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)


def report(level: str, places: list[str], text: str) -> None:
    for place in places:
        file, line = place.rsplit(":", 1)
        print(f"::{level} file={file},line={line}::{text}")


def reach_dev(pull: dict) -> int | None:
    """Return the pull request that carried this merged one onto dev, or None if none did yet."""
    seen = set()
    while pull["merged_at"] and pull["number"] not in seen:
        seen.add(pull["number"])
        if get(f"compare/dev...{pull['merge_commit_sha']}")["status"] in ("behind", "identical"):
            return pull["number"]
        carriers = [p for p in get(f"pulls?state=closed&head=sitmun:{pull['base']['ref']}") if p["merged_at"]]
        if not carriers:
            return None
        pull = carriers[0]
    return None


errors = 0
for number in sorted(cited):
    pull = get(f"pulls/{number}")
    places = cited[number]
    if release:
        errors += 1
        report("error", places, f"sitmun/sitmun#{number}: a released page has a pending-pr marker; "
                                "check the claim against the release and delete the marker")
    elif pull["merged_at"]:
        carrier = reach_dev(pull)
        if carrier:
            errors += 1
            via = "" if carrier == number else f" through sitmun/sitmun#{carrier}"
            report("error", places, f"sitmun/sitmun#{number} ({pull['title']}) is on dev{via}: "
                                    "check the claim against dev, then delete the marker")
        else:
            report("notice", places, f"sitmun/sitmun#{number} is merged into {pull['base']['ref']}, not on dev yet")
    elif pull["state"] == "closed":
        errors += 1
        report("error", places, f"sitmun/sitmun#{number} ({pull['title']}) was closed without merging; "
                                "rewrite or delete the claim")
    else:
        report("notice", places, f"sitmun/sitmun#{number} is open, into {pull['base']['ref']}")

print(f"{len(cited)} pull requests cited in pending-pr markers, {errors} need action")
sys.exit(1 if errors else 0)
