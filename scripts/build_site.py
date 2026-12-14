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

try:
    from PIL import Image
except ImportError:  # width/height attrs are a nicety; build works without Pillow
    Image = None

ROOT = Path(__file__).resolve().parent.parent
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


PERSON_ID = f"{SITE_URL}/#person"
WEBSITE_ID = f"{SITE_URL}/#website"
EMAIL = "info@shalininopany.com"
AI_BOTS = [
    "GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-SearchBot", "Claude-User",
    "anthropic-ai", "PerplexityBot", "Perplexity-User", "Google-Extended", "Applebot-Extended",
    "CCBot", "Meta-ExternalAgent", "Amazonbot", "cohere-ai", "DuckAssistBot", "MistralAI-User",
]

_dims = {}


def dims(src):
    """(w, h) of a /assets/images/... file, or None. Used for width/height attrs (CLS) and og:image size."""
    if src not in _dims:
        rel = src[len("/assets/images/"):]
        if rel.startswith("portfolio/"):
            rel = rel[len("portfolio/"):]
        try:
            with Image.open(IMAGES_WEB / rel) as im:
                _dims[src] = im.size
        except Exception:
            _dims[src] = None
    return _dims[src]


def wh(src):
    d = dims(src)
    return f' width="{d[0]}" height="{d[1]}"' if d else ""


LADDER = (320, 640, 1200)  # keep in sync with scripts/optimize_images.py
LQIP = json.loads((CONTENT / "lqip.json").read_text()) if (CONTENT / "lqip.json").exists() else {}
SERIES_ORDER = ["anglo-indian-christians", "old-kolkata", "moments", "park-circus", "rest-in-motion", "gaia", "emotions"]
# <img sizes> for the grids; breakpoints mirror style.css (2 cols <768, 3 cols <1180, 4 cols after; sidebar eats ~250px)
SIZES_GRID = "(max-width: 767px) 50vw, (max-width: 1179px) 30vw, 22vw"
SIZES_HUB = "(max-width: 767px) 50vw, 30vw"
SIZES_WIDE = "(max-width: 860px) 100vw, 75vw"


def have(src):
    rel = src[len("/assets/images/"):]
    if rel.startswith("portfolio/"):
        rel = rel[len("portfolio/"):]
    return (IMAGES_WEB / rel).exists()


def rungs(slug, idx, ext):
    """[(width, path)] ascending: the ladder rungs that exist, then the full-size file at its native width."""
    base = f"/assets/images/portfolio/{slug}/shalini-nopany-{slug}-{idx:02d}"
    out = [(w, f"{base}-{w}.{ext}") for w in LADDER if have(f"{base}-{w}.{ext}")]
    d = dims(f"{base}-full.webp")
    out.append((d[0] if d else 1800, f"{base}-full.{ext}"))
    return out


def srcset_attr(r):
    return ", ".join(f"{p} {w}w" for w, p in r)


def tload(i):
    """First 2 tiles: eager + fetchpriority high; next 2: eager; the rest lazy."""
    return "high" if i < 2 else "eager" if i < 4 else "lazy"


def picture(slug, idx, alt, sizes, load="lazy", pick=640):
    avif, webp = rungs(slug, idx, "avif"), rungs(slug, idx, "webp")
    _, src = min(webp, key=lambda r: abs(r[0] - pick))
    attrs = {"high": ' loading="eager" fetchpriority="high" decoding="async"',
             "eager": ' loading="eager" decoding="async"',
             "lazy": ' loading="lazy" decoding="async"'}[load]
    return (f'<picture><source type="image/avif" srcset="{srcset_attr(avif)}" sizes="{sizes}">'
            f'<source type="image/webp" srcset="{srcset_attr(webp)}" sizes="{sizes}">'
            f'<img class="pi" src="{src}" alt="{esc(alt)}"{wh(src)}{attrs}></picture>')


