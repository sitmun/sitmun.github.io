"""Claims on who can sign in, with each way of signing in. `stack.sh auth <stack> <way>` chooses the way."""
from __future__ import annotations

import contextlib
import datetime
import email
import html
import re
import socketserver
import threading
import time
import uuid

import requests

from .stack import HOME, MENORCA, Stack, Unavailable

SUFFIX = "dc=sitmun,dc=example"
DENIED = 401


class People:
    """One person per case. The directory password and the SITMUN password differ, to tell which one opened the door."""

    def __init__(self, s: Stack):
        self.s, self.way = s, way(s)
        self.stamp = uuid.uuid4().hex[:5]
        self.sitmun, self.directory = "Sit-" + s.secrets["USER_PASSWORD"], "Dir-" + s.secrets["USER_PASSWORD"]
        self.add("local", sitmun=True, directory=False)
        self.add("external")
        self.add("both", sitmun=True)
        self.add("unknown", known=False)
        self.add("blocked", blocked=True)
        self.add("norole", role=False)
        self.add("expired", expired=True)
        self.add("admin", admin=True)

    def name(self, person: str) -> str:
        return f"{person}-{self.stamp}"

    def add(self, person: str, sitmun: bool = False, directory: bool = True, known: bool = True, blocked: bool = False,
            role: bool = True, expired: bool = False, admin: bool = False) -> None:
        s, name = self.s, self.name(person)
        if directory and self.way != "sitmun":
            self.enrol(name, person.capitalize())
        if not known:
            return
        user = s.create("users", username=name, administrator=admin, blocked=blocked, **({"password": self.sitmun} if sitmun else {}))
        if role:
            s.create("user-configurations", user=s.ref("users", user), role=s.ref("roles", s.world.roles["read"]),
                     territory=s.ref("territories", MENORCA), appliesToChildrenTerritories=False)
        if expired:
            yesterday = (datetime.date.today() - datetime.timedelta(days=1)).isoformat()
            s.sql(f"UPDATE stm_post SET pos_expiration = '{yesterday}' WHERE pos_userid = {user}")

    def enrol(self, name: str, given: str) -> None:
        s = self.s
        if self.way == "ad":
            s.docker("exec", s.container("dc1"), "samba-tool", "user", "create", name, self.directory,
                     f"--given-name={given}", f"--surname=Prueba {self.stamp}")
            return
        entry = (f"dn: ou=personas,{SUFFIX}\nobjectClass: organizationalUnit\nou: personas\n\n"
                 f"dn: uid={name},ou=personas,{SUFFIX}\nobjectClass: inetOrgPerson\nuid: {name}\n"
                 f"cn: {given} Prueba {self.stamp}\nsn: Prueba\nmail: {name}@sitmun.example\nuserPassword: {self.directory}\n")
        s.docker("exec", "-i", s.container("openldap"), "sh", "-c",
                 f"ldapadd -c -x -H ldap://localhost:3890 -D cn=admin,{SUFFIX} -w '{s.secrets['USER_PASSWORD']}'; "
                 f"ldapwhoami -x -H ldap://localhost:3890 -D uid={name},ou=personas,{SUFFIX} -w '{self.directory}'", stdin=entry)

    def enter(self, person: str, password: str, path: str = "") -> requests.Session | int:
        """The session, or the status that refused it. Each try comes from its own address, so no limit of failed logins is spent."""
        session = requests.Session()
        self.tries = getattr(self, "tries", 0) + 1
        answer = session.post(f"{self.s.base}/backend/api/authenticate{path}", json={"username": self.name(person), "password": password},
                              headers={"X-Forwarded-For": f"198.51.100.{self.tries}"})
        return session if answer.ok else answer.status_code

    def enter_cas(self, person: str, password: str, client: str = "viewer") -> requests.Session | int:
        """Signs in on CAS's own page and follows it back to SITMUN, as the browser does."""
        session = requests.Session()
        page = session.get(f"{self.s.base}/backend/oauth2/authorization/cas?client_type={client}", timeout=60)
        form = re.search(r'name="execution" value="([^"]+)"', page.text)
        assert form, f"no CAS login page: {page.status_code} {page.url[:200]}"
        answer = session.post(page.url, data={"username": self.name(person), "password": password, "_eventId": "submit",
                                              "execution": html.unescape(form[1])}, timeout=60)
        if "/cas/login" in answer.url:
            return answer.status_code  # CAS refused the password
        assert answer.url.startswith(f"{self.s.base}/{client}/"), f"CAS came back to {answer.url[:200]}"
        return session

    def applications(self, session: requests.Session) -> list[int]:
        answer = session.get(f"{self.s.base}/backend/api/config/client/application?size=200")
        assert answer.ok, f"applications: {answer.status_code}"
        return [a["id"] for a in answer.json()["content"]]


