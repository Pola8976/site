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
STATIC_DIR = "static"
TEMPLATES_DIR = "templates"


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

    # ... (The rest of your parse_file function remains exactly the same) ...
    revisions = meta.get("revisions", [])
    if revisions and isinstance(revisions, list) and len(revisions) > 0:
        meta["original_date"] = revisions[-1].get("date", "1970-01-01")
    else:
        meta["original_date"] = "1970-01-01"

    if "tags" not in meta:
        meta["tags"] = []

    page_type = meta.get("page-type", "blog-article")
    collection_name = "articles" if page_type == "blog-article" else "tils"

    filename = os.path.basename(filepath)
    name_without_ext = os.path.splitext(filename)[0]
    slug = re.sub(r"^\d+-", "", name_without_ext)

    if not body_content.startswith('<article id="post-canvas">'):
        body_content = f'<article id="post-canvas">\n{body_content}\n</article>'

    return {
        "meta": meta,
        "slug": slug,
        "collection": collection_name,
        "url_path": f"/{collection_name}/{slug}/",
        "body_content": body_content,
        "search_text": re.sub(r"<[^>]+>", " ", body_content).replace("\n", " "),
    }


def build_site():
    print("Cleaning dist/...")
    if os.path.exists(DIST_DIR):
        shutil.rmtree(DIST_DIR)
    os.makedirs(DIST_DIR)

    if os.path.exists(STATIC_DIR):
        shutil.copytree(STATIC_DIR, os.path.join(DIST_DIR, "static"))

    print("Parsing content...")
    posts = []
    if os.path.exists(CONTENT_DIR):
        for filename in os.listdir(CONTENT_DIR):
            if filename.endswith(".html") or filename.endswith(".md"):
                posts.append(parse_file(os.path.join(CONTENT_DIR, filename)))

    posts.sort(key=lambda x: x["meta"]["original_date"], reverse=True)

    # Setup Jinja2 Environment
    env = Environment(loader=FileSystemLoader(TEMPLATES_DIR))
    base_template = env.get_template("base.html")
    home_template = env.get_template("home.html")
    listing_template = env.get_template("listing.html")

    print("Generating pages...")

    # 1. Generate Individual Posts
    for post in posts:
        tags_html = " ".join(
            [f'<a href="/?tag={t}" class="tag">#{t}</a>' for t in post["meta"]["tags"]]
        )
        header_html = f"""
        <header class="post-header">
            <h1>{post["meta"].get("title", "Untitled")}</h1>
            <div class="metadata">
                <span>Published: {post["meta"]["original_date"]}</span> | 
                <span>Rev: {post["meta"].get("revision", "1.0")}</span>
            </div>
            <div class="tags">{tags_html}</div>
        </header>
        """
        html_out = base_template.render(
            title=post["meta"].get("title", "Untitled"),
            content=header_html + "\n" + post["body_content"],
        )
        out_dir = os.path.join(DIST_DIR, post["collection"], post["slug"])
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

    with open(os.path.join(DIST_DIR, "search-index.json"), "w", encoding="utf-8") as f:
        json.dump(search_index, f)

    # 3. Generate Homepage with In-Situ Search
    unique_tags = sorted(list(tags_map.keys()))
    home_content = home_template.render(unique_tags=unique_tags, posts=posts)
    with open(os.path.join(DIST_DIR, "index.html"), "w", encoding="utf-8") as f:
        f.write(base_template.render(title="Home", content=home_content))

    # 4. Generate Sub-collection Listings (Articles, TILs, Tags)
    def write_listing(title, path, post_list):
        content = listing_template.render(title=title, posts=post_list)
        html = base_template.render(title=title, content=content)
        out_path = os.path.join(DIST_DIR, path)
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(html)

    write_listing(
        "Articles",
        "articles/index.html",
        [p for p in posts if p["collection"] == "articles"],
    )
    write_listing(
        "Today I Learned",
        "tils/index.html",
        [p for p in posts if p["collection"] == "tils"],
    )
    for tag, tag_posts in tags_map.items():
        write_listing(f"Tag: {tag}", f"tags/{tag}/index.html", tag_posts)

    print(f"Success! {len(posts)} posts built in /{DIST_DIR}")


if __name__ == "__main__":
    build_site()
