import os
import re
import json
import shutil
from html.parser import HTMLParser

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
                    print(f"Warning: Failed to parse JSON for {name}")
                    self.meta[name] = None
            elif name == "tags":
                self.meta[name] = [t.strip() for t in content.split(",") if t.strip()]
            else:
                self.meta[name] = content

def extract_body(html_string):
    """Safely extracts the content inside <body> tags, or strips the <head>."""
    match = re.search(r"<body[^>]*>(.*?)</body>", html_string, re.IGNORECASE | re.DOTALL)
    if match:
        return match.group(1).strip()
    
    # Fallback: if no <body> tag, strip the <head> block and return the rest
    head_match = re.search(r"<head[^>]*>.*?</head>", html_string, re.IGNORECASE | re.DOTALL)
    if head_match:
        return html_string.replace(head_match.group(0), "").strip()
    
    return html_string.strip()

def parse_file(filepath, collection_name):
    with open(filepath, "r", encoding="utf-8") as f:
        raw_html = f.read()

    parser = PostMetaParser()
    parser.feed(raw_html)
    meta = parser.meta

    # Calculate dates from the JSON revisions array
    revisions = meta.get("revisions", [])
    if revisions and isinstance(revisions, list) and len(revisions) > 0:
        meta["last_updated"] = revisions[0].get("date", "1970-01-01")
        meta["original_date"] = revisions[-1].get("date", "1970-01-01")
    else:
        meta["last_updated"] = "1970-01-01"
        meta["original_date"] = "1970-01-01"
        meta["revisions"] = []

    if "tags" not in meta:
        meta["tags"] = []
    
    # Determine the URL slug
    filename = os.path.basename(filepath)
    name_without_ext = os.path.splitext(filename)[0]
    slug = re.sub(r"^\d+-", "", name_without_ext) # Strip numeric sequence prefix
    
    body_content = extract_body(raw_html)
    
    # Enforce CSS isolation canvas
    if not body_content.startswith('<article id="post-canvas">'):
        body_content = f'<article id="post-canvas">\n{body_content}\n</article>'
        
    return {
        "meta": meta,
        "slug": slug,
        "collection": collection_name,
        "url_path": f"/{collection_name}/{slug}/",
        "body_content": body_content
    }

def generate_listing(base_template, title, output_rel_path, post_list):
    """Generates an index page (homepage, /articles/, or tag pages)."""
    list_html = '<ul class="post-list">'
    for p in post_list:
        date = p["meta"]["original_date"]
        post_title = p["meta"].get("title", p["slug"])
        list_html += f'<li><time>{date}</time> - <a href="{p["url_path"]}">{post_title}</a></li>'
    list_html += "</ul>"
    
    html_out = base_template.replace("{{ title }}", title)
    html_out = html_out.replace("{{ content }}", f"<h1>{title}</h1>\n{list_html}")
    
    out_path = os.path.join(DIST_DIR, output_rel_path)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html_out)

def build_site():
    print("Cleaning dist/...")
    if os.path.exists(DIST_DIR):
        shutil.rmtree(DIST_DIR)
    os.makedirs(DIST_DIR)
    
    if os.path.exists(STATIC_DIR):
        shutil.copytree(STATIC_DIR, os.path.join(DIST_DIR, "static"))
        
    print("Parsing content...")
    posts = []
    for collection in ["articles", "tils"]:
        col_dir = os.path.join(CONTENT_DIR, collection)
        os.makedirs(col_dir, exist_ok=True) # Ensure dirs exist
        for filename in os.listdir(col_dir):
            if filename.endswith(".html"):
                post = parse_file(os.path.join(col_dir, filename), collection)
                posts.append(post)
                
    # Sort posts by original publish date descending
    posts.sort(key=lambda x: x["meta"]["original_date"], reverse=True)
    
    # Load base template
    base_template_path = os.path.join(TEMPLATES_DIR, "base.html")
    with open(base_template_path, "r", encoding="utf-8") as f:
        base_template = f.read()

    print("Generating pages...")
    # Generate individual post pages
    for post in posts:
        # Build the dynamic UI header for the post using its metadata
        tags_html = " ".join([f'<a href="/tags/{t}/" class="tag">#{t}</a>' for t in post["meta"]["tags"]])
        header_html = f"""
        <header class="post-header">
            <h1>{post['meta'].get('title', 'Untitled')}</h1>
            <div class="metadata">
                <span>Published: {post['meta']['original_date']}</span> | 
                <span>Rev: {post['meta'].get('revision', '1.0')}</span>
            </div>
            <div class="tags">{tags_html}</div>
        </header>
        """
        
        # Inject content into the base template
        html_out = base_template.replace("{{ title }}", post["meta"].get("title", "Untitled"))
        html_out = html_out.replace("{{ content }}", header_html + "\n" + post["body_content"])
        
        out_dir = os.path.join(DIST_DIR, post["collection"], post["slug"])
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8") as f:
            f.write(html_out)
            
    # Generate index pages
    generate_listing(base_template, "Latest Posts", "index.html", posts)
    generate_listing(base_template, "Articles", "articles/index.html", [p for p in posts if p["collection"] == "articles"])
    generate_listing(base_template, "Today I Learned", "tils/index.html", [p for p in posts if p["collection"] == "tils"])
    
    # Generate Tag pages
    tags_map = {}
    for p in posts:
        for tag in p["meta"]["tags"]:
            tags_map.setdefault(tag, []).append(p)
            
    for tag, tag_posts in tags_map.items():
        generate_listing(base_template, f"Tag: {tag}", f"tags/{tag}/index.html", tag_posts)
        
    print(f"Success! {len(posts)} posts built in /{DIST_DIR}")

if __name__ == "__main__":
    build_site()
