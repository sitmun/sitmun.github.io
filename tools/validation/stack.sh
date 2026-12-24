#!/usr/bin/env bash
# Start, upgrade and remove the validation stacks. See README.md.
#
#   stack.sh up fresh <ref>          clone sitmun at <ref>, build its images and start it
#   stack.sh up upgrade <tag>        start the published images of a release
#   stack.sh switch upgrade <ref>    move that stack to <ref>, keeping its database
#   stack.sh stop|start <stack>      pause it to free memory, and resume it
#   stack.sh down <stack>            remove its containers and volumes
#   stack.sh auth <stack> <way>      sign in with ldap, ad, cas, ldap+cas, ldap+mail or sitmun (its own passwords); see auth/
#   stack.sh compose <stack> ...     any other docker compose command
#   stack.sh psql <stack>            a psql session on its SITMUN database
#
# <ref> is a commit or branch, whose images are built, or a tag vX.Y.Z, whose images are pulled.
# Only sitmun-val-* projects are touched. Run one stack at a time.
set -euo pipefail

HERE=$(cd "$(dirname "$0")" && pwd)
HOME_DIR=${SITMUN_VALIDATION_HOME:-$HOME/.cache/sitmun-validation}
REPO=${SITMUN_REPO:-https://github.com/sitmun/sitmun.git}
LOCK=${SITMUN_HEAVY_LOCK:-$HOME/.cache/sitmun-heavy-run.lock}
PORT=${SITMUN_VALIDATION_PORT:-9200}

command=${1:?command}; stack=${2:?stack: fresh or upgrade}; shift 2
case $stack in fresh) offset=0 ;; upgrade) offset=100 ;; *) echo "unknown stack $stack" >&2; exit 2 ;; esac
front=$((PORT + offset)); project=sitmun-val-$stack; dir=$HOME_DIR/stacks/$stack
secrets=$HOME_DIR/$stack.secrets

compose() {
  local files=(-f compose.yaml -f compose.override.yaml)
  if [ -f "$dir.auth" ]; then
    # shellcheck disable=SC1090
    . "$secrets"
    # Active Directory refuses a password without a capital letter and a sign.
    export USER_PASSWORD AD_PASSWORD="Ad-$USER_PASSWORD" FRONT_PORT=$front CAS_PORT=$((front + 84)) MAIL_PORT=$((front + 25))
    case $(cat "$dir.auth") in
      ad) files+=(-f "$HERE/auth/ad.yaml") ;;
      ldap+cas) files+=(-f "$HERE/auth/openldap.yaml" -f "$HERE/auth/ldap.yaml" -f "$HERE/auth/cas.yaml" -f "$HERE/auth/ldap+cas.yaml") ;;
      ldap+mail) files+=(-f "$HERE/auth/openldap.yaml" -f "$HERE/auth/ldap.yaml" -f "$HERE/auth/ldap+mail.yaml") ;;
      *) files+=(-f "$HERE/auth/openldap.yaml" -f "$HERE/auth/$(cat "$dir.auth").yaml") ;;
    esac
  fi
  (cd "$dir" && docker compose -p "$project" "${files[@]}" "$@")
}

auth() {
  if [ "$1" = sitmun ]; then rm -f "$dir.auth"; else
    [ -f "$HERE/auth/$1.yaml" ] || { echo "no auth/$1.yaml" >&2; exit 2; }
    # The published CAS image has neither OpenID Connect nor LDAP, so auth/cas adds them.
    if [[ "$1" = *cas ]] && ! docker image inspect sitmun-val-cas:7.3.0 > /dev/null 2>&1; then
      "$dir/gradlew" -q -p "$HERE/auth/cas" collect
      docker build -q -t sitmun-val-cas:7.3.0 "$HERE/auth/cas"
    fi
    echo "$1" > "$dir.auth"
  fi
  # The directory of the way before is no longer in the files, so it goes.
  compose up -d --no-build --remove-orphans
  compose restart front edge  # nginx keeps the address of the backend that was replaced
  wait_ready
}

checkout() {
  if [ ! -d "$dir/.git" ]; then git clone -q "$REPO" "$dir"; fi
  git -C "$dir" fetch -q --tags origin
  git -C "$dir" checkout -q --detach "$(git -C "$dir" rev-parse -q --verify "origin/$1^{commit}" || git -C "$dir" rev-parse "$1^{commit}")"
}

random() { openssl rand -hex 12; }

write_secrets() {
  [ -f "$secrets" ] && return
  (umask 077; printf 'ADMIN_PASSWORD=%s\nGEOSERVER_PASSWORD=%s\nUSER_PASSWORD=%s\n' "$(random)" "$(random)" "$(random)" > "$secrets")
}