def way(s: Stack) -> str:
    file = HOME / "stacks" / f"{s.name}.auth"
    return file.read_text().strip() if file.exists() else "sitmun"


def people(s: Stack, *ways: str) -> People:
    if way(s) not in ways:
        raise Unavailable(f"it needs stack.sh auth {s.name} {' or '.join(ways)}; the stack signs in with {way(s)}")
    if not hasattr(s, "people"):
        s.people = People(s)
    return s.people


def by_directory(p: People) -> str:
    """How a directory user enters: on SITMUN's form with LDAP, on CAS's page with CAS."""
    return "cas" if p.way == "cas" else "directory"


def expect(p: People, cases: dict[tuple[str, str], bool]) -> str:
    wrong, said = [], []
    for (person, which), enters in cases.items():
        got = p.enter_cas(person, p.directory) if which == "cas" else p.enter(person, getattr(p, which))
        opened = isinstance(got, requests.Session) and got.get(f"{p.s.base}/backend/api/account").ok
        said.append(f"{person}/{which}: {'in' if opened else 'refused'}")
        if opened != enters:
            wrong.append(f"{person} with the {which} password should {'enter' if enters else 'be refused'}, got {got}")
    assert not wrong, f"{p.way}: {wrong}"
    return f"{p.way}: {', '.join(said)}"


def sitmun_password(s: Stack) -> str:
    p = people(s, "sitmun", "ldap", "ad", "cas", "ldap+cas")
    cases = {("local", "sitmun"): True, ("local", "directory"): False, ("external", "sitmun"): False}
    if p.way in ("sitmun", "cas"):
        cases[("external", "directory")] = False
    return expect(p, cases)


def directory_password(s: Stack) -> str:
    p = people(s, "ldap", "ad", "cas", "ldap+cas")
    return expect(p, {("external", by_directory(p)): True})


def both_passwords(s: Stack) -> str:
    p = people(s, "ldap", "ad", "cas", "ldap+cas")
    return expect(p, {("both", by_directory(p)): True, ("both", "sitmun"): True})


def must_exist(s: Stack) -> str:
    p = people(s, "ldap", "ad", "cas", "ldap+cas")
    return expect(p, {("external", by_directory(p)): True, ("unknown", by_directory(p)): False})


def blocked(s: Stack) -> str:
    p = people(s, "ldap", "ad", "cas", "ldap+cas")
    return expect(p, {("external", by_directory(p)): True, ("blocked", by_directory(p)): False})


def roles_from_sitmun(s: Stack) -> str:
    p = people(s, "ldap", "ad", "cas", "ldap+cas")
    seen = {}
    for person in ("external", "norole", "expired"):
        session = p.enter_cas(person, p.directory) if p.way == "cas" else p.enter(person, p.directory)
        assert isinstance(session, requests.Session), f"{p.way}: {person} could not enter: {session}"
        seen[person] = s.world.app in p.applications(session)
    assert seen == {"external": True, "norole": False, "expired": False}, f"{p.way}: who sees the application: {seen}"
    return f"{p.way}: with a role the application is listed; with no role, or an expired position, it is not"


def administrator(s: Stack) -> str:
    p = people(s, "ldap", "ad", "cas", "ldap+cas")

    def enter(person: str) -> requests.Session | int:
        return p.enter_cas(person, p.directory, "admin") if p.way == "cas" else p.enter(person, p.directory, "/admin")

    session = enter("admin")
    assert isinstance(session, requests.Session), f"{p.way}: an administrator could not enter: {session}"
    answer = session.get(f"{s.base}/backend/api/users?size=1", headers={"X-SITMUN-Client": "admin"})
    plain = enter("external")
    other = plain.get(f"{s.base}/backend/api/users?size=1", headers={"X-SITMUN-Client": "admin"}).status_code if isinstance(plain, requests.Session) else plain
    assert answer.ok and other in (401, 403), f"{p.way}: users as administrator {answer.status_code}, as another user {other}"
    return f"{p.way}: a directory user marked as administrator uses the admin API; another gets {other}"


