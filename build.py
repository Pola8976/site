from datetime import datetime
from email.utils import format_datetime
from hashlib import sha256
import os
import re
import json
import shutil
import markdown
import yaml
from html.parser import HTMLParser
from jinja2 import Environment, FileSystemLoader

# --- Configuration ---
CONTENT_DIR = "content"
DIST_DIR = "dist"
BLOG_DIR = "blog"
STATIC_DIR = "static"
TEMPLATES_DIR = "templates"
PRODUCTION_URL = "https://amitdivekar.com"
SLUG = r"[a-z0-9]+(?:-[a-z0-9]+)*"


class PostMetaParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.meta = {}

    def handle_starttag(self, tag, attrs):
        if tag == "meta":
            attrs_dict = dict(attrs)
            name = attrs_dict.get("name")
            content = attrs_dict.get("content")
            if not name or not content:
                return

            if name in ["revisions", "custom-properties"]:
                try:
                    self.meta[name] = json.loads(content)
                except json.JSONDecodeError:
                    self.meta[name] = None
            elif name == "tags":
                self.meta[name] = [t.strip() for t in content.split(",") if t.strip()]
            else:
                self.meta[name] = content


def extract_html_meta(raw_content):
    """Parses standard HTML <head> metadata."""
    parts = raw_content.split("</head>", 1)

    if len(parts) == 2:
        head_block = parts[0] + "</head>"
        body_raw = parts[1]
    else:
        head_block = ""
        body_raw = raw_content

    parser = PostMetaParser()
    parser.feed(head_block)

    match = re.search(r"<body[^>]*>(.*?)</body>", body_raw, re.IGNORECASE | re.DOTALL)
    body_content = match.group(1).strip() if match else body_raw.strip()

    return parser.meta, body_content


def extract_md_meta(raw_content):
    """Parses YAML frontmatter from Markdown files."""
    meta = {}
    body_raw = raw_content

    # Check if the file starts with YAML frontmatter
    if raw_content.startswith("---"):
        # Split on the first two instances of '---'
        parts = raw_content.split("---", 2)
        if len(parts) >= 3:
            try:
                # safe_load converts the YAML into a Python dictionary natively
                meta = yaml.safe_load(parts[1]) or {}
            except yaml.YAMLError as e:
                print(f"YAML Parse Error: {e}")

            body_raw = parts[2].strip()

    # Normalize tags: YAML might parse them as a list naturally, or a comma string
    if "tags" in meta:
        if isinstance(meta["tags"], str):
            meta["tags"] = [t.strip() for t in meta["tags"].split(",") if t.strip()]
        elif isinstance(meta["tags"], list):
            meta["tags"] = [str(t).strip() for t in meta["tags"]]

    # Compile the remaining Markdown body to HTML
    body_content = markdown.markdown(body_raw, extensions=["fenced_code"])

    return meta, body_content


def parse_file(filepath):
    with open(filepath, "r", encoding="utf-8") as f:
        raw_content = f.read()

    is_markdown = filepath.endswith(".md")

    # Route to the correct parser
    if is_markdown:
        meta, body_content = extract_md_meta(raw_content)
    else:
        meta, body_html = extract_html_meta(raw_content)
        body_content = body_html

    revisions = meta.get("revisions", [])
    if revisions and isinstance(revisions, list) and len(revisions) > 0:
        # Original publish date is the first entry
        meta["original_date"] = revisions[0].get("date", "1970-01-01")
        # Current revision number comes from the latest entry
        meta["revision"] = str(revisions[-1].get("number", "1.0"))
    else:
        meta["original_date"] = "1970-01-01"
        meta["revision"] = "1.0"

    if "tags" not in meta:
        meta["tags"] = []

    page_type = meta.get("page-type", "blog-article")
    collection_name = "articles" if page_type == "blog-article" else "tils"

    filename = os.path.basename(filepath)
    match = re.fullmatch(rf"0*([1-9][0-9]*)-({SLUG})", os.path.splitext(filename)[0])
    if not match:
        raise ValueError(f"{filename}: expected a positive number and slug, e.g. 00004-my-post.md")
    post_id, slug = int(match[1]), match[2]

    if not body_content.startswith('<article id="post-canvas">'):
        body_content = f'<article id="post-canvas">\n{body_content}\n</article>'

    # Format date for RSS (RFC 2822)
    try:
        dt = datetime.strptime(meta["original_date"], "%Y-%m-%d")
        date_label = f"{dt.day} {dt:%b %Y}"
        rfc_date = format_datetime(dt)
    except ValueError:
        date_label = meta["original_date"]
        rfc_date = format_datetime(datetime.now())

    return {
        "meta": meta,
        "id": post_id,
        "permalink": f"/x/{post_id}",
        "slug": slug,
        "collection": collection_name,
        "date_label": date_label,
        "url_path": f"/{BLOG_DIR}/{slug}/",
        "body_content": body_content,
        "search_text": re.sub(r"<[^>]+>", " ", body_content).replace("\n", " "),
        "rfc_date": rfc_date,
    }