def ph_style(slug, idx):
    """Blurred 16px placeholder painted behind the photo until it fades in."""
    uri = LQIP.get(f"{slug}/shalini-nopany-{slug}-{idx:02d}")
    return ' style="background-image:url(\'' + uri + '\')"' if uri else ""


def clean_url(path):
    """/about.html -> /about ; /index.html -> / ; (Vercel cleanUrls serves these)."""
    path = re.sub(r"\.html$", "", path)
    return "/" if path in ("/index", "") else path


def clean_links(html):
    return re.sub(r'href="(/[\w/-]*)\.html"', lambda m: f'href="{clean_url(m.group(1))}"', html)


def jsonld(*nodes):
    return "".join(
        '<script type="application/ld+json">' + json.dumps(n, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + "</script>\n"
        for n in nodes
    )


def breadcrumbs(*trail):
    """trail: (name, path) pairs after Home."""
    items = [("Home", "/")] + list(trail)
    return {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": i, "name": n, "item": SITE_URL + (p if p != "/" else "/")}
            for i, (n, p) in enumerate(items, 1)
        ],
    }


def person_node(full=True):
    if not full:
        return {"@id": PERSON_ID}
    rec = json.loads((CONTENT / "recognition.json").read_text())
    return {
        "@type": "Person",
        "@id": PERSON_ID,
        "name": "Shalini Nopany",
        "url": SITE_URL + "/",
        "jobTitle": "Photographer",
        "description": "Kolkata-based photographer working in black-and-white and color across street, documentary and fine-art portraiture.",
        "image": SITE_URL + "/assets/images/about/shalini-nopany-portrait-full.webp",
        "email": EMAIL,
        "homeLocation": {"@type": "Place", "name": "Kolkata, India"},
        "address": {"@type": "PostalAddress", "addressLocality": "Kolkata", "addressCountry": "IN"},
        "knowsAbout": ["Street photography", "Documentary photography", "Fine-art portraiture",
                       "Black-and-white photography", "Kolkata", "Anglo-Indian community"],
        "alumniOf": [
            {"@type": "CollegeOrUniversity", "name": "Lady Shri Ram College, New Delhi"},
            {"@type": "CollegeOrUniversity", "name": "University of Pittsburgh"},
        ],
        "award": [a["description"] for a in rec["awards"]] + [c["description"] for c in rec["competitions"]],
    }


def website_node():
    return {
        "@type": "WebSite",
        "@id": WEBSITE_ID,
        "url": SITE_URL + "/",
        "name": "Shalini Nopany",
        "description": "Portfolio of Kolkata street and documentary photographer Shalini Nopany.",
        "inLanguage": "en",
        "publisher": {"@id": PERSON_ID},
    }


def first_sentence(text):
    m = re.match(r"(.+?[.!?])(\s|$)", text.strip())
    return m.group(1) if m else text.strip()


def trim(text, n=158):
    if len(text) <= n:
        return text
    return text[: n - 1].rsplit(" ", 1)[0].rstrip(",;:—- ") + "…"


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


FONTS_CSS = ("https://fonts.googleapis.com/css2?family=Piazzolla:ital,opsz,wght@0,8..30,400;0,8..30,500;0,8..30,600;0,8..30,700;1,8..30,400;1,8..30,500"
             "&family=Archivo:ital,wght@0,400;0,500;0,600;1,400&display=swap")


def lightbox_html():
    """Photo viewer shell. site.js fills the three .lightbox-slide panels and the filmstrip."""
    chev = '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="%s"/></svg>'
    return f"""<div class="lightbox" role="dialog" aria-modal="true" aria-label="Photo viewer">
  <div class="lightbox-bg"></div>
  <button class="lightbox-close lb-ui" type="button" aria-label="Close viewer"><svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg></button>
  <div class="lightbox-counter lb-ui" aria-live="polite"></div>
  <div class="lightbox-stage"><div class="lightbox-track"></div></div>
  <button class="lightbox-arrow prev lb-ui" type="button" aria-label="Previous photo">{chev % "M15 5l-7 7 7 7"}</button>
  <button class="lightbox-arrow next lb-ui" type="button" aria-label="Next photo">{chev % "M9 5l7 7-7 7"}</button>
  <div class="lightbox-caption lb-ui"></div>
  <div class="filmstrip lb-ui" role="group" aria-label="Photo thumbnails"></div>
</div>
"""