def edition_app(s: Stack) -> str:
    """The edition app sends a user name and a password: it has no page for CAS."""
    p = people(s, "sitmun", "ldap", "ad", "cas", "ldap+cas")
    app = s.create("applications", name=f"Edición {p.stamp}", title="Edición", type="ED", srs="EPSG:25831", appPrivate=False)
    s.link("applications", app, "availableRoles", s.ref("roles", s.world.roles["read"]))
    seen = {who: isinstance(p.enter(who, getattr(p, which), "/mobile"), requests.Session)
            for who, which in (("local", "sitmun"), ("external", "directory"))}
    assert seen == {"local": True, "external": p.way in ("ldap", "ad", "ldap+cas")}, f"{p.way}: who enters the edition app: {seen}"
    return f"{p.way}: with the SITMUN password in; with the directory password {'in' if seen['external'] else 'refused'}"


def letter_case(s: Stack) -> str:
    """What happens when the name is typed with other capitals: AD accepts it, SITMUN compares it as it is."""
    p = people(s, "ldap", "ad", "ldap+cas")
    answer = requests.post(f"{s.base}/backend/api/authenticate", json={"username": p.name("external").upper(), "password": p.directory},
                           headers={"X-Forwarded-For": "198.51.100.250"})
    assert answer.status_code == DENIED, f"{p.way}: capitals gave {answer.status_code}"
    return f"{p.way}: the name in capitals is refused"


def cas_in_browser(s: Stack) -> str:
    """The CAS button of the viewer and of the admin, in a browser."""
    p = people(s, "cas", "ldap+cas")
    seen = []
    for client, person, address in (("viewer", "external", "/viewer/#/auth/login"), ("admin", "admin", "/admin/#/login")):
        page = s.page()
        page.goto(s.base + address)
        button = page.get_by_text("CAS de prueba")
        button.first.wait_for()
        s.evidence(page, f"cas-{client}-button")
        button.first.click()
        page.wait_for_url(re.compile("/cas/login"))
        page.fill("input[name=username]", p.name(person))
        page.fill("input[name=password]", p.directory)
        s.evidence(page, f"cas-{client}-login")
        page.keyboard.press("Enter")
        page.wait_for_url(re.compile(f"/{client}/#/(user/)?dashboard"))
        seen.append(s.evidence(page, f"cas-{client}-in"))
    return f"the CAS button signs in on both: {', '.join(seen)}"


def cas_refused_in_browser(s: Stack) -> str:
    """What someone sees whom CAS accepts and SITMUN does not know, or has blocked."""
    p = people(s, "cas", "ldap+cas")
    seen = []
    for person in ("unknown", "blocked"):
        for client, address in (("viewer", "/viewer/#/auth/login"), ("admin", "/admin/#/login")):
            page = s.page()
            page.goto(s.base + address)
            page.get_by_text("CAS de prueba").first.click()
            page.wait_for_url(re.compile("/cas/login"))
            page.fill("input[name=username]", p.name(person))
            page.fill("input[name=password]", p.directory)
            page.keyboard.press("Enter")
            page.wait_for_url(re.compile(f"{s.base}/{client}/"))
            page.wait_for_timeout(3000)
            text = " ".join(page.locator("body").inner_text().split())
            seen.append(f"{person} on {client}: {page.url.split('#')[-1]} «{text[:140]}» {s.evidence(page, f'cas-refused-{person}-{client}')}")
    return "; ".join(seen)


def both_ways(s: Stack) -> str:
    p = people(s, "ldap+cas")
    return expect(p, {("external", "directory"): True, ("external", "cas"): True, ("local", "sitmun"): True, ("unknown", "directory"): False,
                      ("unknown", "cas"): False})


