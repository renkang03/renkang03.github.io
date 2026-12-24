"""Builds the website. Needs only Python, nothing to install.

    python build.py            build the site into the _site folder
    python build.py --serve    preview at http://localhost:8000 (rebuilds as you edit)

pages/      one HTML file per page
posts/      one Markdown file per blog post: drop a file in and it becomes a page
static/     copied as is (styles, scripts, images, the game, the resume)
layout.html the header and footer around every page
"""
import datetime
import functools
import html
import http.server
import re
import shutil
import sys
import urllib.parse
import webbrowser
from pathlib import Path

from markdown_lite import to_html

SITE = {
    "name": "Ren Kang Lee",
    "url": "https://renkang03.github.io",  # change this if the site lives elsewhere
    "email": "rk8lee@gmail.com",
    "github": "https://github.com/renkang03",
}

HERE = Path(__file__).parent
OUT = HERE / "_site"
esc = functools.partial(html.escape, quote=True)


def read(path):
    """Split a file into its settings (between --- lines at the top) and its body."""
    text = path.read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    match = re.match(r"\s*---\n(.*?)\n---[ \t]*(?:\n|$)(.*)", text, re.S)
    if not match:
        return {}, text
    settings = {}
    for line in match[1].splitlines():
        key, colon, value = line.partition(":")
        if colon:
            settings[key.strip().lower()] = value.strip().strip("\"'")
    return settings, match[2]


def fill(template, values):
    return re.sub(r"\{\{(\w+)\}\}", lambda m: str(values.get(m[1], m[0])), template)


def nice_date(day):
    return f"{day:%B} {day.day}, {day.year}" if day else ""


def load_posts(drafts):
    posts, slugs = [], {}
    for path in sorted((HERE / "posts").iterdir()):
        if path.suffix.lower() not in (".md", ".markdown", ".txt") or path.name.startswith("_"):
            continue
        settings, body = read(path)
        draft = settings.get("draft", "").lower() in ("true", "yes")
        if draft and not drafts:
            continue

        # The file name can carry the date: 2027-01-15-my-post.md
        stem = re.sub(r"\.(md|markdown)$", "", path.stem, flags=re.I)
        named = re.match(r"(\d{4}-\d{2}-\d{2})[-_ ]*(.*)", stem)
        date_text = settings.get("date") or (named[1] if named else "")
        try:
            day = datetime.date.fromisoformat(date_text)
        except ValueError:
            day = None
            print(f"  Note: {path.name} has no date like 2027-01-15, so none is shown.")
        name = (named[2] if named else stem) or stem

        # No title setting? Use a "# Heading" on the first line, or the file name.
        heading = re.match(r"\s*#[ \t]+(.+?)[ \t]*#*[ \t]*(?:\n|$)", body)
        title = settings.get("title")
        if heading and title in (None, "", heading[1]):
            title, body = heading[1], body[heading.end():]
        title = title or name.replace("-", " ").replace("_", " ").capitalize()

        slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "post"
        if slug in slugs:
            sys.exit(f"Two posts would share the address /blog/{slug}/: "
                     f"{slugs[slug]} and {path.name}. Rename one of them.")
        slugs[slug] = path.name
        posts.append({"title": title, "summary": settings.get("summary", ""), "day": day,
                      "slug": slug, "body": body, "draft": draft,
                      **{key: settings.get(key, "") for key in ("image", "image_alt", "image_position", "caption")}})
    posts.sort(key=lambda p: p["day"] or datetime.date.max, reverse=True)
    return posts


def fix_images(content, root):
    """Pictures live in posts/images, which is copied to /blog/images."""
    return re.sub(r'((?:src|href)=")(?:\./)?images/', rf"\1{root}blog/images/", content)


def figure(post, root):
    """The post's main picture, from its image, image_alt, image_position and caption settings."""
    if not post["image"]:
        return ""
    place = f' style="object-position: {esc(post["image_position"])}"' if post["image_position"] else ""
    caption = f"<figcaption>{esc(post['caption'])}</figcaption>" if post["caption"] else ""
    return fix_images(f'<figure><img src="{esc(post["image"])}" alt="{esc(post["image_alt"])}"{place}>{caption}</figure>', root)


