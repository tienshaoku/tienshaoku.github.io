#!/usr/bin/env python3
"""Import Medium posts into Zola page bundles (content/blog/<slug>/index.md + images).

Sources (use one or both):
  --export  Medium's official export: Settings -> Security and apps ->
            "Download your information". Pass the .zip or the unzipped folder.
            This contains every published post.
  --rss     A saved copy of https://medium.com/feed/@<user>. Only the latest
            10 posts, but it carries tags, so it is merged into export posts.

Usage:
  python3 scripts/medium_import.py --export ~/Downloads/medium-export.zip \
      --rss feed.xml --out content/blog

Requires: beautifulsoup4 markdownify requests unidecode
"""
import argparse
import html
import io
import json
import re
import sys
import time
import zipfile
from dataclasses import dataclass, field
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

import requests
from bs4 import BeautifulSoup, NavigableString, Tag
from markdownify import markdownify
from unidecode import unidecode

UA = {"User-Agent": "Mozilla/5.0 (medium-to-zola importer)"}

# Code-block languages Zola can highlight out of the box. Anything else is
# emitted without a language so `error_on_missing_language` won't fail the build.
ZOLA_LANGS = {
    "bash", "sh", "shell", "c", "cpp", "css", "go", "html", "java", "javascript",
    "js", "json", "python", "py", "rust", "rs", "sql", "toml", "typescript", "ts",
    "yaml", "yml", "diff", "markdown", "md", "ruby", "swift", "kotlin", "php",
}


@dataclass
class Post:
    id: str
    title: str
    subtitle: str
    date: datetime
    url: str
    body: Tag
    tags: list = field(default_factory=list)
    source: str = ""


# ---------------------------------------------------------------- sources

def post_id_from_url(url):
    path = urlparse(url).path.rstrip("/")
    m = re.search(r"([0-9a-f]{10,16})$", path)
    return m.group(1) if m else None


def load_export(path):
    """Yield (filename, html) for published posts in a Medium export."""
    p = Path(path).expanduser()
    if p.is_file() and zipfile.is_zipfile(p):
        with zipfile.ZipFile(p) as z:
            for name in sorted(z.namelist()):
                if re.match(r"^(.*/)?posts/[^/]+\.html$", name):
                    yield Path(name).name, z.read(name).decode("utf-8")
    else:
        posts_dir = p / "posts" if (p / "posts").is_dir() else p
        for f in sorted(posts_dir.glob("*.html")):
            yield f.name, f.read_text("utf-8")


def is_probable_response(soup, body):
    """Medium exports include your comments ("responses") as posts. Real stories
    always have a graf--title heading; responses never do (word counts are
    useless here because CJK text has no spaces)."""
    return body.select_one(".graf--title") is None


def parse_export(path):
    posts, skipped = [], []
    for name, text in load_export(path):
        if name.startswith("draft_"):
            skipped.append((name, "draft"))
            continue
        soup = BeautifulSoup(text, "html.parser")
        body = soup.select_one('section[data-field="body"]')
        canon = soup.select_one("a.p-canonical")
        t = soup.select_one("time.dt-published")
        if body is None or canon is None or t is None:
            skipped.append((name, "no body/canonical/date (unpublished?)"))
            continue
        if is_probable_response(soup, body):
            skipped.append((name, "looks like a response/comment"))
            continue
        sub = soup.select_one('section[data-field="subtitle"]')
        url = canon["href"]
        posts.append(Post(
            id=post_id_from_url(url),
            title=soup.select_one("h1.p-name").get_text(strip=True),
            subtitle=sub.get_text(" ", strip=True) if sub else "",
            date=datetime.fromisoformat(t["datetime"].replace("Z", "+00:00")),
            url=url,
            body=body,
            tags=[a.get_text(strip=True) for a in soup.select("a.p-tag")],
            source=f"export:{name}",
        ))
    return posts, skipped


