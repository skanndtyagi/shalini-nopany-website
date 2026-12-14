#!/usr/bin/env python3
"""Self-check for the generated HTML. Run: python3 scripts/test_build_site.py"""
import json
import re

import build_site as b

rec = json.loads((b.CONTENT / "recognition.json").read_text())
html = b.build_recognition()

# One modal, wired to the ids site.js looks up.
assert html.count('id="media-modal"') == 1, "modal missing or duplicated"
for el_id in ("media-modal-title", "media-modal-body", "media-modal-link"):
    assert f'id="{el_id}"' in html, f"modal missing #{el_id}"

# Only entries with a link are buttons; the rest are plain text (a button that does nothing is a dead tap).
linked = [m for m in rec["media"] if m.get("link")]
triggers = re.findall(r'data-media-id="([^"]*)" data-media-link="([^"]*)"', html)
assert len(triggers) == len(linked), f"expected {len(linked)} triggers, got {len(triggers)}"
for m in rec["media"]:
    if not m.get("link"):
        assert f"<li><b>{b.esc(m['outlet'])}</b>" in html, f"{m['outlet']}: should be plain text"

for (mid, link), m in zip(triggers, linked):
    assert mid and " " not in mid and '"' not in mid, f"bad media id: {mid!r}"
    # Empty link must stay empty -- "#" or "" as an href would reload the page.
    assert link == (m.get("link") or ""), f"{mid}: link {link!r} != {m.get('link')!r}"
    assert link == "" or link.startswith("https://"), f"{mid}: unexpected link {link!r}"

assert len({t[0] for t in triggers}) == len(triggers), "duplicate data-media-id"

print(f"ok: modal + {len(triggers)} media triggers", [t[0] for t in triggers])

exh = json.loads((b.CONTENT / "exhibitions.json").read_text())["exhibitions"]
ehtml = b.build_exhibitions()

# A title is a button iff that exhibition has images.
btn_idx = [int(i) for i in re.findall(r'class="exh-title-btn" data-lightbox-index="(\d+)"', ehtml)]
assert btn_idx == [i for i, e in enumerate(exh) if e.get("images")], f"wrong clickable titles: {btn_idx}"
for i, e in enumerate(exh):
    if not e.get("images"):
        assert f">{b.esc(e['title'])}<" in ehtml, f"{i}: plain title missing"

# Hidden triggers: one per image, indexed by position in the full exhibitions list.
lb = re.findall(r'data-lightbox-index="(\d+)" data-thumb="([^"]+)" data-full="([^"]+)"', ehtml)
want = [(str(i), p.replace("-full.webp", "-thumb.webp"), p) for i, e in enumerate(exh) for p in e.get("images", [])]
assert lb == want, f"trigger mismatch: {lb[:3]} != {want[:3]}"
for _, thumb, full in lb:
    for p in (thumb, full):
        assert (b.IMAGES_WEB / p.split("/assets/images/")[1]).exists(), f"missing asset {p}"
assert ehtml.count('id="exhibitions-lightbox-triggers"') == 1, "trigger container missing/duplicated"

# site.js bails out unless .lightbox and every part it queries are on the page.
assert ehtml.count('class="lightbox"') == 1, "lightbox container missing/duplicated"
for sel in ("lightbox-close", "lightbox-stage", "lightbox-track", "lightbox-arrow prev", "lightbox-arrow next",
            "lightbox-caption", "lightbox-counter", "filmstrip"):
    assert re.search(rf'class="{sel}[" ]', ehtml), f"lightbox missing .{sel}"

print(f"ok: {len(btn_idx)} clickable exhibitions, {len(lb)} lightbox triggers, assets on disk")

# --- images: right-sized AVIF/WebP, priority first tiles, placeholders, no layout shift ---
manifest = b.load_manifest()
home = b.build_home(manifest)
imgs = re.findall(r"<img [^>]*>", home)
assert len(imgs) == 10, f"home should have 10 tiles, got {len(imgs)}"
for i, tag in enumerate(imgs):
    assert re.search(r' width="\d+" height="\d+"', tag), f"tile {i}: no width/height"
    assert ('fetchpriority="high"' in tag) == (i < 2), f"tile {i}: fetchpriority"
    assert ('loading="eager"' in tag) == (i < 4), f"tile {i}: eager"
    assert ('loading="lazy"' in tag) == (i >= 4), f"tile {i}: lazy"
    assert 'decoding="async"' in tag
for ext, mime in (("avif", "image/avif"), ("webp", "image/webp")):
    assert len(re.findall(rf'<source type="{mime}" srcset="[^"]+-320\.{ext} 320w, [^"]+-640\.{ext} 640w', home)) == 10
assert "background-image:url('data:image/webp;base64," in home, "blurred placeholder missing"
assert 'viewport-fit=cover' in home and 'class="site-footer"' in home
# the three albums shown twice are labelled with their plate numbers
assert len(re.findall(r'class="tile-sub">Plate \d+<', home)) == 6, "repeat tiles should carry plate numbers"

hub = b.build_portfolio_hub(manifest)
assert hub.count("tile-hero") == 1 and hub.count('<a class="tile') == 7

cat = b.build_category("gaia", manifest["gaia"], manifest)
assert 'class="next-card tile" href="/portfolio/emotions"' in cat, "gaia is last in order, next must wrap to the first"
assert cat.count('class="lightbox"') == 1 and 'data-avif="' in cat
first = SERIES_FIRST = b.SERIES_ORDER[0]
assert f'href="/portfolio/{first}"' in b.build_category("emotions", manifest["emotions"], manifest)

about = b.build_about(manifest)
assert 'href="mailto:info@shalininopany.com"' in about.split("How can I contact")[1], "FAQ email should be a mailto link"
assert 'class="copy-email"' in b.build_contact()
print("ok: responsive images, placeholders, hero, next-series, footer, mailto")