def site_footer():
    year = datetime.date.today().year
    return f"""      <footer class="site-footer">
        <nav aria-label="Footer"><a href="/portfolio.html">Portfolio</a><a href="/contact.html">Contact</a><a href="mailto:{EMAIL}">{EMAIL}</a></nav>
        <p>&copy; {year} Shalini Nopany. All rights reserved.</p>
      </footer>"""


def layout(active, title, description, body_html, extra_head="", og_image=None, path=None, noindex=False, og_alt=None,
           overlay_html="", body_class=""):
    nav_items = []
    for n, (href, label) in enumerate(NAV):
        current = ' aria-current="page"' if href == active else ""
        nav_items.append(f'<li style="--i:{n}"><a href="/{href}"{current}>{label}</a></li>')
    path = path if path is not None else clean_url("/" + active)
    canonical = SITE_URL + path
    og_src = og_image or DEFAULT_OG_IMAGE
    og_img_url = SITE_URL + og_src
    og_alt = og_alt or "Photograph by Shalini Nopany"
    d = dims(og_src)
    og_size = f'\n<meta property="og:image:width" content="{d[0]}">\n<meta property="og:image:height" content="{d[1]}">' if d else ""
    if noindex:
        robots = '<meta name="robots" content="noindex,follow">'
        canon_tag = ""
    else:
        robots = '<meta name="robots" content="index,follow,max-image-preview:large,max-snippet:-1,max-video-preview:-1">'
        canon_tag = f'<link rel="canonical" href="{canonical}">'
    year = datetime.date.today().year
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
{robots}
{canon_tag}
<meta name="author" content="Shalini Nopany">
<link rel="icon" type="image/svg+xml" href="/assets/favicon.svg">
<meta name="theme-color" content="#4b3f2f">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Shalini Nopany">
<meta property="og:locale" content="en_IN">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{og_img_url}">{og_size}
<meta property="og:image:alt" content="{esc(og_alt)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(description)}">
<meta name="twitter:image" content="{og_img_url}">
<meta name="twitter:image:alt" content="{esc(og_alt)}">
<script>document.documentElement.className+=" js"</script>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="{FONTS_CSS}">
<link rel="stylesheet" href="/assets/css/style.css">
{extra_head}
</head>
<body{f' class="{body_class}"' if body_class else ""}>
<a class="skip-link" href="#main-content">Skip to content</a>
<div class="mobile-topbar">
  <a class="wordmark" href="/index.html">Shalini <em>Nopany</em></a>
  <button class="menu-toggle" type="button" aria-label="Menu" aria-expanded="false" aria-controls="site-menu"><span class="burger" aria-hidden="true"><i></i><i></i><i></i></span></button>
</div>
<div class="scrim" aria-hidden="true"></div>
<div class="layout">
  <aside class="sidebar" id="site-menu">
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
{site_footer()}
    </div>
  </div>
</div>
{overlay_html}<div class="cookie-banner" id="cookie-banner" hidden>
  <p>May use basic, privacy-respecting analytics. Nothing is sold or shared.</p>
  <button type="button" id="cookie-accept">Got it</button>