def parse_rss(path):
    xml = Path(path).read_text("utf-8")
    posts = []
    for item in re.findall(r"<item>(.*?)</item>", xml, re.S):
        def cdata(tag):
            m = re.search(rf"<{tag}><!\[CDATA\[(.*?)\]\]></{tag}>", item, re.S)
            return m.group(1) if m else ""
        guid = re.search(r"<guid[^>]*>(.*?)</guid>", item).group(1)
        link = html.unescape(re.search(r"<link>(.*?)</link>", item).group(1)).split("?")[0]
        pub = re.search(r"<pubDate>(.*?)</pubDate>", item).group(1)
        content = cdata("content:encoded")
        body = BeautifulSoup(f"<section>{content}</section>", "html.parser").section
        posts.append(Post(
            id=post_id_from_url(guid),
            title=html.unescape(cdata("title")),
            subtitle="",
            date=parsedate_to_datetime(pub).astimezone(timezone.utc),
            url=link,
            body=body,
            tags=[html.unescape(c) for c in re.findall(r"<category><!\[CDATA\[(.*?)\]\]></category>", item)],
            source="rss",
        ))
    return posts


# ---------------------------------------------------------------- helpers

def slug_for(post):
    last = unquote(urlparse(post.url).path.rstrip("/").split("/")[-1])
    last = re.sub(r"-?[0-9a-f]{10,16}$", "", last) or post.title
    s = unidecode(last).lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    if len(s) > 80:
        s = s[:80].rsplit("-", 1)[0]
    return s or post.id


def image_filename(src, idx):
    name = unquote(urlparse(src).path.rstrip("/").split("/")[-1])
    name = re.sub(r"[^A-Za-z0-9._-]", "_", name)
    return f"{idx:02d}-{name}"


def download_image(src, dest):
    """Try the highest resolution Medium offers, fall back to the given src."""
    cached = [f for f in dest.parent.glob(dest.name + "*") if f.stat().st_size > 0]
    if cached:  # re-runs reuse what is already downloaded
        return cached[0]
    candidates = []
    m = re.match(r"(https://(?:cdn-images-\d|miro)\.medium\.com/)(?:max/\d+/|v2/resize:[^/]+/)?(.+)", src)
    if m:  # miro is Medium's current image host; cdn-images-1 rate-limits hard
        candidates.append(f"https://miro.medium.com/v2/resize:fit:2000/{m.group(2)}")
        candidates.append(f"https://cdn-images-1.medium.com/max/2000/{m.group(2)}")
    candidates.append(src)
    last_err = None
    for url in candidates:
        try:
            for attempt in range(4):  # back off on 429, then try the next host
                time.sleep(0.3)
                r = requests.get(url, headers=UA, timeout=60)
                if r.status_code != 429:
                    break
                time.sleep(int(r.headers.get("retry-after", 0) or 0) or 5 * 2 ** attempt)
            if r.ok and r.content and r.headers.get("content-type", "").startswith("image/"):
                if dest.suffix == "":
                    ext = r.headers["content-type"].split("/")[1].split(";")[0].replace("jpeg", "jpg")
                    dest = dest.with_suffix("." + ext)
                dest.write_bytes(r.content)
                return dest
            last_err = f"HTTP {r.status_code} {r.headers.get('content-type')}"
        except requests.RequestException as e:
            last_err = str(e)
    raise RuntimeError(f"could not download {src}: {last_err}")


def youtube_id(url):
    u = urlparse(url)
    q = parse_qs(u.query)
    for key in ("url", "src"):
        if key in q:
            vid = youtube_id(q[key][0])
            if vid:
                return vid
    if "youtube.com" in u.netloc:
        if u.path.startswith("/embed/"):
            return u.path.split("/")[2]
        if "v" in q:
            return q["v"][0]
    if "youtu.be" in u.netloc:
        return u.path.lstrip("/")
    return None


