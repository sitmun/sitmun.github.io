# Release validation

Checks that `docs/<version>` describes what that version of SITMUN does, on
running local stacks, and looks for bugs the test suites miss. The documentation
is the checklist. Each run also repeats the claims of earlier versions.

| Part | Purpose |
|---|---|
| `claims/<area>.yaml` | One entry per claim: id, page, version, the hash of its passage, and one check (`script`, `e2e` or `manual`) |
| `claims/ignored.yaml` | Changed passages with nothing to check, and why |
| `claims.py` | Finds changed passages with no claim, claims whose text changed or is gone, and removed bug notes |
| `stack.sh` | Starts, upgrades and removes the `fresh` and `upgrade` stacks |
| `geoserver/` | The local GeoServer's test layers, and the nginx in front of it, whose log shows what SITMUN sent |
| `checks/` | The functions that `script` claims name |
| `run.py` | Runs the checks and writes one result per claim |

It uses the virtual environment of [`tools/screenshots`](../screenshots/README.md),
with `pyyaml` added. `run.py` never counts a claim as verified when nothing ran.
Keep the results, passwords and databases out of the repository, which is public.
