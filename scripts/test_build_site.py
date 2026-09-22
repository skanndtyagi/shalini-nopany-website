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

triggers = re.findall(r'data-media-id="([^"]*)" data-media-link="([^"]*)"', html)
assert len(triggers) == len(rec["media"]), f"expected {len(rec['media'])} triggers, got {len(triggers)}"

for (mid, link), m in zip(triggers, rec["media"]):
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
for sel in ("lightbox-close", "lightbox-stage", "lightbox-arrow prev", "lightbox-arrow next",
            "lightbox-caption", "filmstrip"):
    assert f'"{sel}"' in ehtml, f"lightbox missing .{sel}"

print(f"ok: {len(btn_idx)} clickable exhibitions, {len(lb)} lightbox triggers, assets on disk")