def fetch_gist(src):
    """<script src="https://gist.github.com/<user>/<id>.js?file=x"> -> (code, filename)."""
    u = urlparse(src)
    user, gid = u.path.strip("/").removesuffix(".js").split("/")[:2]
    fname = parse_qs(u.query).get("file", [None])[0]
    meta = requests.get(f"https://api.github.com/gists/{gid}", headers=UA, timeout=30).json()
    files = meta["files"]
    f = files.get(fname) if fname else next(iter(files.values()))
    return f["content"], f["filename"]


def fence(code, lang=""):
    ticks = "```"
    while ticks in code:
        ticks += "`"
    return f"{ticks}{lang}\n{code.rstrip()}\n{ticks}"


def lang_for(name_or_lang):
    if not name_or_lang:
        return ""
    s = name_or_lang.lower()
    ext = s.rsplit(".", 1)[-1] if "." in s else s
    alias = {"sol": "", "solidity": "", "py": "python", "js": "javascript", "ts": "typescript",
             "rs": "rust", "sh": "bash", "yml": "yaml", "md": "markdown"}
    ext = alias.get(ext, ext)
    return ext if ext in ZOLA_LANGS else ""


# ---------------------------------------------------------------- conversion

def existing_bundles(out_dir):
    """medium_id -> folder, so renamed folders are updated in place on re-import."""
    found = {}
    for md in Path(out_dir).glob("*/index.md"):
        m = re.search(r'^medium_id\s*=\s*"([^"]+)"', md.read_text("utf-8"), re.M)
        if m:
            found[m.group(1)] = md.parent
    return found


