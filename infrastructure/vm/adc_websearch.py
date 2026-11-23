"""Ruft vom Nutzer genannte oeffentliche Webseiten als Text ab."""
import html.parser
import ipaddress
import socket
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser

UA = "adc-research/1.0 (local research helper)"
MAX_BYTES, PAGE_CHARS, SKIP = 1_500_000, 3200, {"script", "style", "noscript", "svg", "nav", "footer", "header", "form", "aside"}


def safe_url(url: str) -> bool:
    p = urllib.parse.urlparse(url)
    if p.scheme not in ("http", "https") or not p.hostname:
        return False
    try:
        infos = socket.getaddrinfo(p.hostname, p.port or (443 if p.scheme == "https" else 80), type=socket.SOCK_STREAM)
    except OSError:
        return False
    return all(ipaddress.ip_address(i[4][0]).is_global for i in infos)


class SafeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not safe_url(newurl):
            raise urllib.error.URLError("unsichere Weiterleitung")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class Text(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        self.skip += tag in SKIP

    def handle_endtag(self, tag):
        self.skip = max(0, self.skip - (tag in SKIP))

    def handle_data(self, data):
        if not self.skip and data.strip():
            self.parts.append(" ".join(data.split()))


def extract_text(markup: str) -> str:
    p = Text()
    p.feed(markup)
    return "\n".join(x for x in p.parts if len(x) >= 25)[:PAGE_CHARS]


def robots_ok(url: str) -> bool:
    p = urllib.parse.urlparse(url)
    rp = urllib.robotparser.RobotFileParser(f"{p.scheme}://{p.netloc}/robots.txt")
    try:
        rp.parse(urllib.request.urlopen(urllib.request.Request(rp.url, headers={"User-Agent": UA}), timeout=10).read().decode("utf-8", "ignore").splitlines())
    except (OSError, ValueError):
        return True  # keine robots.txt erreichbar: ueblich erlaubt
    return rp.can_fetch(UA, url)


def fetch_page(url: str) -> str:
    if not safe_url(url) or not robots_ok(url):
        return ""
    opener = urllib.request.build_opener(SafeRedirect)
    try:
        with opener.open(urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html"}), timeout=15) as r:
            if "html" not in (r.headers.get("Content-Type") or ""):
                return ""
            return extract_text(r.read(MAX_BYTES).decode(r.headers.get_content_charset() or "utf-8", "ignore"))
    except (OSError, ValueError):
        return ""