def byline(post):
    when = f'<time datetime="{post["day"]}">{nice_date(post["day"])}</time>' if post["day"] else ""
    draft = '<span class="draft">Draft: only visible in your preview</span>' if post["draft"] else ""
    return f'<p class="by">{when}{draft}</p>' if when or draft else ""


def deck(post):
    return f'<p class="deck">{esc(post["summary"])}</p>' if post["summary"] else ""


def cover(posts, root):
    """The home page's cover story: the newest post, with its opening paragraphs."""
    if not posts:
        return (f'<h2><a href="{root}projects/">Endless Runner</a></h2><p class="deck">A browser game with no frameworks '
                f"and no image files. You can play it here.</p>")
    p = posts[0]
    link = f'{root}blog/{p["slug"]}/'
    opening = []
    before_heading = re.split(r"^<h\d", to_html(p["body"]), maxsplit=1, flags=re.M)[0]
    for para in re.findall(r"^<p>(.*?)</p>$", before_heading, re.S | re.M):
        if "<img" not in para and sum(map(len, opening)) < 420 and len(opening) < 3:
            opening.append(re.sub(r"</?a\b[^>]*>", "", para))
    more = f'<a href="{link}">Read the full post</a>'
    story = "".join(f"<p>{para}</p>" for para in opening[:-1]) + f"<p>{opening[-1] if opening else ''} {more}</p>"
    return (f'{figure(p, root)}<h2><a href="{link}">{esc(p["title"])}</a></h2>{deck(p)}{byline(p)}'
            f'<div class="story{" single" if len(opening) < 2 else ""}">{story}</div>')


def post_rows(posts, root):
    rows = []
    for p in posts:
        rows.append(f'<li><h3><a href="{root}blog/{p["slug"]}/">{esc(p["title"])}</a></h3>'
                    + (f"<p>{esc(p['summary'])}</p>" if p["summary"] else "") + f"{byline(p)}</li>")
    return '<ul class="rows">' + "".join(rows) + "</ul>" if rows else ""


def more_posts(posts, root):
    if len(posts) < 2:
        return ""
    return (f'<section class="also"><h2>Also on the blog</h2>{post_rows(posts[1:4], root)}'
            f'<p><a href="{root}blog/">All posts</a></p></section>')


def post_list(posts, root):
    if not posts:
        return '<p class="deck empty">The first post is on its way.</p>'
    p = posts[0]
    link = f'{root}blog/{p["slug"]}/'
    return (f'<article class="lead{"" if p["image"] else " plain"}">{figure(p, root)}<div>'
            f'<h2><a href="{link}">{esc(p["title"])}</a></h2>{deck(p)}{byline(p)}</div></article>' + post_rows(posts[1:], root))


def feed(posts):
    items = []
    for p in posts:
        link = f"{SITE['url']}/blog/{p['slug']}/"
        when = f"<pubDate>{p['day']:%a, %d %b %Y} 00:00:00 GMT</pubDate>" if p["day"] else ""
        items.append(f"<item><title>{esc(p['title'])}</title><link>{link}</link><guid>{link}</guid>{when}"
                     f"<description>{esc(p['summary'])}</description></item>")
    return ('<?xml version="1.0" encoding="utf-8"?>\n<rss version="2.0"><channel>'
            f"<title>{esc(SITE['name'])}</title><link>{SITE['url']}/</link>"
            f"<description>Blog posts by {esc(SITE['name'])}</description>{''.join(items)}</channel></rss>\n")


def check_links():
    """Warn about links to pages, files or sections of this site that don't exist."""
    for page in OUT.rglob("*.html"):
        for link in re.findall(r'(?:href|src)="([^"]+)"', page.read_text(encoding="utf-8")):
            path, _, section = html.unescape(link).partition("#")
            if re.match(r"[a-z]+:|/", path):
                continue
            target = (page.parent / urllib.parse.unquote(path)).resolve() if path else page
            if target.is_dir():
                target = target / "index.html"
            if not target.exists() or (section and target.suffix == ".html"
                                       and f'id="{section}"' not in target.read_text(encoding="utf-8")):
                print(f"  Broken link on {page.relative_to(OUT).as_posix()}: {link}")


