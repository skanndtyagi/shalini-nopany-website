#!/usr/bin/env python3
"""
Download every portfolio image from the live Wix site (original, unpadded-transform
URL) and trim the white letterboxing baked into the source files.

Detection: exact pixel-diff against a pure-white canvas (PIL ImageChops.difference),
thresholded to ignore JPEG compression noise near the border, then getbbox() for the
tight bounding box of real content. This only removes pixels that are genuinely
near-identical to white, so it won't eat into real photo content the way a generic
variance-based edge detector could.
"""
import json
import subprocess
import sys
from pathlib import Path
from PIL import Image, ImageChops

ROOT = Path("/Users/skanndtyagi/Library/Mobile Documents/com~apple~CloudDocs/01-projects/claude-cowork/mould-innovation/shalini-nopany-website")
MANIFEST = ROOT / "content" / "portfolio-manifest.json"
ORIG_DIR = ROOT / "images" / "original"
PROC_DIR = ROOT / "images" / "processed"
REPORT = ROOT / "content" / "image-processing-report.json"

WHITE_THRESHOLD = 14   # per-channel diff-from-white below this counts as "background"
MIN_CONTENT_FRACTION = 0.05  # flag if detected content is less than this fraction of the frame (probably wrong)


def sh(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def content_bbox(im, threshold=WHITE_THRESHOLD):
    bg = Image.new("RGB", im.size, (255, 255, 255))
    diff = ImageChops.difference(im, bg).convert("L")
    diff = diff.point(lambda p: 255 if p > threshold else 0)
    return diff.getbbox()


def process_one(slug, item):
    idx = item["index"]
    url = item["wix_original_url"]
    orig_dir = ORIG_DIR / slug
    proc_dir = PROC_DIR / slug
    orig_dir.mkdir(parents=True, exist_ok=True)
    proc_dir.mkdir(parents=True, exist_ok=True)

    orig_path = orig_dir / f"{idx:02d}.jpg"
    out_path = proc_dir / f"shalini-nopany-{slug}-{idx:02d}.jpg"

    if not orig_path.exists():
        r = sh(["curl", "-sL", "-f", url, "-o", str(orig_path)])
        if r.returncode != 0:
            return {"slug": slug, "index": idx, "status": "download_failed", "url": url}

    try:
        im = Image.open(orig_path).convert("RGB")
    except Exception as e:
        return {"slug": slug, "index": idx, "status": "open_failed", "error": str(e)}

    ow, oh = im.size
    bbox = content_bbox(im)

    if bbox is None:
        return {"slug": slug, "index": idx, "status": "flagged_all_white", "orig_wh": [ow, oh]}

    left, upper, right, lower = bbox
    cw, ch = right - left, lower - upper
    area_frac = (cw * ch) / (ow * oh)

    status = "cropped" if (cw, ch) != (ow, oh) else "no_crop_needed"
    if area_frac < MIN_CONTENT_FRACTION:
        status = "flagged_tiny_content"
        cropped_im = im
    else:
        cropped_im = im.crop(bbox)

    cropped_im.save(out_path, quality=92)

    return {
        "slug": slug, "index": idx, "status": status,
        "out": str(out_path.relative_to(ROOT)),
        "orig_wh": [ow, oh], "final_wh": list(cropped_im.size),
        "bbox": list(bbox), "title": item.get("title", ""),
    }


def main():
    manifest = json.loads(MANIFEST.read_text())
    only_slug = sys.argv[1] if len(sys.argv) > 1 else None
    results = []
    for slug, data in manifest.items():
        if only_slug and slug != only_slug:
            continue
        for item in data["images"]:
            res = process_one(slug, item)
            results.append(res)
            print(f"{slug} {item['index']:02d}: {res['status']:22s} {res.get('orig_wh')} -> {res.get('final_wh')}")

    prior = json.loads(REPORT.read_text()) if REPORT.exists() else []
    prior = [r for r in prior if not (only_slug and r["slug"] == only_slug)] if only_slug else []
    REPORT.write_text(json.dumps(prior + results, indent=2))

    flagged = [r for r in results if r["status"].startswith("flagged")]
    print(f"\nDone. {len(results)} processed, {len(flagged)} flagged for review.")
    for f in flagged:
        print("  FLAGGED:", f)


if __name__ == "__main__":
    main()
