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