def build(preview=False):
    posts = load_posts(drafts=preview)
    layout = (HERE / "layout.html").read_text(encoding="utf-8")
    if OUT.exists():
        shutil.rmtree(OUT, ignore_errors=True)
    shutil.copytree(HERE / "static", OUT, dirs_exist_ok=True)
    if (HERE / "posts" / "images").exists():
        shutil.copytree(HERE / "posts" / "images", OUT / "blog" / "images", dirs_exist_ok=True)

    def write(address, content, title, description, section, root=None):
        """address is '' for the home page, 'about/' for /about/, or a file name."""
        root = "../" * address.count("/") if root is None else root
        values = {**SITE, "root": root, "description": esc(description), "address": address,
                  "title": esc(title if title == SITE["name"] else f"{title} | {SITE['name']}"),
                  "year": datetime.date.today().year,
                  "issue": f"{posts[0]['day'] if posts and posts[0]['day'] else datetime.date.today():%B %Y}",
                  "cover": cover(posts, root), "more_posts": more_posts(posts, root), "post_list": post_list(posts, root),
                  # The name across the top is the main heading on the home page only.
                  "brand": f"<h1>{esc(SITE['name'])}</h1>" if section == "index"
                           else f'<p><a href="{root}">{esc(SITE["name"])}</a></p>'}
        for name in ("about", "projects", "blog", "contact"):
            values[f"on_{name}"] = ' aria-current="page"' if name == section else ""
        # Content goes in last, so {{...}} written inside a blog post is left alone.
        if section != "post":
            content = fill(content, values)
        else:
            values["on_blog"] = ' aria-current="true"'
        target = OUT / (address + "index.html" if address == "" or address.endswith("/") else address)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(fill(layout, {**values, "content": content}), encoding="utf-8")

    for path in sorted((HERE / "pages").glob("*.html")):
        settings, body = read(path)
        name = path.stem
        address = {"index": "", "404": "404.html"}.get(name, name + "/")
        # The 404 page can appear at any depth, so its links must be absolute.
        root = ("/" if preview else SITE["url"] + "/") if name == "404" else None
        write(address, body, settings.get("title", SITE["name"]), settings.get("description", ""), name, root)

    for p in posts:
        root = "../../"
        body = fix_images(to_html(p["body"]), root)
        article = (f'<main id="main" class="page"><article class="post"><header><h1>{esc(p["title"])}</h1>{deck(p)}{byline(p)}</header>'
                   f'{figure(p, root)}<div class="prose">{body}</div>'
                   f'<p class="back"><a href="{root}blog/">All posts</a></p></article></main>')
        write(f"blog/{p['slug']}/", article, p["title"], p["summary"], "post")

    (OUT / "feed.xml").write_text(feed([p for p in posts if not p["draft"]]), encoding="utf-8")
    check_links()
    print(f"Built {len(list(OUT.rglob('*.html')))} pages, {len(posts)} blog post(s), into {OUT.name}/")


def serve(port=8000):
    def snapshot():
        return {f: f.stat().st_mtime for f in HERE.rglob("*")
                if f.is_file() and not {"_site", ".git", "__pycache__"} & set(f.relative_to(HERE).parts)}

    class Preview(http.server.SimpleHTTPRequestHandler):
        seen = snapshot()

        def do_GET(self):
            wants_page = self.path.split("?")[0].endswith(("/", ".html"))
            if wants_page and (now := snapshot()) != Preview.seen:
                Preview.seen = now
                try:
                    build(preview=True)
                except (Exception, SystemExit) as problem:
                    print(f"  Could not rebuild: {problem}")
            super().do_GET()

        def end_headers(self):
            self.send_header("Cache-Control", "no-store")
            super().end_headers()

        def send_error(self, code, message=None, explain=None):
            page = OUT / "404.html"
            if code != 404 or not page.exists():
                return super().send_error(code, message, explain)
            data = page.read_bytes()
            self.send_response(404)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):
            pass

    build(preview=True)
    class Server(http.server.ThreadingHTTPServer):
        allow_reuse_address = sys.platform != "win32"  # on Windows this would let two previews share a port

    try:
        server = Server(("127.0.0.1", port), functools.partial(Preview, directory=str(OUT)))
    except OSError:
        print(f"Port {port} is already in use, probably by a preview in another window.")
        if "--open" in sys.argv:
            webbrowser.open(f"http://localhost:{port}")
        return
    print(f"Preview: http://localhost:{port}   (press Ctrl+C to stop)")
    if "--open" in sys.argv:
        webbrowser.open(f"http://localhost:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    serve() if "--serve" in sys.argv else build()