def blocking_closes_sessions(s: Stack) -> str:
    p = people(s, "sitmun", "ldap", "ad", "cas", "ldap+cas")
    session = p.enter("local", p.sitmun)
    assert isinstance(session, requests.Session), f"local could not enter: {session}"
    account = f"{s.base}/backend/api/account"
    user = int(s.sql(f"SELECT use_id FROM stm_user WHERE use_user = '{p.name('local')}'")[0][0])
    before = session.get(account).status_code
    s.patch("users", user, blocked=True)
    after = session.get(account).status_code
    s.patch("users", user, blocked=False)
    assert (before, after) == (200, 401), f"the open session answered {before}, then {after} once blocked"
    return f"{p.way}: the open session is refused as soon as the user is blocked"


def directory_down(s: Stack) -> str:
    p = people(s, "ldap", "ad", "cas", "ldap+cas")
    directory = s.container("dc1" if p.way == "ad" else "openldap")
    s.docker("stop", "-t", "2", directory)
    try:
        return expect(p, {("local", "sitmun"): True, ("external", "directory"): False}) + ", with the directory stopped"
    finally:
        s.docker("start", directory)
        for _ in range(30):
            if isinstance(p.enter_cas("external", p.directory) if p.way == "cas" else p.enter("external", p.directory), requests.Session):
                break
            time.sleep(1)


@contextlib.contextmanager
def mailbox(port: int):
    """An SMTP server that keeps what it receives: (recipient, text)."""
    received: list[tuple[str, str]] = []

    class Smtp(socketserver.StreamRequestHandler):
        def handle(self) -> None:
            def say(line: str) -> None:
                self.wfile.write(line.encode() + b"\r\n")

            say("220 validation")
            to = ""
            for raw in self.rfile:
                line = raw.decode().strip()
                verb = line[:4].upper()
                if verb == "RCPT":
                    to = re.search(r"<(.*)>", line)[1]
                if verb == "DATA":
                    say("354 go on")
                    lines = []
                    while (body := self.rfile.readline()) != b".\r\n":
                        lines.append(body[1:] if body.startswith(b"..") else body)
                    message = email.message_from_bytes(b"".join(lines))
                    parts = [part.get_payload(decode=True).decode("utf-8", "replace") for part in message.walk() if not part.is_multipart()]
                    received.append((to, "\n".join(parts)))
                say("221 bye" if verb == "QUIT" else "250 ok")
                if verb == "QUIT":
                    return

    class Server(socketserver.ThreadingTCPServer):
        allow_reuse_address = daemon_threads = True

    with Server(("0.0.0.0", port), Smtp) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            yield received
        finally:
            server.shutdown()


def recovery(s: Stack) -> str:
    """A directory user with an email in SITMUN recovers a password: it becomes a SITMUN password, beside the directory's."""
    p = people(s, "ldap+mail")
    reset, address_of_mine = f"{s.base}/backend/api/password-reset", own_address()
    new = "New-" + s.secrets["USER_PASSWORD"]

    def user(person: str) -> int:
        return int(s.sql(f"SELECT use_id FROM stm_user WHERE use_user = '{p.name(person)}'")[0][0])

    address = {person: f"{p.name(person)}@sitmun.example" for person in ("external", "blocked", "norole")}
    for person in ("external", "blocked"):  # norole has an email only in the directory
        s.patch("users", user(person), email=address[person])
    open_session = p.enter("external", p.directory)
    assert isinstance(open_session, requests.Session), f"the directory password gave {open_session}"
    assert p.enter("external", new) == DENIED, "the new password worked before it was set"
    with mailbox(s.port + 25) as received:
        for person in ("blocked", "norole", "external"):
            asked = requests.post(f"{reset}/request", json={"email": address[person]}, headers=address_of_mine, timeout=30)
            assert asked.ok, f"{person} asks: {asked.status_code} {asked.text[:200]}"
        time.sleep(2)
    assert [to for to, _ in received] == [address["external"]], f"mail went to {[to for to, _ in received]}"
    code = code_in(received[0][1])
    done = requests.post(f"{reset}/confirm", json={"email": address["external"], "codeOTP": code, "newPassword": new},
                         headers=address_of_mine, timeout=30)
    assert done.ok, f"confirm: {done.status_code} {done.text[:200]}"
    after = open_session.get(f"{s.base}/backend/api/account").status_code
    ways = {which: isinstance(p.enter("external", password), requests.Session) for which, password in (("recovered", new), ("directory", p.directory))}
    assert ways == {"recovered": True, "directory": True} and after == 401, f"after the recovery: {ways}, the open session answers {after}"
    return ("the recovered password and the directory password both enter, and the open session was closed; "
            "a blocked user and one with no email in SITMUN get no mail")


