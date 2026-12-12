"""Validate the built project site locally; this script does not deploy anything."""
from html.parser import HTMLParser
from pathlib import Path
import json
import re
import struct
from urllib.parse import unquote, urljoin, urlsplit
import xml.etree.ElementTree as ET

GITDOC = Path(__file__).resolve().parents[1]
DIST = GITDOC / "dist"
DOCS = GITDOC / "src/content/docs"
ORIGIN = "https://miyu4u.github.io"
BASE = "/hermes-guiderails/"
SITE = ORIGIN + BASE
errors = []

def expect(condition, message):
    if not condition:
        errors.append(message)

class Page(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=True)
        self.lang = None
        self.canonicals = []
        self.alternates = []
        self.metadata = {}
        self.links = []
        self.ids = set()
        self.text = []
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "html":
            self.lang = attrs.get("lang")
        if attrs.get("id"):
            self.ids.add(attrs["id"])
        if tag == "link":
            if attrs.get("rel") == "canonical":
                self.canonicals.append(attrs.get("href"))
            if attrs.get("rel") == "alternate" and attrs.get("hreflang"):
                self.alternates.append((attrs["hreflang"], attrs.get("href")))
        if tag == "meta":
            key = attrs.get("name") or attrs.get("property")
            if key:
                self.metadata.setdefault(key, []).append(attrs.get("content"))
        if tag in ("a", "link", "script", "img"):
            url = attrs.get("href") or attrs.get("src")
            if url:
                self.links.append((tag, url))

    def handle_data(self, data):
        self.text.append(data)

    handle_startendtag = handle_starttag

def slug(path):
    name = path.relative_to(DOCS).with_suffix("").as_posix()
    return re.sub(r"(?:^|/)index$", "", name)

def route(slug_value):
    return SITE + (slug_value + "/" if slug_value else "")

def file_for_url(url):
    path = unquote(urlsplit(url).path)
    if not path.startswith(BASE):
        return None
    relative = path[len(BASE):]
    target = DIST / relative
    if path.endswith("/") or target.is_dir():
        return target / "index.html"
    if target.is_file():
        return target
    return target / "index.html"

def main():
    if not DIST.is_dir():
        raise SystemExit("Build the site first: npm run build")
    verified = json.loads((GITDOC.parent / "docs/verified-output-environment.json").read_text(encoding="utf-8"))
    commit_url = "https://github.com/NousResearch/hermes-agent/commit/" + verified["hermes_sha"]
    docs = [p for p in DOCS.rglob("*") if p.suffix in (".md", ".mdx")]
    expected = {route(slug(p)) for p in docs}
    pages = {}
    for url in sorted(expected):
        target = file_for_url(url)
        if not target or not target.is_file():
            errors.append(f"Missing page: {url}")
            continue
        pages[url] = Page(target.read_text(encoding="utf-8"))
    for url, page in pages.items():
        relative = url[len(SITE):]
        ko = relative.startswith("ko/")
        suffix = relative[3:] if ko else relative
        english, korean = SITE + suffix, SITE + "ko/" + suffix
        expect(page.lang == ("ko" if ko else "en"), f"{url}: incorrect HTML lang {page.lang}")
        expect(page.canonicals == [url], f"{url}: incorrect canonical {page.canonicals}")
        expect(english in expected and korean in expected, f"{url}: missing source translation")
        alternates = dict(page.alternates)
        expect(len(page.alternates) == 3 and alternates == {"en": english, "ko": korean, "x-default": english},
               f"{url}: incorrect hreflang {page.alternates}")
        expect(bool(page.metadata.get("description", [None])[0]), f"{url}: missing description")
        expect(page.metadata.get("og:image") == [SITE + "og.png"], f"{url}: missing/duplicate OG image")
        expect(page.metadata.get("twitter:card") == ["summary_large_image"], f"{url}: missing social card")
        if suffix in ("support/", "responses/"):
            expect(("a", commit_url) in page.links, f"{url}: verified Hermes SHA link missing")
            expect(verified["python_version"] in page.text, f"{url}: verified Python version missing")
        for tag, href in page.links:
            absolute = urljoin(url, href)
            parts = urlsplit(absolute)
            if parts.scheme not in ("http", "https") or parts.netloc != urlsplit(ORIGIN).netloc:
                continue
            target = file_for_url(absolute)
            expect(target is not None and target.is_file(), f"{url}: unresolved {tag} {href}")
            if tag == "a" and parts.fragment:
                page_url = absolute.split("#", 1)[0].split("?", 1)[0]
                linked = pages.get(page_url)
                if linked:
                    expect(unquote(parts.fragment) in linked.ids, f"{url}: missing fragment {href}")
    image = DIST / "og.png"
    if image.is_file():
        data = image.read_bytes()
        expect(len(data) >= 24 and data[:8] == b"\x89PNG\r\n\x1a\n"
               and struct.unpack(">II", data[16:24]) == (1200, 630), "OG image dimensions or format mismatch")
    else:
        errors.append("Missing og.png")
    sitemap_urls = set()
    for path in DIST.glob("sitemap*.xml"):
        root = ET.parse(path).getroot()
        if root.tag.endswith("urlset"):
            sitemap_urls.update(node.text for node in root.findall(".//{*}loc"))
    expect(expected <= sitemap_urls, f"Missing sitemap entries: {sorted(expected - sitemap_urls)}")
    llms = DIST / "llms.txt"
    if llms.is_file():
        linked = set(re.findall(r"\]\((https?://[^)]+)\)", llms.read_text(encoding="utf-8")))
        expect(expected <= linked, f"Missing llms.txt entries: {sorted(expected - linked)}")
    else:
        errors.append("Missing llms.txt")
    if errors:
        raise SystemExit("\n".join(errors))
    print(f"Checked {len(pages)} pages, EN/KO alternates, internal links, social image, sitemap and llms.txt.")

if __name__ == "__main__":
    main()
