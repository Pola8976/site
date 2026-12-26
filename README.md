# amitdivekar.com

The source for [amitdivekar.com](https://amitdivekar.com/). `build.py` turns HTML
and Markdown posts into a static site with Jinja templates. The published site
needs no Python server or database.

## Build and preview

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and run
these commands from the repository root:

```sh
uv run --frozen build.py
uv run --frozen python -m http.server 8000 --bind 127.0.0.1 --directory dist
```

Open [the homepage](http://127.0.0.1:8000/) or [the blog](http://127.0.0.1:8000/blog/).
The project uses Python 3.14 and requires uv 0.11.21 or newer. On the first run,
uv sets up the environment using `uv.lock`.

Leave the server running and rerun the build in a second terminal after edits.
Refresh the browser to see changes. **Each build deletes and recreates `dist/`**,
so edit the sources, never the generated pages.

Preview the [404 page](http://127.0.0.1:8000/404.html) directly. Cloudflare
Pages serves the top-level `404.html` for missing URLs, while Python's local
server uses its own error page.

## Write a post

Add an `.html` or `.md` file directly under `content/`. Every such file is
published. For example, `00004-my-post.md` gives you two addresses:

- `/x/4` is the permanent link. Use it for cross-references. Clicking the
  number beside the post date copies the full public URL.
- `/blog/my-post/` is the readable URL used in listings, search and the sitemap.

Take the next positive number across all posts. Pad it with zeroes for sorting,
but never change or reuse it. The rest of the filename must be unique across
collections and use lowercase letters, digits and hyphens. `articles`, `tils`
and `static` are reserved.

### Markdown

Start the file with YAML frontmatter. Quote dates so the YAML parser keeps
them as strings. Fenced code blocks are supported.

```markdown
---
title: "An example note"
page-type: blog-til
tags: [git, workflow]
revisions:
  - date: "2026-07-22"
    number: "1.0"
---

The first paragraph goes here.
```

### HTML

Put metadata in a `<head>` block, followed by the post body. `revisions`
contains JSON; use single quotes around the attribute and double quotes
inside the JSON.

```html
<head>
    <meta name="title" content="An example article">
    <meta name="page-type" content="blog-article">
    <meta name="tags" content="git, workflow">
    <meta name="revisions" content='[{"date":"2026-07-22","number":"1.0"}]'>
</head>

<p>The first paragraph goes here.</p>
```

For both formats:

- `blog-article` and `blog-til` select the Articles and Today I Learned
  listings. Changing a post's collection does not change either address.
- The template renders the title. Start the body with prose and use `##` or
  `<h2>` for sections. A colon followed by a space separates the title and
  subtitle on the post page.
- Append revisions in chronological order. The first date determines the
  publication date and sort order. The last `number` is the displayed revision.
- Put assets in `static/` and reference them as `/blog/static/filename`.

### Renaming a post

Keep the number and add the old readable path to `aliases` so bookmarks keep
working. Use `aliases: [/blog/my-post/]` in Markdown or
`<meta name="aliases" content="/blog/my-post/">` in HTML. Keep all previous
paths, separated by commas. Leave `original-path` intact on migrated posts:
it preserves the original RSS identifier and redirects the old link. New
posts use their permanent link as the RSS identifier.

The build generates `_redirects` for Cloudflare Pages (302 for short links
whose destination can change, 301 for old paths). Plain static servers use
HTML redirects instead.

## Layout and behaviour

| Source | Purpose |
| --- | --- |
| `build.py` | Parses metadata, sorts posts, renders pages and copies assets |
| `templates/base.html` | Shared page structure, navigation and theme switch |
| `templates/root_index.html` | Homepage with the three most recent posts |
| `templates/home.html`, `listing.html`, `post_list.html` | Blog search and collection lists |
| `templates/post.html` | Post title, date, revision, tags and body |
| `templates/mountains.svg`, `static/global.css`, `static/theme.js` | Paper illustration, styles and theme behaviour |
| `templates/feed.xml` | RSS feed for the latest 20 posts |
| `templates/sitemap.xml` | Homepage, blog, collection listings and all posts |
| `templates/robots.txt` | Crawler rules and the sitemap URL |
| `templates/security.txt` | Security contact at `/.well-known/security.txt` |

Paper starts in light mode. The moon button switches to the night illustration
and dark palette. The browser remembers the choice when local storage is
available. Reduced motion skips the transition.

Blog search filters the rendered posts in the browser. Copy the URL to share
a search, for example [`/blog/?q=worktree&tag=git`](http://127.0.0.1:8000/blog/?q=worktree&tag=git).
The build also writes `/blog/search-index.json`, but the blog page does not
need to fetch it.

## Publish

Serve the **contents of `dist/`** at the domain root, with directory indexes
enabled. The homepage, `/feed.xml`, `/sitemap.xml` and `/robots.txt` sit
alongside `/blog/`, not inside it. Include the hidden `.well-known/` directory
when deploying. Review the security contact and renew `Expires` in
`templates/security.txt` before it lapses.

`PRODUCTION_URL` in `build.py` supplies the origin for canonical links,
the feed, the sitemap, `robots.txt` and `security.txt`.
The build does not deploy anything.