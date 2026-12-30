# Release validation

Checks that `docs/<version>` describes what that version of SITMUN does, on
running local stacks, and looks for bugs the test suites miss. The documentation
is the checklist. Each run also repeats the claims of earlier versions.

| Part | Purpose |
| --- | --- |
| `claims/<area>.yaml` | One entry per claim: id, page, version, the hash of its passage, and one check (`script`, `e2e` or `manual`) |
| `claims/ignored.yaml` | Changed passages with nothing to check, and why |
| `claims.py` | Finds changed passages with no claim, claims whose text changed or is gone, and removed bug notes |
| `stack.sh` | Starts, upgrades and removes the `fresh` and `upgrade` stacks |
| `geoserver/` | The local GeoServer's test layers, and the nginx in front of it, whose log shows what SITMUN sent |
| `auth/` | OpenLDAP, Samba as Active Directory, and Apereo CAS, for the checks on signing in |
| `checks/` | The functions that `script` claims name |
| `run.py` | Runs the checks and writes one result per claim |

It uses the virtual environment of [`tools/screenshots`](../screenshots/README.md),
with `pyyaml` added. `run.py` never counts a claim as verified when nothing ran.
Keep the results, passwords and databases out of the repository, which is public.

## Run it

Docker needs about 5 GB free for one stack, and building the images takes a 4 GB
heap for the front. Run one stack at a time.

```bash
python claims.py --base origin/main          # what changed and has no claim
./stack.sh up fresh dev                      # or a commit
python run.py --id install.first-run --results DIR    # first: it needs a database nobody has set up
python run.py --stack fresh --results DIR
./stack.sh stop fresh
# in a sitmun checkout at the same commit, for each suite the e2e claims name:
PLAYWRIGHT_JSON_OUTPUT_NAME=DIR/admin.json pnpm run e2e --reporter=line,json
python run.py --e2e COMMIT DIR/admin.json DIR/viewer.json --results DIR

./stack.sh up upgrade v1.3.0
python run.py --stack upgrade --before --results DIR
./stack.sh switch upgrade dev
python run.py --stack upgrade --area upgrade --results DIR
./stack.sh down upgrade && ./stack.sh down fresh
```

`SITMUN_SOURCE` names another sitmun checkout for the checks that read files.
The login checks restart the backend to empty the attempt counters.

## Ways of signing in

`stack.sh auth` moves a running stack to another way of signing in, and `checks/auth.py`
tries every kind of user with it: known, unknown, blocked, without a role, administrator.

```bash
for way in ldap ad cas ldap+cas ldap+mail sitmun; do
  ./stack.sh auth fresh $way
  python run.py --check auth. --results DIR/$way
done
```

A check that does not apply to a way stays `not verified` in that run, so a claim holds
when some run verifies it and none refutes it. The first `cas` builds CAS with the modules
its published image lacks, about 80 MB from Maven Central. For another CAS version change
`auth/cas/gradle.properties`, `auth/cas/Dockerfile` and the image tag in `auth/cas.yaml`
and `stack.sh`. For another provider copy `auth/cas.yaml`.

`ldap+mail` adds password recovery. The check receives the mail itself, on the port of the stack
plus 25 (9225), so none is sent.

CAS and the directories run without encryption on this machine only. `ldaps://` and a real
Windows domain are not covered.

## Classify a result

| State | Meaning | What follows |
| --- | --- | --- |
| `verified` | The check ran and the text is true | Nothing |
| `docs wrong` | SITMUN does what it should and the text says otherwise | Fix the page, then `claims.py --stamp ID` |
| `bug` | The text says what SITMUN should do and it does not | Report it. A failed assertion starts here, marked `to classify` |
| `not verified` | Nothing ran, or the check could not | Run it, or say so in the report |

A security problem goes only to the maintainers, never to this repository.

## Extend it for a new version

1. Run `claims.py --base origin/main` on `docs/<version>` and add a claim for each passage it lists, or an entry in `ignored.yaml`.
2. Run `claims.py --mentions <old version>` and check that each note still holds.
3. Write the functions the new claims name. A check returns its evidence, and asserts on what SITMUN sent or answered, not on its code.
4. Replace the data in `checks/upgrade.py` with what the new upgrade changes.