override() {
  # shellcheck disable=SC1090
  . "$secrets"
  export GEOSERVER_PASSWORD EDGE_CONF="$HERE/geoserver/edge.conf"
  cat > "$dir/compose.override.yaml" <<YAML
services:
  front: {restart: "no"}
  backend: {ports: !reset [], restart: "no", mem_limit: 1200m}
  proxy: {ports: !reset [], restart: "no", mem_limit: 700m}
  postgres: {ports: !override ["127.0.0.1:$((front + 3)):5432"], restart: "no"}
  example: {ports: !override ["127.0.0.1:$((front + 5)):5432"], restart: "no"}
  geoserver:
    image: docker.osgeo.org/geoserver:2.28.1@sha256:135dbabdeca6e60c82afc6f1f1edff8906b3e22199c970a42b43dfa323174d76
    platform: linux/amd64
    mem_limit: 1g
    environment:
      SKIP_DEMO_DATA: "true"
      CORS_ENABLED: "true"
      EXTRA_JAVA_OPTS: "-Xms256m -Xmx640m"
      GEOSERVER_ADMIN_USER: admin
      GEOSERVER_ADMIN_PASSWORD: "$GEOSERVER_PASSWORD"
    volumes: ["geoserver_data:/opt/geoserver_data"]
  # Port 80 publishes SITMUN as a reverse proxy would; port $((front + 80)) is GeoServer,
  # at the same address for the browser and for the containers.
  edge:
    image: nginx:1.30-alpine@sha256:8eb04fe3b385090e9aa02961f77398ad09b6bf33ab07f6669a5bb7acce22c0d3
    ports: ["127.0.0.1:$((front + 1)):80", "127.0.0.1:$((front + 80)):$((front + 80))"]
    environment: {GEOSERVER_PORT: "$((front + 80))"}
    volumes: ["$HERE/geoserver/edge.conf:/etc/nginx/templates/default.conf.template:ro"]
    networks: {default: {aliases: [geoserver.localhost]}}
    depends_on: [front, geoserver]
volumes:
  geoserver_data:
YAML
}

# Stop before a build that would leave the disk or Docker short. $1: MiB of memory the build needs.
room() {
  local disk used total
  disk=$(df -g / | awk 'NR==2 {print $4}')
  used=$(docker stats --no-stream --format '{{.MemUsage}}' | awk '{v=$1; if (v ~ /GiB/) s+=v*1024; else if (v ~ /MiB/) s+=v+0} END {print int(s)}')
  total=$(($(docker info --format '{{.MemTotal}}') / 1048576))
  echo "free disk ${disk} GB; Docker uses ${used} of ${total} MiB"
  if [ "$disk" -lt "${SITMUN_MIN_DISK_GB:-30}" ]; then echo "not enough disk" >&2; exit 1; fi
  if [ $((total - used)) -lt "$1" ]; then echo "not enough Docker memory: the build needs $1 MiB" >&2; exit 1; fi
}

configure() {
  if [ ! -f "$dir/.env" ]; then
    (cd "$dir" && cp profiles/showcase.env .env && ./setup.sh > /dev/null)
  fi
}

run() {
  local ref=$1 version
  checkout "$ref"; write_secrets; configure; override
  if [[ $ref =~ ^v[0-9]+\.[0-9]+\.[0-9]+ ]]; then version=${ref#v}; else version=val-$(git -C "$dir" rev-parse --short=9 HEAD); fi
  # The environment wins over .env. The tag val-* keeps the published image tags as they are.
  {
    echo "export COMPOSE_PROFILES=postgres,demo SITMUN_BOOTSTRAP_ADMIN_PASSWORD="
    echo "export PUBLIC_PORT=$front LOCAL_PORT=127.0.0.1:$front SITMUN_VERSION=$version"
  } > "$dir.env.sh"
  # shellcheck disable=SC1090
  . "$dir.env.sh"
  if [[ $version = val-* ]]; then
    for image in backend proxy front; do
      docker image inspect "ghcr.io/sitmun/$image:$version" > /dev/null 2>&1 && continue
      if [ "$image" = front ]; then room 5000; else room 2500; fi
      (cd "$dir" && lockf -k "$LOCK" docker compose -p "$project" build "$image")
    done
  else
    # compose pull can end well without an image
    for image in front backend proxy; do docker pull -q "ghcr.io/sitmun/$image:$version"; done
  fi
  compose up -d --no-build
  wait_ready
  "$HERE/geoserver/setup.py" --url "http://geoserver.localhost:$((front + 80))/geoserver" --secrets "$secrets"
  echo "SITMUN $version at http://localhost:$front (secrets in $secrets)"
}

wait_ready() {
  local _
  for _ in $(seq 1 90); do
    curl -fsS -o /dev/null "http://localhost:$front/backend/api/dashboard/health" 2> /dev/null && return
    sleep 2
  done
  compose logs --tail 40 backend >&2; exit 1
}

# shellcheck disable=SC1090
if [ -f "$dir.env.sh" ]; then . "$dir.env.sh"; fi
case $command in
  up)
    if [ -n "$(docker ps -q --filter "name=^sitmun-val-")" ]; then echo "a validation stack is running: stop it first" >&2; exit 1; fi
    if docker volume inspect "${project}_pgdata" > /dev/null 2>&1; then echo "$project has a database: use start, switch or down" >&2; exit 1; fi
    mkdir -p "$HOME_DIR/stacks"; run "${1:?ref}" ;;
  switch) run "${1:?ref}" ;;
  auth) auth "${1:?ldap, ad, cas, ldap+cas, ldap+mail or sitmun}" ;;
  stop) compose stop ;;
  start) compose start; wait_ready ;;
  down) compose down -v --remove-orphans; rm -f "$dir/.env" "$dir.env.sh" "$dir.auth" "$secrets" ;;
  compose) compose "$@" ;;
  psql) compose exec -T postgres psql -U sitmun3 -d sitmun3 "$@" ;;
  *) sed -n '2,18p' "$0"; exit 2 ;;
esac
