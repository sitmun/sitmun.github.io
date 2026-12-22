# Documentation screenshots

`shots.py` takes the screenshots of the administrator manual, the "Primer
proyecto" guide and the installation page from a running SITMUN showcase. Run it
for each release so the images match the screens readers see.

It drives the admin and the viewer with Playwright, in Spanish, at 1440×1000. On
the way it creates the example records the manual describes: a connection to the
example database, a WMS service and its layers, a tree, an SQL query, a locator,
a template and a MIA. It also grants a few seeded controls (Download, Measure,
Scale Bar, Search, 3D View) to the SDI Viewer role so the viewer shows them.

## Requirements

- Python 3.11+ and the packages in `requirements.txt`:

  ```bash
  python -m venv .venv
  .venv/bin/pip install -r tools/screenshots/requirements.txt
  .venv/bin/playwright install chromium
  ```

- A **fresh** showcase started from the `sitmun/sitmun` release tag, with the
  example database. The script creates its records through the UI, so a second
  run on the same database fails on records that already exist.
- Internet access: the showcase uses public WMS services (IDEIB, IDE Menorca, IGN).

## Start a fresh showcase

From a checkout of `sitmun/sitmun` at the release tag:

```bash
cp profiles/showcase.env .env && ./setup.sh
COMPOSE_PROFILES=postgres,demo SITMUN_BOOTSTRAP_ADMIN_PASSWORD= \
    docker compose up -d --pull always --no-build
```

The `demo` profile starts the example database that the query, template and
MIA images use; `showcase.env` alone does not include it. If the connection test
to it fails, the script stops rather than take error screens.

Leaving `SITMUN_BOOTSTRAP_ADMIN_PASSWORD` empty keeps the first-run wizard, which
the script captures for the installation page and completes with the password
you give it, choosing Castellano as the database language. The script looks for
the showcase records by their Spanish names, so it needs that language. If the admin password is already set, the script skips the wizard
and those two images keep their previous version.

To run it next to another SITMUN stack, use another project name
(`docker compose -p sitmun-shots ...`) and a `compose.override.yaml` that
publishes other ports. Then set `PUBLIC_PORT` in `.env` to the port you publish
the front on (the admin builds its API address from it), and pass the same
address as `--base`. If they don't match, the script stops before taking any
image.

## Run

Put the admin password (8 to 50 characters) in a file outside the repository:

```bash
.venv/bin/python tools/screenshots/shots.py --base http://localhost:9000 \
    --password-file ~/sitmun-admin-password
```

- `--geoserver URL --geoserver-password-file FILE` also takes the images of styles,
  field rows, WFS Query and WFS Edit, which no public service can show. They need
  the GeoServer that `tools/validation/stack.sh` starts, and run on that stack.
  Without these options, those steps are skipped.
- `--list` prints the steps in the order they run.
- `--only STEP ...` runs some steps. Later steps use records created by earlier
  ones, so use it to retake images while working on the script, not on a fresh
  showcase.
- If the script cannot sign in (wrong address or password), it says so and
  exits with status 1 without taking any image.
- A failed step does not stop the run. Its last screen goes to
  `/tmp/shot-fail-<step>.png`, and the script exits with status 1.

Then check the images (`git diff --stat docs/`), build the site
(`zensical build --strict`), and stop the showcase
(`docker compose down -v`).

## Maps must show data

Before each map image the script waits until the tiles and layer images are
drawn. Then it measures the most common colour of the map and fails the step when
white fills over 30% of it, or another colour over 90%: the background is missing,
or the map shows only sea. Look at every map image as well before committing it,
because the check cannot tell which layer is drawn.

## Image of the edition app

`app-edicion-inicio-sesion.webp` comes from an Android emulator (API 36). It needs no
server. `shots.py` does not take it:

1. Build the debug APK of `sitmun-mobile/sitmun-edition` as its README says, and
   install it with `adb install`.
2. Run `maestro test tools/screenshots/edition-login.yaml`. It clears the app's data,
   chooses Castellano, and takes `instance` and `login`.
3. Crop both to the rows from 11% to 84% of the height, put them side by side with a
   white gap of 60 pixels, and scale the result to 1000 pixels wide.
