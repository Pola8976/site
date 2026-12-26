---
title: "Versioning CSS with Content Hashes"
page-type: blog-article
original-path: /blog/articles/new-footer-old-css/
tags: [css, http, caching, cloudflare]
revisions:
  - date: "2026-12-25"
    number: "1.0"
---

When I change the CSS on this site, you should get the new styles the next
time you visit. When I don't, your browser should be able to reuse the copy
it already has.

So I now version the stylesheet at build time. **The URL changes only when
the CSS changes.**

## New footer, old CSS

When I added a footer to this site, it sat at the bottom of the window
locally. On the live site, it was glued to the last line of text.

The footer looked fine in a fresh browser. I'd seen this pattern before,
so I suspected cached CSS. Sure enough, a hard refresh (`Ctrl+F5`) in my
original tab put the footer back at the bottom.

Here's what Cloudflare sent back for the homepage (`/`):

```http
Cache-Control: public, max-age=0, must-revalidate
```

And for `/blog/static/global.css`:

```http
Cache-Control: public, max-age=14400, must-revalidate
```

`must-revalidate` only kicks in once the cached response is stale. The HTML
went stale immediately, but the browser could reuse the CSS for four hours.
So it could pick up my brand-new `<footer>` and style it with a stylesheet
written before the footer existed.

To check, I loaded the new homepage with `global.css` from the previous
commit. The gap between the last paragraph and the footer dropped from
about 240 pixels to **zero** in the same window.

I could wait for the cached CSS to expire or hit `Ctrl+F5`. But why should
you have to do either? I'm the one who changed the stylesheet.

## Let the build do the work

The build script takes the first 12 hex characters of the stylesheet's
SHA-256 hash and uses them as the version in every page's stylesheet URL:

```html
<link rel="stylesheet" href="/blog/static/global.css?v=2b50a8f62727">
```

While writing this post, I widened the text column from `40rem` to `47rem`.
That changed the version from `203ccce3f5ba` to `2b50a8f62727`. Even if
you'd visited a minute earlier, your browser would see a new URL and fetch
the wider layout on your next visit.

If I fix a typo in this paragraph, the hash stays the same. You get the
corrected text without having to download the same CSS again.