</div>
<script src="/assets/js/site.js"></script>
</body>
</html>
"""
    return clean_links(page)


def tile(href, slug, idx, label, sizes, load="lazy", sub="", cls="", pick=640):
    sub_html = f'<span class="tile-sub">{esc(sub)}</span>' if sub else ""
    return f"""<a class="tile{cls}" href="{href}"{ph_style(slug, idx)}>
      {picture(slug, idx, f"{label} — photo series by Shalini Nopany", sizes, load, pick)}
      <span class="tile-overlay"><span class="tile-label">{esc(label)}{sub_html}</span></span>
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

    # Albums that appear twice are labelled with their plate number so the repeats read as different photos.
    tiles = "\n    ".join(
        tile(f"/portfolio/{slug}.html", slug, idx, label, SIZES_GRID, tload(i), sub=f"Plate {idx}" if slug in extra_second else "")
        for i, (slug, idx, label) in enumerate(picks)
    )
    body = f"""      <h1 class="tagline">Street and documentary photography by Shalini Nopany — Kolkata, New York, Cannes, Hong Kong.</h1>
      <div class="grid">
    {tiles}
      </div>
"""
    return layout(
        "index.html",
        "Shalini Nopany — Street & Documentary Photographer in Kolkata",
        "Kolkata street and documentary photographer Shalini Nopany. Seven photo series, exhibited in Cannes, New York, London, Miami and Hong Kong.",
        body,
        extra_head=jsonld({"@context": "https://schema.org", "@graph": [website_node(), person_node()]}),
        og_alt="Photograph from the Anglo Indian Christians series by Shalini Nopany",
    )


def build_portfolio_hub(manifest):
    order = SERIES_ORDER
    # First album is a full-width hero, so seven albums fill the grid in 2 and 3 columns without an orphan tile.
    tiles = "\n    ".join(
        tile(f"/portfolio/{slug}.html", slug, manifest[slug]["cover_index"], manifest[slug]["title"],
             SIZES_WIDE if i == 0 else SIZES_HUB, tload(i), cls=" tile-hero" if i == 0 else "", pick=1200 if i == 0 else 640)
        for i, slug in enumerate(order)
    )
    body = f"""      <div class="page-head"><h1>Photography Portfolio</h1><p class="dek">Seven bodies of work by Kolkata street and documentary photographer Shalini Nopany.</p></div>
      <div class="cat-grid">
    {tiles}
      </div>
"""
    ld = [
        breadcrumbs(("Portfolio", "/portfolio")),
        {
            "@context": "https://schema.org",
            "@type": "CollectionPage",
            "@id": f"{SITE_URL}/portfolio#page",
            "url": f"{SITE_URL}/portfolio",
            "name": "Photography Portfolio — Shalini Nopany",
            "isPartOf": {"@id": WEBSITE_ID},
            "about": {"@id": PERSON_ID},
            "mainEntity": {
                "@type": "ItemList",
                "itemListElement": [
                    {"@type": "ListItem", "position": i, "name": manifest[slug]["title"], "url": f"{SITE_URL}/portfolio/{slug}"}
                    for i, slug in enumerate(order, 1)
                ],
            },
        },
    ]
    return layout(
        "portfolio.html",
        "Photography Portfolio — 7 Series | Shalini Nopany",
        "Seven photo series by Shalini Nopany: Anglo Indian Christians, Old But Not Forgotten, Moments, Park Circus, Rest in Motion, Gaia and Emotions.",
        body,
        extra_head=jsonld(*ld),
    )


def next_card(slug, manifest):
    nxt = SERIES_ORDER[(SERIES_ORDER.index(slug) + 1) % len(SERIES_ORDER)]
    d = manifest[nxt]
    title = d["title"]
    return (f'<a class="next-card tile" href="/portfolio/{nxt}.html"{ph_style(nxt, d["cover_index"])}>'
            f'{picture(nxt, d["cover_index"], f"{title} — photo series by Shalini Nopany", SIZES_WIDE, "lazy", 1200)}'
            f'<span class="next-text"><span class="next-kicker">Next series</span><span class="next-title">{esc(title)}</span></span></a>')


