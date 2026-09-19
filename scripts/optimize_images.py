#!/usr/bin/env python3
"""
Derive web-ready image variants from the cropped masters in images/processed/.

For every master image, writes two WebP variants into images/web/<slug>/:
  - <name>-thumb.webp : max width 700px  (grid tiles are never shown wider than
                        ~380px in CSS; 700px covers 2x/retina with margin, so a
                        thumb never looks soft, and it's still 5-15x smaller
                        than serving the full crop for a 300px tile)
  - <name>-full.webp  : max width 1800px (lightbox view; only very wide crops
                        get scaled down at all)

Both re-encoded as WebP (quality tuned per variant) instead of the source
JPEGs — WebP is universally supported by 2026 and gives a real size win at
equivalent visual quality, with no fallback needed.

Never upscales: masters narrower than the target are copied through at their
native width, just re-encoded as WebP.
"""
import json
from pathlib import Path
from PIL import Image

ROOT = Path("/Users/skanndtyagi/Library/Mobile Documents/com~apple~CloudDocs/01-projects/claude-cowork/mould-innovation/shalini-nopany-website")
SRC = ROOT / "images" / "processed"
DST = ROOT / "images" / "web"

THUMB_MAX_W = 700
THUMB_QUALITY = 82
FULL_MAX_W = 1800
FULL_QUALITY = 86


def make_variant(im, max_w, quality, out_path):
    if im.width > max_w:
        ratio = max_w / im.width
        im = im.resize((max_w, round(im.height * ratio)), Image.LANCZOS)
    im.save(out_path, "WEBP", quality=quality, method=6)
    return im.size


def main():
    report = []
    for slug_dir in sorted(SRC.iterdir()):
        if not slug_dir.is_dir():
            continue
        out_dir = DST / slug_dir.name
        out_dir.mkdir(parents=True, exist_ok=True)
        for src_path in sorted(slug_dir.glob("*.jpg")):
            im = Image.open(src_path).convert("RGB")
            stem = src_path.stem
            thumb_path = out_dir / f"{stem}-thumb.webp"
            full_path = out_dir / f"{stem}-full.webp"
            tw, th = make_variant(im, THUMB_MAX_W, THUMB_QUALITY, thumb_path)
            fw, fh = make_variant(im, FULL_MAX_W, FULL_QUALITY, full_path)
            report.append({
                "slug": slug_dir.name, "name": stem,
                "orig_kb": round(src_path.stat().st_size / 1024, 1),
                "thumb_kb": round(thumb_path.stat().st_size / 1024, 1), "thumb_wh": [tw, th],
                "full_kb": round(full_path.stat().st_size / 1024, 1), "full_wh": [fw, fh],
            })

    total_orig = sum(r["orig_kb"] for r in report)
    total_thumb = sum(r["thumb_kb"] for r in report)
    total_full = sum(r["full_kb"] for r in report)
    print(f"{len(report)} images processed")
    print(f"originals:     {total_orig/1024:.1f} MB")
    print(f"thumbs (webp): {total_thumb/1024:.1f} MB")
    print(f"full (webp):   {total_full/1024:.1f} MB")

    (ROOT / "content" / "image-optimization-report.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
