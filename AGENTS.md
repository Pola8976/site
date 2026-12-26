# Working on this site

## Build and check

- Work from the repository root. Run `uv run --frozen build.py` after changing
  the generator, templates, styles or content. It replaces `dist/`; never edit
  or commit that directory.
- Serve `dist/`, not `dist/blog/`, with
  `uv run --frozen python -m http.server 8000 --bind 127.0.0.1 --directory dist`.
  Rebuild and refresh after changes. There is no separate test suite.
- Check the pages your change affects. For shared layouts, inspect `/`, `/blog/`,
  both collection listings and a post at phone and desktop widths. Check both
  themes, keyboard focus and long code blocks.
- For search changes, try a query and multiple tags, then reload the filtered
  URL. For generator changes, check the post URLs, `/feed.xml` and
  `/blog/search-index.json` as well as the rendered HTML.

## Conventions

- `build.py` is the entry point. Keep page markup in Jinja templates and
  shared assets in `static/`. Use `blog_path` in templates for blog links.
- Keep dependency declarations in `pyproject.toml`. When changing dependencies,
  update `uv.lock` with `uv lock` and regenerate `requirements.txt` with
  `uv pip compile pyproject.toml -o requirements.txt`. Preserve the configured
  seven-day publication delay.
- Follow the HTML and Markdown examples in `README.md`. Everything directly in
  `content/` ending in `.html` or `.md` is published. Keep experiments elsewhere.
- Post numbers and slugs are unique across collections. Never change or reuse
  a published number (`/x/4` for `00004-my-post.md`). When renaming a slug,
  keep old paths in `aliases` and leave any `original-path` intact.
- Preserve published URLs and the first revision date. Do not duplicate the
  title in the body. Escape metadata in templates, especially in HTML attributes;
  only the authored post body is meant to render as HTML.
- Keep search in `templates/home.html` and the shared list in
  `templates/post_list.html`. `templates/search.html` is not used by the build.
- Paper defaults to light even when the OS prefers dark. Keep the theme switch
  opt-in, usable without storage and respectful of reduced motion. Use the
  existing CSS variables for both palettes. Scope post-specific styles to their
  component so they do not change the rest of the site.
- Preserve the author's wording. Do not invent a bio or infer a tagline from
  the subjects of published posts.
