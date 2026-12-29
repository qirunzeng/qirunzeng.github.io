#!/usr/bin/env python3
"""Check built HTML, metadata, local links, anchors, and redirects offline."""

import argparse
from collections import Counter
from html.parser import HTMLParser
import json
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET


class Page(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.ids = []
        self.targets = []
        self.references = []
        self.stylesheets = []
        self.scripts = []
        self.meta = {}
        self.h1_count = 0
        self.schemas = []
        self.email_buttons = []
        self.email_links = []
        self.images = []
        self.resource_links = []
        self.in_main = False
        self.schema_text = None
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get("id"):
            self.ids.append(attrs["id"])
        for key in ("aria-labelledby", "aria-describedby"):
            self.references.extend(attrs.get(key, "").split())
        if tag in ("a", "link") and attrs.get("href"):
            self.targets.append(attrs["href"])
        if tag == "link" and "stylesheet" in attrs.get("rel", "").split():
            self.stylesheets.append(attrs.get("href"))
        if tag == "script" and attrs.get("src"):
            self.scripts.append(attrs["src"])
        if tag == "a" and attrs.get("href", "").startswith("mailto:"):
            self.email_links.append(attrs)
        if tag == "main":
            self.in_main = True
        if tag == "img":
            self.images.append((attrs, self.in_main))
        if tag == "a" and ("tag" in attrs.get("class", "").split() or "aria-label" in attrs):
            self.resource_links.append(attrs)
        if tag == "button" and "data-copy-email" in attrs:
            self.email_buttons.append(attrs)
        if tag in ("img", "script") and attrs.get("src"):
            self.targets.append(attrs["src"])
        if tag == "meta":
            self.meta[attrs.get("property", attrs.get("name"))] = attrs.get("content")
        if tag == "h1":
            self.h1_count += 1
        if tag == "script" and attrs.get("type") == "application/ld+json":
            self.schema_text = ""

    def handle_data(self, data):
        if self.schema_text is not None:
            self.schema_text += data

    def handle_endtag(self, tag):
        if tag == "main":
            self.in_main = False
        if tag == "script" and self.schema_text is not None:
            self.schemas.append(json.loads(self.schema_text))
            self.schema_text = None


def check_site(root, source=None):
    source = source or Path(__file__).resolve().parents[1]
    texts = {path: path.read_text(encoding="utf-8") for path in root.rglob("*.html")}
    pages = {path: Page(text) for path, text in texts.items()}
    versions = json.loads((source / "_data/assets.json").read_text())
    errors = []
    for path, page in pages.items():
        name = str(path.relative_to(root))
        duplicates = [key for key, count in Counter(page.ids).items() if count > 1]
        if duplicates:
            errors.append(f"{name}: duplicate IDs: {duplicates}")
        for reference in page.references:
            if reference not in page.ids:
                errors.append(f"{name}: missing accessibility target #{reference}")
        for href in page.targets:
            url = urlsplit(href)
            if url.scheme or url.netloc:
                continue
            target = (root / unquote(url.path).lstrip("/")) if url.path.startswith("/") else (path.parent / unquote(url.path) if url.path else path)
            target = target.resolve()
            if target.is_dir():
                target /= "index.html"
            if not target.is_relative_to(root) or not target.exists():
                errors.append(f"{name}: broken local resource {href}")
            elif url.fragment and target in pages and unquote(url.fragment) not in pages[target].ids:
                errors.append(f"{name}: broken anchor {href}")
        if "main-content" in page.ids:
            intro, marker, _ = texts[path].partition('class="site-main"')
            fields = ("profile__portrait", "profile-identity__name", "profile-identity__details", "profile__links")
            if not marker or any(intro.count(f'class="{field}"') != 1 for field in fields):
                errors.append(f"{name}: expected the shared profile before the page content")
            if page.stylesheets != [f"/assets/css/main.css?v={versions['css']}"]:
                errors.append(f"{name}: expected a single versioned site stylesheet")
            if page.scripts != [f"/assets/js/site.js?v={versions['js']}"]:
                errors.append(f"{name}: expected a single versioned site script")
            if "[paper:" in texts[path]:
                errors.append(f"{name}: unresolved paper reference")
            for image, _ in page.images:
                if "alt" not in image:
                    errors.append(f"{name}: image missing alt attribute: {image.get('src')}")
            destinations = {}
            for link in page.resource_links:
                label = link.get("aria-label")
                href = link.get("href")
                if not href or not label or destinations.setdefault(label, href) != href:
                    errors.append(f"{name}: missing or ambiguous resource label for {href}")
            if page.h1_count != 1:
                errors.append(f"{name}: expected exactly one h1")
            for key in ("description", "og:title", "og:description", "og:url", "og:image", "twitter:card"):
                if not page.meta.get(key):
                    errors.append(f"{name}: missing metadata {key}")
            if not page.schemas or page.schemas[0].get("@type") != "Person":
                errors.append(f"{name}: missing Person JSON-LD")
            else:
                portrait = urlsplit(page.schemas[0].get("image", "")).path
                photos = [(img, in_main) for img, in_main in page.images
                          if urlsplit(img.get("src", "")).path == portrait]
                if not portrait or len(photos) != 1 or not photos[0][0].get("alt"):
                    errors.append(f"{name}: expected one labelled portrait shared by all screen sizes")
                elif name == "index.html" and not photos[0][1]:
                    errors.append("Homepage portrait missing from the introduction")
                email_url = page.schemas[0].get("email", "")
                email = email_url.removeprefix("mailto:")
                if not any(link['href'] == email_url and email in link.get('title', '')
                           for link in page.email_links):
                    errors.append(f"{name}: email link or address tooltip missing")
                if not any(button.get('data-copy-email') == email
                           and email in button.get('title', '')
                           and email in button.get('aria-label', '')
                           and 'hidden' in button for button in page.email_buttons):
                    errors.append(f"{name}: accessible progressive email copy button missing")
            if any(url.startswith("/citations/") for url in page.targets):
                errors.append(f"{name}: link to retired citation records")
        if name.startswith("citations/"):
            suffix = name.removeprefix("citations/").removesuffix("index.html").strip("/")
            destination = "/publications/" + (f"#paper-{suffix}" if suffix else "")
            if destination not in page.targets or f'content="0; url={destination}"' not in texts[path]:
                errors.append(f"{name}: expected redirect to {destination}")
    projects = pages.get(root / "projects/index.html")
    if "/projects/" not in pages[root / "index.html"].targets or not projects:
        errors.append("Projects page or homepage navigation link missing")
    else:
        publications_page = pages[root / "publications/index.html"]
        for link in projects.resource_links:
            label = link.get("aria-label", "")
            url = link.get("href", "")
            if label.startswith("GitHub repository for ") and not url.startswith("https://github.com/qirunzeng/"):
                errors.append(f"Projects page includes a repository outside qirunzeng: {url}")
            if label.startswith("Paper for ") and url not in publications_page.targets:
                errors.append(f"Unknown project paper: {url}")
    publications = texts[root / "publications/index.html"]
    filters = re.findall(r'name="publication-type" value="([^"]+)"', publications)
    groups = re.findall(r'<section [^>]*id="group-([^"]+)"', publications)
    if filters != ["all", *groups]:
        errors.append("Publication filters must match the displayed sections")
    for marker in ("Cited by ", "Citation list", "<dt>Citations</dt>", "h-index", "By venue"):
        if marker in publications:
            errors.append(f"Retired publication metric: {marker}")
    urls = ET.parse(root / "sitemap.xml").findall("{*}url/{*}loc")
    sitemap_paths = {urlsplit(item.text).path for item in urls}
    expected_paths = set()
    for path, page in pages.items():
        relative = path.relative_to(root).as_posix()
        if "main-content" in page.ids and relative != "404.html":
            expected_paths.add("/" + (relative[:-10] if relative.endswith("index.html") else relative))
    if sitemap_paths != expected_paths or len(urls) != len(expected_paths):
        errors.append(f"Unexpected sitemap entries: {sitemap_paths}")
    if errors:
        raise ValueError("\n".join(errors))
    print(f"Rendered checks passed: {len(pages)} pages including legacy redirects.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--source", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    check_site(args.directory.resolve(), args.source.resolve())