def own_address() -> dict[str, str]:
    """An address of its own for each check: SITMUN takes five codes from one address every 15 minutes."""
    return {"X-Forwarded-For": f"203.0.{100 + uuid.uuid4().int % 100}.{1 + uuid.uuid4().int % 250}"}


def code_in(text: str) -> str:
    return re.search(r"\b\d{8}\b", re.sub(r"<style.*?</style>|<[^>]+>", " ", text, flags=re.S))[0]


def recovery_in_browser(s: Stack) -> str:
    """The recovery screens of the viewer: three wrong codes, another code, and the new password. Also who is sent back with no role."""
    p = people(s, "ldap+mail")
    address, new = f"{p.name('local')}@sitmun.example", "Web-" + s.secrets["USER_PASSWORD"]
    s.patch("users", int(s.sql(f"SELECT use_id FROM stm_user WHERE use_user = '{p.name('local')}'")[0][0]), email=address)
    page = s.page()
    page.set_extra_http_headers(own_address())

    def press(text: str) -> None:
        box = page.locator("button", has_text=text).last.bounding_box()
        page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)

    def confirm(code: str) -> None:
        for name, value in (("code", code), ("password", new), ("password_confirmation", new)):
            page.fill(f"input[name={name}]", value)
        with page.expect_response(lambda r: "/password-reset/confirm" in r.url):
            press("Guardar")

    with mailbox(s.port + 25) as received:
        page.goto(f"{s.base}/viewer/#/auth/login")
        page.get_by_text("¿Contraseña olvidada?").click()
        page.fill("input[name=mail]", address)
        press("Reinicia la contraseña")
        page.get_by_text("Si el correo electrónico existe, recibirás un código").wait_for()
        press("Introduzca el código")
        time.sleep(2)
        first = code_in(received[0][1])
        for _ in range(4):
            confirm("99999999" if first != "99999999" else "11111111")
        page.get_by_text("se han superado los intentos").wait_for()
        shot = s.evidence(page, "recovery-resend")
        press("Reenviar código")
        page.get_by_text("Se ha enviado un nuevo código").wait_for()
        time.sleep(2)
    confirm(code_in(received[-1][1]))
    page.get_by_text("Su contraseña ha sido cambiada con éxito").wait_for()

    def sign_in(person: str, password: str) -> None:
        page.goto(f"{s.base}/viewer/#/auth/login")
        page.fill("input[name=username]", p.name(person))
        page.fill("input[name=password]", password)
        page.click("form .login-button button")

    sign_in("local", new)
    page.wait_for_url(re.compile("/user/dashboard"))
    other = s.page()
    page = other
    sign_in("norole", p.directory)
    page.wait_for_url(re.compile("auth/login.*session-expired"))
    return f"three wrong codes, another code, and in with the new password ({shot}); a user with no role comes back to the login page"


def recovery_limit(s: Stack) -> str:
    """Six requests for one email, each from another address: with an account and without one the answers are the same."""
    p = people(s, "ldap+mail")
    known = f"limit-{p.stamp}@sitmun.example"
    s.patch("users", int(s.sql(f"SELECT use_id FROM stm_user WHERE use_user = '{p.name('both')}'")[0][0]), email=known)
    seen = {}
    with mailbox(s.port + 25):
        for n, email in enumerate((known, f"nobody-{p.stamp}@sitmun.example"), 1):
            answers = [requests.post(f"{s.base}/backend/api/password-reset/{'resend' if i % 2 else 'request'}", json={"email": email},
                                     headers={"X-Forwarded-For": f"203.0.{n}.{i + 1}"}, timeout=30) for i in range(6)]
            seen[email] = [(a.status_code, a.text) for a in answers]
            assert [a.status_code for a in answers] == [200] * 5 + [429], f"{email}: {[a.status_code for a in answers]}"
            assert 0 < int(answers[5].headers["Retry-After"]) <= 180, f"Retry-After {answers[5].headers.get('Retry-After')}"
    first, second = seen.values()
    assert first == second, f"the answers differ: {seen}"
    return "five requests from five addresses, then 429 with Retry-After, the same with and without an account"
