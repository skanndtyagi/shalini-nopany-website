#!/usr/bin/env python3
"""Static site generator for the new shalininopany.com.

Reads content/*.json + content/about.md, reads processed images from
images/processed/<slug>/, and writes a fully static site (HTML + copied
assets/images) into site/. No client-side framework, no build tool needed
to view or host the output — open site/index.html or serve the folder.
"""
import datetime
import json
import re
import shutil
from pathlib import Path

ROOT = Path("/Users/skanndtyagi/Library/Mobile Documents/com~apple~CloudDocs/01-projects/claude-cowork/mould-innovation/shalini-nopany-website")
CONTENT = ROOT / "content"
IMAGES_WEB = ROOT / "images" / "web"
OUT = ROOT / "site"

NAV = [
    ("index.html", "Home"),
    ("portfolio.html", "Portfolio"),
    ("about.html", "About"),
    ("exhibitions.html", "Exhibitions"),
    ("recognition.html", "Recognition"),
    ("contact.html", "Contact"),
]

SITE_TITLE = "Shalini Nopany"
SITE_TAGLINE = "Photographer — Kolkata, India"
SITE_URL = "https://www.shalininopany.com"
DEFAULT_OG_IMAGE = "/assets/images/portfolio/anglo-indian-christians/shalini-nopany-anglo-indian-christians-01-full.webp"


