#!/usr/bin/env python3
"""Verify imported Zola posts against the original Medium content.

Deliberately does NOT reuse the importer's conversion code: it extracts text,
images, links, code blocks and embeds from the Medium HTML with plain
BeautifulSoup and compares them with each index.md (and the image files next
to it), so an importer bug cannot hide itself.

Checks, per Medium post:
  - a page with the same extra.medium_id exists
  - title and published date match
  - images: every Medium image is present locally, in order, non-empty, and a
    real image file (magic bytes); no image is left pointing at a remote URL
  - text: every word (every character for CJK) of the body appears in the
    page, in order; missing runs are printed
  - every hyperlink target is present
  - code-block and embed counts match

Usage:
  python3 scripts/verify_medium_import.py --export ~/Downloads/medium-export.zip \
      [--rss feed.xml] [--content content/blog]
Exit status 1 if anything fails.
"""
import argparse
import difflib
import html
import json
import re
import sys
import zipfile
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import unquote, urlparse

from bs4 import BeautifulSoup
from markdown_it import MarkdownIt

MAGIC = [b"\xff\xd8\xff", b"\x89PNG", b"GIF8", b"RIFF", b"<svg", b"<?xml"]


def pid(url):
    m = re.search(r"([0-9a-f]{10,16})/?$", urlparse(url).path)
    return m.group(1) if m else None


# ------------------------------------------------------------ Medium side

def export_posts(path):
    p = Path(path).expanduser()
    if p.is_file():
        z = zipfile.ZipFile(p)
        files = [(Path(n).name, z.read(n).decode()) for n in z.namelist()
                 if re.match(r"^(.*/)?posts/[^/]+\.html$", n)]
    else:
        d = p / "posts" if (p / "posts").is_dir() else p
        files = [(f.name, f.read_text("utf-8")) for f in d.glob("*.html")]
    out, info = [], []
    for name, text in sorted(files):
        if name.startswith("draft_"):
            continue
        s = BeautifulSoup(text, "html.parser")
        body, canon, t = (s.select_one('section[data-field="body"]'),
                          s.select_one("a.p-canonical"), s.select_one("time.dt-published"))
        if not (body and canon and t):
            info.append(f"{name}: not a published post")
            continue
        if not body.select_one(".graf--title"):
            txt = body.get_text(" ", strip=True)
            info.append(f"{name}: response/comment (no story title), not expected on the blog: {txt[:60]!r}")
            continue
        out.append(dict(id=pid(canon["href"]), title=s.select_one("h1.p-name").get_text(strip=True),
                        date=datetime.fromisoformat(t["datetime"].replace("Z", "+00:00")),
                        body=body, body_has_title=True, src=name))
    return out, info


def rss_posts(path):
    xml = Path(path).read_text("utf-8")
    out = []
    for item in re.findall(r"<item>(.*?)</item>", xml, re.S):
        c = lambda tag: re.search(rf"<{tag}><!\[CDATA\[(.*?)\]\]></{tag}>", item, re.S).group(1)
        out.append(dict(
            id=pid(re.search(r"<guid[^>]*>(.*?)</guid>", item).group(1)),
            title=html.unescape(c("title")),
            date=parsedate_to_datetime(re.search(r"<pubDate>(.*?)</pubDate>", item).group(1)),
            body=BeautifulSoup(f"<section>{c('content:encoded')}</section>", "html.parser").section,
            body_has_title=False, src="rss"))
    return out


def medium_facts(post):
    body = BeautifulSoup(str(post["body"]), "html.parser")
    for fr in body.find_all("iframe"):  # RSS puts a fallback <a> inside iframes
        fr.clear()
    for el in body.select(".graf--title"):  # title is compared separately (it may be edited)
        el.decompose()
    # RSS appends "<title> was originally published in <publication> on Medium..." - not content.
    for p in body.find_all("p"):
        if "was originally published in" in p.get_text() and p.find_next_sibling() is None:
            hr = p.find_previous_sibling()
            if hr is not None and hr.name == "hr":
                hr.decompose()
            p.decompose()
    imgs = [i["src"] for i in body.find_all("img", src=True) if "/_/stat" not in i["src"]]
    links = sorted({html.unescape(a["href"]) for a in body.find_all("a", href=True)})
    gists = body.find_all("script", src=re.compile("gist.github.com"))
    codes = len(body.find_all("pre")) + len(gists)
    embeds = len(body.find_all("iframe"))
    for el in body.find_all(["script", "style"]):
        el.decompose()
    text = inline_text(body)  # title is checked separately
    return dict(imgs=imgs, links=links, codes=codes, embeds=embeds, text=text)


# ------------------------------------------------------------ Zola side

def load_pages(content):
    pages = {}
    for md in Path(content).rglob("*.md"):
        raw = md.read_text("utf-8")
        m = re.match(r"\+\+\+\n(.*?)\n\+\+\+\n(.*)", raw, re.S)
        if not m:
            continue
        fm, body = m.groups()
        mid = re.search(r'^medium_id\s*=\s*"([^"]+)"', fm, re.M)
        if not mid:
            continue
        title = json.loads(re.search(r"^title\s*=\s*(.*)$", fm, re.M).group(1))
        date = datetime.fromisoformat(re.search(r"^date\s*=\s*(\S+)", fm, re.M).group(1).replace("Z", "+00:00"))
        pages[mid.group(1)] = dict(path=md, title=title, date=date, body=body)
    return pages


MD = MarkdownIt("commonmark", {"html": True}).enable(["table", "strikethrough"])