def convert(post, out_dir, warnings, existing=None):
    bundle = (existing or {}).get(post.id) or out_dir / slug_for(post)
    bundle.mkdir(parents=True, exist_ok=True)
    body = BeautifulSoup(str(post.body), "html.parser")
    raw = {}  # placeholder -> markdown/html that markdownify must not touch

    def stash(text):
        key = f"ZOLARAWBLOCK{len(raw)}X"
        raw[key] = text
        return key

    def replace_with_block(el, text):
        p = body.new_tag("p")
        p.string = stash(text)
        el.replace_with(p)

    # Title/subtitle headings duplicated inside the body (export only).
    for el in body.select(".graf--title"):
        el.decompose()
    # Medium starts every export section with a divider; drop only the first.
    dividers = body.select(".section-divider")
    if dividers:
        dividers[0].decompose()
    # Tracking pixels.
    for img in body.find_all("img"):
        if "/_/stat" in img.get("src", ""):
            img.decompose()

    # Link-preview cards ("mixtape" embeds) -> quoted card: title link, description, domain.
    for el in body.select(".graf--mixtapeEmbed"):
        a = el.select_one("a.markup--mixtapeEmbed-anchor") or el.find("a", href=True)
        if not a:
            continue
        title, desc = a.find("strong"), a.find("em")
        domain = "".join(s for s in a.find_all(string=True, recursive=False)).strip()
        lines = [f"**[{md_inline(title) if title else a['href']}]({a['href']})**"]
        if desc and desc.get_text(strip=True):
            lines.append(f"*{md_inline(desc)}*")
        if domain:
            lines.append(domain)
        replace_with_block(el, "\\\n".join("> " + l for l in lines))

    # Embedded tweets: the export only has an empty <a> to the tweet.
    for bq in body.select("blockquote.twitter-tweet"):
        a = bq.find("a", href=True)
        target = bq.find_parent("figure") or bq
        if a:
            user = urlparse(a["href"]).path.strip("/").split("/")[0]
            text = a.get_text(" ", strip=True) or f"Tweet by @{user}"
            replace_with_block(target, f"> [{text}]({a['href']})")
    for s in body.find_all("script", src=re.compile(r"platform\.twitter\.com")):
        s.decompose()

    # Gists.
    for s in body.find_all("script", src=re.compile(r"gist\.github\.com")):
        target = s.find_parent("figure") or s
        try:
            code, fname = fetch_gist(s["src"])
            replace_with_block(target, fence(code, lang_for(fname)))
        except Exception as e:
            warnings.append(f"{post.title}: gist {s['src']} not fetched ({e}); left as link")
            replace_with_block(target, f"[View gist]({s['src']})")

    # iframes (YouTube via embedly, or other embeds).
    for fr in body.find_all("iframe"):
        target = fr.find_parent("figure") or fr
        cap = target.find("figcaption") if target.name == "figure" else None
        src = html.unescape(fr.get("src", ""))
        vid = youtube_id(src)
        if vid:
            block = (f'<div style="position:relative;padding-bottom:56.25%;height:0;overflow:hidden">'
                     f'<iframe src="https://www.youtube-nocookie.com/embed/{vid}" '
                     f'style="position:absolute;top:0;left:0;width:100%;height:100%;border:0" '
                     f'allowfullscreen loading="lazy" title="YouTube video"></iframe></div>')
        else:
            warnings.append(f"{post.title}: non-YouTube embed {src} kept as link")
            block = f"[Embedded content]({src})"
        if cap and cap.get_text(strip=True):
            block += "\n\n" + stash_caption(cap, stash)
        replace_with_block(target, block)

    # Images (inside figures or bare).
    idx = 0
    for img in list(body.find_all("img")):
        src = img.get("src")
        if not src:
            continue
        idx += 1
        target = img.find_parent("figure") or img
        cap = target.find("figcaption") if target.name == "figure" else None
        dest = bundle / image_filename(src, idx)
        try:
            dest = download_image(src, dest)
            ref = dest.name
        except RuntimeError as e:
            warnings.append(f"{post.title}: {e}")
            ref = src
        alt = (img.get("alt") or "").replace("]", "\\]").replace("\n", " ")
        block = f"![{alt}]({ref})"
        if cap and cap.get_text(strip=True):
            block += "\n\n" + stash_caption(cap, stash)
        if target.name == "figure" or target.parent.name in ("section", "div", "[document]"):
            replace_with_block(target, block)
        else:  # inline image inside a paragraph
            img.replace_with(stash(block))

    # Code blocks: <br> -> newline, keep text verbatim. Medium allows links inside
    # code blocks; fenced code can't hold them, so those become raw <pre> HTML.
    for pre in body.find_all("pre"):
        for br in pre.find_all("br"):
            br.replace_with("\n")
        if pre.find("a", href=True):
            replace_with_block(pre, f"<pre><code>{pre_html(pre)}</code></pre>")
        else:
            lang = lang_for(pre.get("data-code-block-lang", ""))
            replace_with_block(pre, fence(pre.get_text(), lang))

    # `<code><a>x</a></code>` -> `<a><code>x</code></a>` so the link survives.
    for code in body.find_all("code"):
        a = code.find("a", href=True)
        if a and code.get_text() == a.get_text():
            new_a = body.new_tag("a", href=a["href"])
            new_code = body.new_tag("code")
            new_code.string = a.get_text()
            new_a.append(new_code)
            code.replace_with(new_a)

    # Whitespace-only formatting (`to<strong> </strong>a`) would vanish along
    # with its space; keep the space.
    for tag in body.find_all(["strong", "em", "b", "i", "u", "s", "mark"]):
        if tag.parent is not None and not tag.get_text().strip() and not tag.find("img"):
            tag.replace_with(" " if tag.get_text() else "")

    # Medium's h3 is the big heading, h4 the small one.
    for h in body.find_all(["h3", "h4"]):
        h.name = {"h3": "h2", "h4": "h3"}[h.name]

    md = markdownify(str(body), heading_style="ATX", bullets="-", strip=["section", "div", "span"])
    # Tidy and escape while code/embeds are still placeholders, so they stay verbatim.
    md = re.sub(r"[ \t]+\n", "\n", md)
    md = re.sub(r"\n{3,}", "\n\n", md).strip() + "\n"
    md = escape_angle_brackets(md)
    for key, val in reversed(list(raw.items())):  # nested placeholders resolve last-in-first
        md = md.replace(key, val)

    index = bundle / "index.md"
    if index.is_file():  # keep hand-edited front matter (title, tags, ...) on re-import
        old = re.match(r"(\+\+\+\n.*?\n\+\+\+\n)", index.read_text("utf-8"), re.S)
        if old:
            index.write_text(old.group(1) + md, "utf-8")
            return bundle, idx

    fm = ["+++",
          f"title = {json.dumps(post.title, ensure_ascii=False)}",
          f"date = {post.date.astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}"]
    if post.subtitle:
        fm.append(f"description = {json.dumps(post.subtitle, ensure_ascii=False)}")
    if post.tags:
        fm += ["", "[taxonomies]", f"tags = {json.dumps(post.tags, ensure_ascii=False)}"]
    fm += ["", "[extra]", f'medium_id = "{post.id}"', f'medium_url = "{post.url}"', "+++", ""]
    (bundle / "index.md").write_text("\n".join(fm) + md, "utf-8")
    return bundle, idx