def esc(s):
    return (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def load_manifest():
    m = json.loads((CONTENT / "portfolio-manifest.json").read_text())
    id_to_index = {}
    for slug, data in m.items():
        for item in data["images"]:
            media_id = item["wix_original_url"].rsplit("/", 1)[-1]
            id_to_index[(slug, media_id)] = item["index"]
    covers = {
        "anglo-indian-christians": "96f8bb_cf8b2a528524496b9c5a3755a0ca7b13~mv2.jpg",
        "old-kolkata": "96f8bb_6bed15048e7948c8b50c7d12b0204c37~mv2.jpg",
        "moments": "96f8bb_5bbfc236b71c42e58f4207151ad90a5f~mv2.jpg",
        "gaia": "96f8bb_581dd643a6ed415c84035260efca38c9~mv2.jpg",
        "emotions": "96f8bb_7cf17e4148624a04883a7352e78f3c81~mv2.jpg",
        "rest-in-motion": "96f8bb_f2ff9d323a6145abbeb24ac3a1dfd382~mv2.jpg",
        "park-circus": "96f8bb_cb411ef95d5447e59923925ad5516fd1~mv2.jpg",
    }
    for slug, media_id in covers.items():
        m[slug]["cover_index"] = id_to_index.get((slug, media_id), 1)
    return m


def img_thumb(slug, index):
    return f"/assets/images/portfolio/{slug}/shalini-nopany-{slug}-{index:02d}-thumb.webp"


def img_full(slug, index):
    return f"/assets/images/portfolio/{slug}/shalini-nopany-{slug}-{index:02d}-full.webp"


def layout(active, title, description, body_html, extra_head="", og_image=None):
    nav_items = []
    for href, label in NAV:
        current = ' aria-current="page"' if href == active else ""
        nav_items.append(f'<li><a href="/{href}"{current}>{label}</a></li>')
    canonical = f"{SITE_URL}/{active}" if active != "index.html" else f"{SITE_URL}/"
    og_img_url = SITE_URL + (og_image or DEFAULT_OG_IMAGE)
    year = datetime.date.today().year
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{canonical}">
<link rel="icon" type="image/svg+xml" href="/assets/favicon.svg">
<meta name="theme-color" content="#4b3f2f">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Shalini Nopany">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{og_img_url}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(description)}">
<meta name="twitter:image" content="{og_img_url}">
<link rel="stylesheet" href="/assets/css/style.css">
{extra_head}
</head>
<body>
<a class="skip-link" href="#main-content">Skip to content</a>
<div class="mobile-topbar">
  <a class="wordmark" href="/index.html">Shalini <em>Nopany</em></a>
  <button class="menu-toggle" aria-label="Menu" aria-expanded="false">&#9776;</button>
</div>
<div class="layout">
  <aside class="sidebar">
    <a class="wordmark" href="/index.html">Shalini <em>Nopany</em></a>
    <hr class="wordmark-rule">
    <nav aria-label="Primary"><ul>
      {''.join(nav_items)}
    </ul></nav>
    <div class="sidebar-foot">
      <p>Kolkata, India</p>
      <p><a href="mailto:info@shalininopany.com">info@shalininopany.com</a></p>
      <p class="copyright">&copy; {year} Shalini Nopany. All rights reserved.</p>
    </div>
  </aside>
  <div class="content">
    <div class="content-inner" id="main-content">
{body_html}
    </div>
  </div>
</div>
<div class="cookie-banner" id="cookie-banner" hidden>
  <p>This site uses a small amount of local storage to remember this preference, and may use basic, privacy-respecting analytics to understand site traffic. No data is sold or shared with third parties.</p>
  <button type="button" id="cookie-accept">Got it</button>
</div>
<script src="/assets/js/site.js"></script>
</body>
</html>
"""


def tile(href, img_src, label):
    return f"""<a class="tile" href="{href}">
      <img src="{img_src}" alt="{esc(label)}" loading="lazy">
      <span class="tile-overlay"><span class="tile-label">{esc(label)}</span></span>
    </a>"""


def build_home(manifest):
    picks = []
    order = ["anglo-indian-christians", "gaia", "rest-in-motion", "emotions", "old-kolkata", "moments", "park-circus"]
    extra_second = {"emotions": 15, "moments": 10, "gaia": 8}
    for slug in order:
        data = manifest[slug]
        picks.append((slug, data["cover_index"], data["title"]))
        if slug in extra_second:
            picks.append((slug, extra_second[slug], data["title"]))

    tiles = "\n    ".join(
        tile(f"/portfolio/{slug}.html", img_thumb(slug, idx), label) for slug, idx, label in picks
    )
    body = f"""      <p class="tagline">Street and documentary photography by Shalini Nopany — Kolkata, New York, Cannes, Hong Kong.</p>
      <div class="grid">
    {tiles}
      </div>
"""
    return layout("index.html", "Shalini Nopany | Photographer", "Street and documentary photography by Shalini Nopany, based in Kolkata, India.", body)


def build_portfolio_hub(manifest):
    order = ["anglo-indian-christians", "old-kolkata", "moments", "park-circus", "rest-in-motion", "gaia", "emotions"]
    tiles = "\n    ".join(
        tile(f"/portfolio/{slug}.html", img_thumb(slug, manifest[slug]["cover_index"]), manifest[slug]["title"])
        for slug in order
    )
    body = f"""      <div class="page-head"><h1>Portfolio</h1><p class="dek">Seven bodies of work.</p></div>
      <div class="cat-grid">
    {tiles}
      </div>
"""
    return layout("portfolio.html", "Portfolio | Shalini Nopany", "Seven bodies of work by photographer Shalini Nopany.", body)


def build_category(slug, data):
    images = data["images"]
    thumbs = []
    triggers = []
    for item in images:
        idx = item["index"]
        thumb_src = img_thumb(slug, idx)
        full_src = img_full(slug, idx)
        real_title = (item.get("title") or "").strip()
        cap = real_title if real_title else f"{data['title']}, plate {idx:02d} of {data['count']}"
        thumbs.append(f"""<button type="button" data-lightbox-index="{idx-1}" data-full="{full_src}" data-thumb="{thumb_src}" data-caption="{esc(cap)}">
          <img src="{thumb_src}" alt="{esc(cap)}" loading="lazy">
        </button>""")

    details_html = "".join(
        f'<div><span class="label">{esc(d["label"])}</span>{esc(d["text"])}</div>' for d in data.get("details", [])
    )

    body = f"""      <div class="cat-intro">
        <div class="page-head"><h1>{esc(data['title'])}</h1></div>
        <div class="meta">{details_html}</div>
        <p>{esc(data['description'])}</p>
      </div>
      <div class="thumb-grid">
        {''.join(thumbs)}
      </div>

      <div class="lightbox">
        <button class="lightbox-close" aria-label="Close">&times;</button>
        <div class="lightbox-stage">
          <button class="lightbox-arrow prev" aria-label="Previous">&#8249;</button>
          <img src="" alt="">
          <button class="lightbox-arrow next" aria-label="Next">&#8250;</button>
        </div>
        <div class="lightbox-caption"></div>
        <div class="filmstrip"></div>
      </div>
"""
    return layout("portfolio.html", f"{data['title']} | Shalini Nopany", data["description"][:160], body, og_image=img_full(slug, data["cover_index"]))


def parse_about_md():
    text = (CONTENT / "about.md").read_text()
    sections = {}
    current = None
    buf = []
    for line in text.splitlines():
        if line.startswith("## "):
            if current:
                sections[current] = "\n".join(buf).strip()
            current = line[3:].strip()
            buf = []
        elif line.startswith("# "):
            continue
        else:
            buf.append(line)
    if current:
        sections[current] = "\n".join(buf).strip()
    bio = text.split("\n## ")[0].split("\n", 1)[1].strip()
    return bio, sections


def md_paragraphs(text, lede=False):
    paras = [p.strip() for p in text.split("\n\n") if p.strip() and not p.strip().startswith(">")]
    out = []
    for i, p in enumerate(paras):
        cls = ' class="lede"' if (lede and i == 0) else ""
        out.append(f"<p{cls}>{esc(p)}</p>")
    return "\n        ".join(out)


def build_about(manifest):
    bio, sections = parse_about_md()
    artist_statement = sections.get("Artist's Statement", "")
    nanny_section = sections.get("On the Anglo Indian Christians series", "")
    quote_match = re.search(r'"([^"]+)"', nanny_section)
    quote = quote_match.group(1) if quote_match else ""

    body = f"""      <div class="page-head"><h1>About</h1></div>
      <figure class="about-portrait">
        <img src="/assets/images/about/shalini-nopany-portrait-thumb.webp" alt="Portrait of Shalini Nopany">
        <figcaption>Shalini Nopany</figcaption>
      </figure>
      <div class="prose">
        {md_paragraphs(bio, lede=True)}
      </div>

      <blockquote class="pullquote">
        {esc(quote)}
        <cite>Shalini Nopany, on the Anglo Indian Christians series</cite>
      </blockquote>

      <div class="prose">
        <h2>Artist's Statement</h2>
        {md_paragraphs(artist_statement)}
      </div>
"""
    return layout("about.html", "About | Shalini Nopany", "Biography and artist's statement.", body, og_image="/assets/images/about/shalini-nopany-portrait-full.webp")


def build_exhibitions():
    data = json.loads((CONTENT / "exhibitions.json").read_text())
    rows = []
    triggers = []
    for idx, e in enumerate(data["exhibitions"]):
        upcoming = '<span class="tag-upcoming">Upcoming</span>' if e["date"] >= "2026-01" else ""
        images = e.get("images", [])
        # Only shows with a surviving installation photo get a clickable title;
        # the rest stay plain text (see _images_note in exhibitions.json).
        if images:
            title_html = f'<button type="button" class="exh-title-btn" data-lightbox-index="{idx}">{esc(e["title"])}</button>'
        else:
            title_html = esc(e["title"])
        for img in images:
            triggers.append(
                f'<button type="button" data-lightbox-index="{idx}"'
                f' data-thumb="{img.replace("-full.webp", "-thumb.webp")}"'
                f' data-full="{img}" data-caption="{esc(e["title"])}"></button>'
            )
        rows.append(f"""<li class="exh-row">
          <span class="exh-date">{esc(e['display_date'])}</span>
          <div>
            <div class="exh-title">{title_html}{upcoming}</div>
            <div class="exh-venue">{esc(e['venue'])}</div>
            <div class="exh-desc">{esc(e['description'])}</div>
          </div>
        </li>""")
    body = f"""      <div class="page-head"><h1>Exhibitions</h1><p class="dek">2016 &ndash; 2021, including Cannes, New York, London, Miami, and Hong Kong.</p></div>
      <ul class="exh-list">
        {''.join(rows)}
      </ul>
      <!-- Lightbox triggers: all 24 images from all 10 exhibitions. Navigation across exhibitions is possible (filmstrip is page-wide, not per-exhibition). -->
      <div id="exhibitions-lightbox-triggers" hidden>{''.join(triggers)}</div>

      <div class="lightbox">
        <button class="lightbox-close" aria-label="Close">&times;</button>
        <div class="lightbox-stage">
          <button class="lightbox-arrow prev" aria-label="Previous">&#8249;</button>
          <img src="" alt="">
          <button class="lightbox-arrow next" aria-label="Next">&#8250;</button>
        </div>
        <div class="lightbox-caption"></div>
        <div class="filmstrip"></div>
      </div>
"""
    return layout("exhibitions.html", "Exhibitions | Shalini Nopany", "Exhibition history: 2016 to 2021, including Cannes, New York, London, Miami and Hong Kong.", body)


def build_recognition():
    data = json.loads((CONTENT / "recognition.json").read_text())

    def block(title, items, render):
        lis = "".join(render(x) for x in items)
        return f'<div class="rec-block"><h2>{esc(title)}</h2><ul>{lis}</ul></div>'

    def media_item(m):
        # live_slug is already a stable, URL-safe id ("media/arthive-article") --
        # reuse its last segment rather than slugifying the title, which contains quotes.
        media_id = m["live_slug"].rsplit("/", 1)[-1]
        # Empty link means "no public URL known yet" (see _media_note in recognition.json).
        # Keep it empty rather than "#" so the modal script can hide the anchor.
        link = m.get("link") or ""
        return (
            f'<li><button type="button" class="media-trigger"'
            f' data-media-id="{esc(media_id)}" data-media-link="{esc(link)}">'
            f"<b>{esc(m['outlet'])}</b> &mdash; {esc(m['title'])}<br>{esc(m['description'])}"
            f"</button></li>"
        )

    awards_html = block("Awards", data["awards"], lambda a: f"<li><b>{esc(a['title'])}</b><br>{esc(a['description'])}</li>")
    comp_html = block("Competitions", data["competitions"], lambda c: f"<li><b>{esc(c['title'])}</b><br>{esc(c['description'])}</li>")
    media_html = block("Media", data["media"], media_item)
    coll_html = block("In Collections", data["in_collections"], lambda c: f"<li>{esc(c)}</li>")

    media_modal_html = """      <div id="media-modal" class="media-modal" role="dialog" aria-modal="true" aria-labelledby="media-modal-title" hidden>
        <div class="media-modal-content">
          <button class="media-modal-close" type="button" aria-label="Close">&times;</button>
          <h2 id="media-modal-title" class="media-modal-title"></h2>
          <div id="media-modal-body" class="media-modal-body"></div>
          <a id="media-modal-link" class="media-modal-link" href="#" target="_blank" rel="noopener noreferrer">Read full article &rarr;</a>
        </div>
      </div>
"""

    body = f"""      <div class="page-head"><h1>Recognition</h1></div>
      {awards_html}
      {comp_html}
      {media_html}
      {coll_html}
{media_modal_html}"""
    return layout("recognition.html", "Recognition | Shalini Nopany", "Awards, competitions, media, and collections.", body)


def build_404():
    body = """      <div class="page-head"><h1>Page not found</h1><p class="dek">The page you're looking for doesn't exist.</p></div>
      <p><a href="/index.html" style="color:var(--accent-dark); font-family:var(--serif); font-size:1.1rem;">Back to home &rarr;</a></p>
"""
    return layout("", "Page Not Found | Shalini Nopany", "Page not found.", body)


def build_contact():
    body = """      <div class="page-head"><h1>Contact</h1></div>
      <div class="contact-card">
        <div class="label">Email</div>
        <a class="email" href="mailto:info@shalininopany.com">info@shalininopany.com</a>
      </div>
"""
    return layout("contact.html", "Contact | Shalini Nopany", "Contact Shalini Nopany.", body)


def main():
    gitignore_content = None
    if (OUT / ".gitignore").exists():
        gitignore_content = (OUT / ".gitignore").read_text()
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "assets" / "css").mkdir(parents=True)
    (OUT / "assets" / "js").mkdir(parents=True)
    (OUT / "portfolio").mkdir(parents=True)
    shutil.copy(ROOT / "assets" / "css" / "style.css", OUT / "assets" / "css" / "style.css")
    shutil.copy(ROOT / "assets" / "js" / "site.js", OUT / "assets" / "js" / "site.js")
    shutil.copy(ROOT / "assets" / "favicon.svg", OUT / "assets" / "favicon.svg")

    manifest = load_manifest()

    for slug in manifest:
        src_dir = IMAGES_WEB / slug
        dst_dir = OUT / "assets" / "images" / "portfolio" / slug
        shutil.copytree(src_dir, dst_dir)

    shutil.copytree(IMAGES_WEB / "about", OUT / "assets" / "images" / "about")
    shutil.copytree(IMAGES_WEB / "exhibitions", OUT / "assets" / "images" / "exhibitions")

    (OUT / "index.html").write_text(build_home(manifest))
    (OUT / "portfolio.html").write_text(build_portfolio_hub(manifest))
    (OUT / "about.html").write_text(build_about(manifest))
    (OUT / "exhibitions.html").write_text(build_exhibitions())
    (OUT / "recognition.html").write_text(build_recognition())
    (OUT / "contact.html").write_text(build_contact())
    (OUT / "404.html").write_text(build_404())

    for slug, data in manifest.items():
        (OUT / "portfolio" / f"{slug}.html").write_text(build_category(slug, data))

    all_pages = [href for href, _ in NAV] + [f"portfolio/{slug}.html" for slug in manifest]
    urls = "\n".join(
        f"  <url><loc>{SITE_URL}/{p}</loc></url>" for p in all_pages
    )
    (OUT / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}\n</urlset>\n'
    )
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n")

    if gitignore_content is not None:
        (OUT / ".gitignore").write_text(gitignore_content)

    print("Built site at", OUT)
    for p in sorted(OUT.rglob("*.html")):
        print(" ", p.relative_to(OUT))


if __name__ == "__main__":
    main()