def page_facts(page):
    """Render the Markdown with a CommonMark parser (as Zola does) and inspect
    the result, so text swallowed as raw HTML or broken syntax is caught."""
    s = BeautifulSoup(MD.render(page["body"]), "html.parser")
    imgs = [unquote(i["src"]) for i in s.find_all("img", src=True)]
    links = {a["href"] for a in s.find_all("a", href=True)}
    links |= {f["src"] for f in s.find_all("iframe", src=True)}
    codes = len(s.find_all("pre"))
    embeds = len(s.find_all("iframe")) + sum(a.get_text() == "Embedded content" for a in s.find_all("a"))
    text = inline_text(s)
    return dict(imgs=imgs, links=links, codes=codes, embeds=embeds, text=text)


def inline_text(soup):
    """Text with inline tags merged, so `6721975<strong>L</strong>` stays one word
    on both sides; block elements are still separated by spaces."""
    for t in soup.find_all(["a", "strong", "em", "b", "i", "u", "s", "del", "mark", "code", "span", "sup", "sub"]):
        t.unwrap()
    soup.smooth()
    return soup.get_text(" ")


def tokens(text):
    text = unquote(html.unescape(text)).lower()  # autolinks render URL-decoded
    return re.findall(r"[a-z0-9]+|[^\W\da-z_]", text)


def check_post(post, page):
    errs = []
    # A page title that is a trimmed part of the Medium title counts as an intentional edit.
    if page["title"].strip() not in post["title"].strip():
        errs.append(f"title differs: {post['title']!r} vs {page['title']!r}")
    if abs((post["date"] - page["date"]).total_seconds()) > 60:
        errs.append(f"date differs: {post['date']} vs {page['date']}")

    m, z = medium_facts(post), page_facts(page)
    folder = page["path"].parent

    # Images
    if len(m["imgs"]) != len(z["imgs"]):
        errs.append(f"image count {len(m['imgs'])} on Medium vs {len(z['imgs'])} in page")
    for i, (src, ref) in enumerate(zip(m["imgs"], z["imgs"]), 1):
        if ref.startswith("http"):
            errs.append(f"image {i} still remote: {ref}")
            continue
        f = folder / ref
        mid = re.sub(r"[^A-Za-z0-9._-]", "_", unquote(urlparse(src).path.split("/")[-1]))
        if not f.is_file() or f.stat().st_size == 0:
            errs.append(f"image {i} missing/empty: {ref}")
        elif not any(f.read_bytes()[:8].startswith(sig) for sig in MAGIC):
            errs.append(f"image {i} is not an image file: {ref}")
        elif Path(mid).stem not in f.name:
            errs.append(f"image {i} out of order: expected Medium id {mid}, got {ref}")

    # Text
    a, b = tokens(m["text"]), tokens(z["text"])
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    missing = [(i1, i2) for op, i1, i2, _, _ in sm.get_opcodes() if op in ("delete", "replace")]
    n_missing = sum(i2 - i1 for i1, i2 in missing)
    if n_missing:
        errs.append(f"text: {n_missing}/{len(a)} tokens missing")
        for i1, i2 in missing[:8]:
            ctx = " ".join(a[max(0, i1 - 4):i1]) + " [[" + " ".join(a[i1:i2]) + "]] " + " ".join(a[i2:i2 + 4])
            errs.append(f"   ...{ctx[:200]}...")

    # Links
    norm = lambda u: unquote(u).rstrip("/")
    have = {norm(u) for u in z["links"]}
    for href in m["links"]:
        if norm(href) not in have:
            errs.append(f"link missing: {href}")

    if m["codes"] != z["codes"]:
        errs.append(f"code blocks {m['codes']} on Medium vs {z['codes']} in page")
    if m["embeds"] != z["embeds"]:
        errs.append(f"embeds {m['embeds']} on Medium vs {z['embeds']} in page")
    return errs, len(m["imgs"]), len(a)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--export")
    ap.add_argument("--rss")
    ap.add_argument("--content", default="content/blog")
    ap.add_argument("--skip", action="append", default=[], metavar="MEDIUM_ID",
                    help="Medium post id intentionally not imported (repeatable)")
    args = ap.parse_args()
    if not (args.export or args.rss):
        ap.error("pass --export and/or --rss")

    posts, info = ([], [])
    if args.export:
        posts, info = export_posts(args.export)
    if args.rss:  # independent second source: latest posts as Medium serves them today
        seen = {p["id"] for p in posts}
        rss = rss_posts(args.rss)
        posts += [p for p in rss if p["id"] not in seen]
        for p in rss:
            if p["id"] in seen:
                posts.append(p)  # verify against both copies

    pages = load_pages(args.content)
    failed, total_imgs = 0, 0

    for p in posts:
        if p["id"] in args.skip:
            if p["id"] in pages:
                print(f"FAIL  skipped post still present: {pages[p['id']]['path']}")
                failed += 1
            else:
                info.append(f"skipped on purpose: {p['title']}")
    posts = [p for p in posts if p["id"] not in args.skip]
    for post in sorted(posts, key=lambda p: p["date"]):
        page = pages.get(post["id"])
        label = f"{post['date']:%Y-%m-%d} {post['title'][:70]} [{post['src']}]"
        if not page:
            print(f"FAIL  {label}\n      no page with medium_id={post['id']}")
            failed += 1
            continue
        errs, n_img, n_tok = check_post(post, page)
        total_imgs += n_img
        if errs:
            failed += 1
            print(f"FAIL  {label}")
            for e in errs:
                print(f"      {e}")
        else:
            print(f"OK    {label}  ({n_img} images, {n_tok} tokens)")

    extra = set(pages) - {p["id"] for p in posts}
    for mid in extra:
        print(f"NOTE  page {pages[mid]['path']} has medium_id={mid} not in the given sources")
    for i in info:
        print(f"INFO  {i}")
    print(f"\n{len(posts) - failed}/{len(posts)} checks passed, {total_imgs} images verified.")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