def md_inline(el):
    return escape_angle_brackets(markdownify(el.decode_contents()).strip().replace("\n", " "))


def pre_html(node):
    """Inner HTML of a <pre> keeping only text and links (formatting dropped)."""
    out = []
    for child in node.children:
        if isinstance(child, NavigableString):
            out.append(html.escape(str(child), quote=False))
        elif child.name == "a" and child.get("href"):
            out.append(f'<a href="{html.escape(child["href"])}">{pre_html(child)}</a>')
        else:
            out.append(pre_html(child))
    return "".join(out)


def stash_caption(cap, stash):
    text = md_inline(cap)
    return stash(f"*{text}*") if text else ""


def escape_angle_brackets(md):
    """Prose like `run foo <amount>` would be parsed as an HTML tag and vanish.
    Escape '<' outside code fences, inline code, autolinks and our embed HTML."""
    out, fence = [], None
    for line in md.split("\n"):
        m = re.match(r"^(`{3,})", line)
        if m and (fence is None or m.group(1) == fence):
            fence = None if fence else m.group(1)
            out.append(line)
            continue
        if fence or line.startswith("<div style="):
            out.append(line)
            continue
        parts = re.split(r"(`+[^`]*?`+)", line)
        parts = [p if p.startswith("`") else re.sub(r"<(?!https?://)", "&lt;", p) for p in parts]
        out.append("".join(parts))
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--export")
    ap.add_argument("--rss")
    ap.add_argument("--out", default="content/blog")
    ap.add_argument("--skip", action="append", default=[], metavar="MEDIUM_ID",
                    help="Medium post id not to import (repeatable)")
    args = ap.parse_args()
    if not (args.export or args.rss):
        ap.error("pass --export and/or --rss")

    posts, skipped = {}, []
    rss = parse_rss(args.rss) if args.rss else []
    if args.export:
        exp, skipped = parse_export(args.export)
        posts = {p.id: p for p in exp}
    rss_tags = {p.id: p.tags for p in rss}
    for p in rss:
        posts.setdefault(p.id, p)
    for p in posts.values():
        if not p.tags:
            p.tags = rss_tags.get(p.id, [])

    for pid in args.skip:
        if posts.pop(pid, None):
            print(f"skipped {pid} (--skip)")

    out = Path(args.out)
    existing = existing_bundles(out)
    warnings = []
    for p in sorted(posts.values(), key=lambda p: p.date):
        bundle, n = convert(p, out, warnings, existing)
        print(f"{p.date:%Y-%m-%d}  {n:3d} img  {bundle}  [{p.source}]")
    print(f"\nImported {len(posts)} posts.")
    for name, why in skipped:
        print(f"skipped {name}: {why}")
    for w in warnings:
        print("WARNING:", w, file=sys.stderr)


if __name__ == "__main__":
    main()