def build_redirects(posts):
    claimed = {f"/{BLOG_DIR}/{name}/" for name in ("articles", "tils", "static")}
    redirects = {}

    def claim(path):
        if path in claimed:
            raise ValueError(f"Duplicate or reserved blog path: {path}")
        claimed.add(path)

    for post in posts:
        target = post["url_path"]
        claim(target)
        short = post["permalink"]
        if short in redirects:
            raise ValueError(f"Duplicate post ID {post['id']}: {redirects[short][0]} and {target}")
        redirects[short] = (target, 302)

        meta = post["meta"]
        aliases = meta.get("aliases", [])
        if isinstance(aliases, str):
            aliases = [alias.strip() for alias in aliases.split(",")]
        if not isinstance(aliases, list):
            raise ValueError(f"Expected a list of aliases for {target}")
        if "original-path" in meta:
            aliases = [meta["original-path"], *aliases]

        for path in aliases:
            if not isinstance(path, str) or not re.fullmatch(
                rf"/{BLOG_DIR}/(?:(?:articles|tils)/)?{SLUG}/", path
            ):
                raise ValueError(f"Invalid blog path for {target}: {path!r}")
            claim(path)
            redirects[path.rstrip("/")] = (target, 301)
    return redirects


def build_site():
    print("Parsing content...")
    posts = []
    if os.path.exists(CONTENT_DIR):
        for filename in sorted(os.listdir(CONTENT_DIR)):
            if filename.endswith((".html", ".md")):
                posts.append(parse_file(os.path.join(CONTENT_DIR, filename)))

    redirects = build_redirects(posts)
    posts.sort(key=lambda x: x["meta"]["original_date"], reverse=True)

    print("Cleaning dist/...")
    if os.path.exists(DIST_DIR):
        shutil.rmtree(DIST_DIR)
    os.makedirs(DIST_DIR)

    # Create the nested /dist/blog/ directory
    out_root = os.path.join(DIST_DIR, BLOG_DIR)
    os.makedirs(out_root, exist_ok=True)

    if os.path.exists(STATIC_DIR):
        shutil.copytree(STATIC_DIR, os.path.join(out_root, "static"))

    # Setup Jinja2 Environment
    env = Environment(loader=FileSystemLoader(TEMPLATES_DIR))
    env.globals["blog_path"] = f"/{BLOG_DIR}"
    asset_query = {}
    for name in ("global.css", "trail.css", "trail.js"):
        path = os.path.join(out_root, "static", name)
        if os.path.isfile(path):
            with open(path, "rb") as asset:
                asset_query[name] = "?v=" + sha256(asset.read()).hexdigest()[:12]
    env.globals["asset_query"] = asset_query
    post_template = env.get_template("post.html")
    home_template = env.get_template("home.html")
    listing_template = env.get_template("listing.html")

    print("Generating pages...")

    not_found = env.get_template("404.html")
    with open(os.path.join(DIST_DIR, "404.html"), "w", encoding="utf-8") as f:
        f.write(not_found.render(title="404 · Off the map"))

    # Cloudflare Pages handles HTTP redirects; plain static servers use the HTML fallback.
    redirect_template = env.get_template("redirect.html")
    with open(os.path.join(DIST_DIR, "_redirects"), "w", encoding="utf-8") as rules:
        for source, (target, status) in redirects.items():
            rules.write(f"{source} {target} {status}\n{source}/ {target} {status}\n")
            out_dir = os.path.join(DIST_DIR, source.lstrip("/"))
            os.makedirs(out_dir, exist_ok=True)
            with open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8") as f:
                f.write(redirect_template.render(target=target, base_url=PRODUCTION_URL))

    # 1. Generate Individual Posts
    for post in posts:
        html_out = post_template.render(
            post=post,
            section=post["collection"],
            title=post["meta"].get("title", "Untitled"),
            canonical_url=f"{PRODUCTION_URL}{post['url_path']}",
            permalink_url=f"{PRODUCTION_URL}{post['permalink']}",
        )
        out_dir = os.path.join(out_root, post["slug"])
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8") as f:
            f.write(html_out)

    # 2. Extract Tags & Generate Search Index
    tags_map = {}
    search_index = []
    for p in posts:
        for tag in p["meta"]["tags"]:
            tags_map.setdefault(tag, []).append(p)
        search_index.append(
            {
                "title": p["meta"].get("title", ""),
                "url": p["url_path"],
                "type": p["meta"].get("page-type", ""),
                "tags": p["meta"]["tags"],
                "date": p["meta"]["original_date"],
                "content": p["search_text"][:2000],
            }
        )

    with open(os.path.join(out_root, "search-index.json"), "w", encoding="utf-8") as f:
        json.dump(search_index, f)

    # 3. Generate Homepage with In-Situ Search
    unique_tags = sorted(list(tags_map.keys()))
    with open(os.path.join(out_root, "index.html"), "w", encoding="utf-8") as f:
        f.write(
            home_template.render(
                title="Blog",
                section="blog",
                unique_tags=unique_tags,
                posts=posts,
                canonical_url=f"{PRODUCTION_URL}/{BLOG_DIR}/",
            )
        )

    # 4. Generate collection listings
    sitemap_paths = ["/", f"/{BLOG_DIR}/"]
    for section, title in [("articles", "Articles"), ("tils", "Today I Learned")]:
        section_path = f"/{BLOG_DIR}/{section}/"
        sitemap_paths.append(section_path)
        html = listing_template.render(
            title=title,
            section=section,
            posts=[p for p in posts if p["collection"] == section],
            canonical_url=f"{PRODUCTION_URL}{section_path}",
        )
        out_path = os.path.join(out_root, section, "index.html")
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(html)

    # 5. Generate RSS Feed
    rss_template = env.get_template("feed.xml")

    rss_content = rss_template.render(posts=posts, base_url=PRODUCTION_URL)
    with open(os.path.join(DIST_DIR, "feed.xml"), "w", encoding="utf-8") as f:
        f.write(rss_content)

    # 6. Generate Root Homepage (Under Construction)
    root_template = env.get_template("root_index.html")
    with open(os.path.join(DIST_DIR, "index.html"), "w", encoding="utf-8") as f:
        f.write(root_template.render(posts=posts[:3], canonical_url=f"{PRODUCTION_URL}/"))

    sitemap_paths.extend(post["url_path"] for post in posts)
    sitemap = env.get_template("sitemap.xml")
    with open(os.path.join(DIST_DIR, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write(sitemap.render(base_url=PRODUCTION_URL, paths=sitemap_paths) + "\n")

    robots = env.get_template("robots.txt")
    with open(os.path.join(DIST_DIR, "robots.txt"), "w", encoding="utf-8") as f:
        f.write(robots.render(base_url=PRODUCTION_URL) + "\n")

    well_known = os.path.join(DIST_DIR, ".well-known")
    os.makedirs(well_known, exist_ok=True)
    security = env.get_template("security.txt")
    with open(os.path.join(well_known, "security.txt"), "w", encoding="utf-8") as f:
        f.write(security.render(base_url=PRODUCTION_URL) + "\n")

    print(f"Success! {len(posts)} posts built in /{DIST_DIR}")

    print(f"Success! {len(posts)} posts built in /{out_root}")


if __name__ == "__main__":
    build_site()