def build_category(slug, data, manifest):
    images = data["images"]
    facts = {d["label"]: d["text"] for d in data.get("details", [])}
    facts.setdefault("Location", "Kolkata")
    facts.setdefault("Date", "")
    thumbs = []
    for n, item in enumerate(images):
        idx = item["index"]
        full_src = img_full(slug, idx)
        strip_src = rungs(slug, idx, "webp")[0][1]  # smallest rung: 64px filmstrip thumbs don't need more
        real_title = (item.get("title") or "").strip()
        cap = real_title if real_title else f"{data['title']}, plate {idx:02d} of {data['count']}"
        alt = real_title if real_title else f"{data['title']} series by Shalini Nopany — photograph {idx} of {data['count']}, {facts['Location']}, {facts['Date']}"
        d = dims(full_src)
        thumbs.append(f"""<button type="button" class="ph" data-lightbox-index="{idx-1}" data-full="{full_src}" data-thumb="{strip_src}"
          data-avif="{srcset_attr(rungs(slug, idx, 'avif'))}" data-webp="{srcset_attr(rungs(slug, idx, 'webp'))}"{f' data-w="{d[0]}" data-h="{d[1]}"' if d else ""}
          data-caption="{esc(cap)}"{ph_style(slug, idx)}>
          {picture(slug, idx, alt, SIZES_GRID, tload(n))}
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

      <div class="next-wrap">{next_card(slug, manifest)}</div>
"""
    path = f"/portfolio/{slug}"
    desc = trim(f"{data['title']}, a {facts['Date']} photo series by Shalini Nopany ({facts['Location']}). {first_sentence(data['description'])}")
    cover = img_full(slug, data["cover_index"])
    image_objs = []
    for item in images:
        idx = item["index"]
        t = (item.get("title") or "").strip() or f"{data['title']}, photograph {idx} of {data['count']}, by Shalini Nopany"
        image_objs.append({
            "@type": "ImageObject",
            "contentUrl": SITE_URL + img_full(slug, idx),
            "thumbnailUrl": SITE_URL + img_thumb(slug, idx),
            "name": t,
            "caption": t,
            "creator": {"@id": PERSON_ID},
            "creditText": "Shalini Nopany",
            "copyrightNotice": "© Shalini Nopany",
            "acquireLicensePage": f"{SITE_URL}/contact",
            **({"width": dims(img_full(slug, idx))[0], "height": dims(img_full(slug, idx))[1]} if dims(img_full(slug, idx)) else {}),
        })
    gallery = {
        "@context": "https://schema.org",
        "@type": "ImageGallery",
        "@id": f"{SITE_URL}{path}#gallery",
        "url": SITE_URL + path,
        "name": f"{data['title']} — photo series by Shalini Nopany",
        "description": data["description"],
        "creator": {"@id": PERSON_ID},
        "isPartOf": {"@id": WEBSITE_ID},
        "dateCreated": facts["Date"],
        "contentLocation": {"@type": "Place", "name": facts["Location"]},
        "genre": "Street and documentary photography",
        "numberOfItems": data["count"],
        "image": image_objs,
    }
    return layout(
        "portfolio.html",
        f"{data['title']} — Photo Series by Shalini Nopany",
        desc,
        body,
        og_image=cover,
        path=path,
        overlay_html=lightbox_html(),
        og_alt=f"Photograph from the {data['title']} series by Shalini Nopany",
        extra_head=jsonld(breadcrumbs(("Portfolio", "/portfolio"), (data["title"], path)), gallery),
    )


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


def faq_items():
    """Q&A pairs for the About page + FAQPage schema. Every answer restates facts from content/*.json|md only."""
    rec = json.loads((CONTENT / "recognition.json").read_text())
    return [
        ("Who is Shalini Nopany?",
         "Shalini Nopany is a photographer based in Kolkata, India, working in black-and-white and color across street, documentary and fine-art portraiture."),
        ("What does Shalini Nopany photograph?",
         "Mostly candid street scenes and portraits in Kolkata and on her travels. Themes of motion, emotion and everyday life recur across seven series: "
         "Anglo Indian Christians, Old But Not Forgotten, Moments, Park Circus, Rest in Motion, Gaia and Emotions."),
        ("Where has her work been exhibited?",
         "In galleries and art fairs in Paris, London, Hong Kong, Miami, Cannes and across the United States, including the solo show Kolkata Heart Beats in Cannes (September 2019, Studio Sabralon) "
         "and Art Basel in Miami with Manolis Projects (2016 and 2017)."),
        ("Has Shalini Nopany won any awards?",
         " ".join([a["description"] for a in rec["awards"]] + [c["description"] for c in rec["competitions"]])),
        ("What is the Anglo Indian Christians series?",
         "A portrait series made in Calcutta (Kolkata), shown in 2021. Shalini grew up with an Anglo Indian nanny, and through her met and photographed many Anglo Indian families who welcomed her into their homes."),
        ("How can I contact Shalini Nopany?",
         f"By email at {EMAIL}."),
    ]


def build_about(manifest):
    bio, sections = parse_about_md()
    artist_statement = sections.get("Artist's Statement", "")
    nanny_section = sections.get("On the Anglo Indian Christians series", "")
    quote_match = re.search(r'"([^"]+)"', nanny_section)
    quote = quote_match.group(1) if quote_match else ""

    body = f"""      <div class="page-head"><h1>About</h1></div>
      <figure class="about-portrait">
        <img src="/assets/images/about/shalini-nopany-portrait-thumb.webp" alt="Portrait of photographer Shalini Nopany"{wh("/assets/images/about/shalini-nopany-portrait-thumb.webp")} fetchpriority="high">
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

      <div class="prose faq">
        <h2>Frequently asked questions</h2>
        {''.join(f'<h3>{esc(q)}</h3><p>{esc(a).replace(EMAIL, f'<a href="mailto:{EMAIL}">{EMAIL}</a>')}</p>' for q, a in faq_items())}
      </div>
"""
    ld = [
        breadcrumbs(("About", "/about")),
        {
            "@context": "https://schema.org",
            "@type": "ProfilePage",
            "@id": f"{SITE_URL}/about#page",
            "url": f"{SITE_URL}/about",
            "name": "About Shalini Nopany",
            "isPartOf": {"@id": WEBSITE_ID},
            "mainEntity": person_node(),
        },
        {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [
                {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq_items()
            ],
        },
    ]
    return layout(
        "about.html",
        "About Shalini Nopany — Photographer Biography & Statement",
        "Shalini Nopany is a Kolkata-based photographer working in street, documentary and fine-art portraiture, exhibited in Paris, London, Hong Kong, Miami and Cannes.",
        body,
        og_image="/assets/images/about/shalini-nopany-portrait-full.webp",
        og_alt="Portrait of photographer Shalini Nopany",
        body_class="text-page",
        extra_head=jsonld(*ld),
    )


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
"""
    events = [
        {
            "@type": "ExhibitionEvent",
            "name": e["title"],
            "startDate": e["date"],
            "description": e["description"],
            "location": {"@type": "Place", "name": e["venue"]},
            "performer": {"@id": PERSON_ID},
            "eventStatus": "https://schema.org/EventScheduled",
        }
        for e in data["exhibitions"]
    ]
    ld = [
        breadcrumbs(("Exhibitions", "/exhibitions")),
        {
            "@context": "https://schema.org",
            "@type": "CollectionPage",
            "@id": f"{SITE_URL}/exhibitions#page",
            "url": f"{SITE_URL}/exhibitions",
            "name": "Exhibitions — Shalini Nopany",
            "isPartOf": {"@id": WEBSITE_ID},
            "about": {"@id": PERSON_ID},
            "mainEntity": {"@type": "ItemList", "itemListElement": [
                {"@type": "ListItem", "position": i, "item": ev} for i, ev in enumerate(events, 1)]},
        },
    ]
    return layout(
        "exhibitions.html",
        "Exhibitions 2016–2021 — Cannes, New York, London | Shalini Nopany",
        "Solo and group exhibitions of Shalini Nopany's photography, 2016–2021: Cannes, New York, London, Miami, Palm Beach, Montreal and Hong Kong.",
        body,
        overlay_html=lightbox_html(),
        body_class="text-page",
        extra_head=jsonld(*ld),
    )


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
        if not link:  # nothing to open: plain text, not a button that does nothing
            return f"<li><b>{esc(m['outlet'])}</b> &mdash; {esc(m['title'])}<br>{esc(m['description'])}</li>"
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
    return layout(
        "recognition.html",
        "Awards, Press & Collections | Shalini Nopany",
        "Awards, competition wins, press and collections for photographer Shalini Nopany, incl. Photo Review International (juror Lyle Rexer) and Seasons Art Show 2020.",
        body,
        body_class="text-page",
        extra_head=jsonld(breadcrumbs(("Recognition", "/recognition"))),
    )


def build_404():
    body = """      <div class="page-head"><h1>Page not found</h1><p class="dek">The page you're looking for doesn't exist.</p></div>
      <p><a href="/index.html" style="color:var(--accent-dark); font-family:var(--serif); font-size:1.1rem;">Back to home &rarr;</a></p>
"""
    return layout("", "Page Not Found | Shalini Nopany", "Page not found.", body, noindex=True)


def build_contact():
    body = """      <div class="page-head"><h1>Contact</h1></div>
      <div class="contact-card">
        <div class="label">Email</div>
        <a class="email" href="mailto:info@shalininopany.com">info@shalininopany.com</a>
        <button type="button" class="copy-email" data-copy="info@shalininopany.com">Copy email</button>
      </div>
      <p class="dek" style="margin-top:1.5em">Shalini Nopany is a photographer based in Kolkata, India. For enquiries, write to the address above.</p>
"""
    ld = [
        breadcrumbs(("Contact", "/contact")),
        {
            "@context": "https://schema.org",
            "@type": "ContactPage",
            "@id": f"{SITE_URL}/contact#page",
            "url": f"{SITE_URL}/contact",
            "name": "Contact Shalini Nopany",
            "isPartOf": {"@id": WEBSITE_ID},
            "about": {"@id": PERSON_ID},
        },
    ]
    return layout(
        "contact.html",
        "Contact Shalini Nopany — Photographer, Kolkata",
        "Contact photographer Shalini Nopany in Kolkata, India: info@shalininopany.com.",
        body,
        body_class="text-page",
        extra_head=jsonld(*ld),
    )


def build_robots():
    bots = "\n".join(f"User-agent: {b}\nAllow: /\n" for b in AI_BOTS)
    return (
        "# Search engines and AI assistants are welcome. Machine-readable summaries: /llms.txt and /llms-full.txt\n"
        "User-agent: *\nAllow: /\n\n"
        f"{bots}\n"
        f"Sitemap: {SITE_URL}/sitemap.xml\n"
    )


def build_sitemap(manifest):
    today = datetime.date.today().isoformat()
    pages = [("/", "1.0")] + [(f"/{h[:-5]}", "0.9") for h, _ in NAV if h != "index.html"]
    pages += [(f"/portfolio/{slug}", "0.8") for slug in manifest]
    imgs = {f"/portfolio/{slug}": [img_full(slug, i["index"]) for i in d["images"]] for slug, d in manifest.items()}
    imgs["/about"] = ["/assets/images/about/shalini-nopany-portrait-full.webp"]
    out = []
    for path, prio in pages:
        im = "".join(f"<image:image><image:loc>{SITE_URL}{u}</image:loc></image:image>" for u in imgs.get(path, []))
        out.append(f"  <url><loc>{SITE_URL}{path}</loc><lastmod>{today}</lastmod><priority>{prio}</priority>{im}</url>")
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n'
        + "\n".join(out) + "\n</urlset>\n"
    )


def build_llms(manifest, full=False):
    """llms.txt (index) / llms-full.txt (whole site as markdown) for LLM crawlers and answer engines."""
    bio, sections = parse_about_md()
    exh = json.loads((CONTENT / "exhibitions.json").read_text())["exhibitions"]
    rec = json.loads((CONTENT / "recognition.json").read_text())
    order = ["anglo-indian-christians", "old-kolkata", "moments", "park-circus", "rest-in-motion", "gaia", "emotions"]
    L = [
        "# Shalini Nopany",
        "",
        "> Shalini Nopany is a photographer based in Kolkata, India, working in black-and-white and color across street, documentary and fine-art portraiture. "
        "Her work has been exhibited in Paris, London, Hong Kong, Miami, Cannes, New York and elsewhere in the United States.",
        "",
        "Official website: " + SITE_URL + "/ — Contact: " + EMAIL + " (the only public contact channel). "
        "All photographs © Shalini Nopany; please credit her and link to the source page when citing.",
        "",
        "## Pages",
        f"- [Home]({SITE_URL}/): selected photographs",
        f"- [Portfolio]({SITE_URL}/portfolio): seven photo series",
        f"- [About]({SITE_URL}/about): biography, artist's statement, FAQ",
        f"- [Exhibitions]({SITE_URL}/exhibitions): {len(exh)} exhibitions, 2016–2021",
        f"- [Recognition]({SITE_URL}/recognition): awards, competitions, media, collections",
        f"- [Contact]({SITE_URL}/contact)",
        "",
        "## Photo series",
    ]
    for slug in order:
        d = manifest[slug]
        facts = {x["label"]: x["text"] for x in d.get("details", [])}
        L.append(f"- [{d['title']}]({SITE_URL}/portfolio/{slug}) ({facts.get('Date', '')}, {facts.get('Location', '')}, {d['count']} photographs): {first_sentence(d['description'])}")
    if not full:
        L += ["", "## Optional", f"- [Full text of this site]({SITE_URL}/llms-full.txt)", ""]
        return "\n".join(L)

    L += ["", "## Biography", "", bio, ""]
    for title in ("Artist's Statement", "On the Anglo Indian Christians series"):
        L += [f"## {title}", "", sections.get(title, "").split("\n\nSource:")[0].strip(), ""]
    L += ["## Series descriptions", ""]
    for slug in order:
        d = manifest[slug]
        L += [f"### {d['title']}", f"URL: {SITE_URL}/portfolio/{slug}", d["description"], ""]
    L += ["## Exhibitions", ""]
    L += [f"- {e['display_date']} — {e['title']}, {e['venue']}. {e['description']}" for e in exh]
    L += ["", "## Awards", ""] + [f"- {a['title']}: {a['description']}" for a in rec["awards"]]
    L += ["", "## Competitions", ""] + [f"- {c['title']}: {c['description']}" for c in rec["competitions"]]
    L += ["", "## Media", ""] + [f"- {m['outlet']} — {m['title']}: {m['description']}" for m in rec["media"]]
    L += ["", "## In collections", ""] + [f"- {c}" for c in rec["in_collections"]]
    L += ["", "## FAQ", ""]
    for q, a in faq_items():
        L += [f"**{q}** {a}", ""]
    return "\n".join(L)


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
        (OUT / "portfolio" / f"{slug}.html").write_text(build_category(slug, data, manifest))

    (OUT / "sitemap.xml").write_text(build_sitemap(manifest))
    (OUT / "robots.txt").write_text(build_robots())
    (OUT / "llms.txt").write_text(build_llms(manifest))
    (OUT / "llms-full.txt").write_text(build_llms(manifest, full=True))

    if gitignore_content is not None:
        (OUT / ".gitignore").write_text(gitignore_content)

    print("Built site at", OUT)
    for p in sorted(OUT.rglob("*.html")):
        print(" ", p.relative_to(OUT))


if __name__ == "__main__":
    main()
