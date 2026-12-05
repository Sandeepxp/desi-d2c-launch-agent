"""PIL image prep + QA: square crop/resize per platform, blur + duplicate checks.

Stdlib + Pillow only. No numpy, no OpenCV.

Blur check — LIMITS, documented honestly: this is a Laplacian-variance
*approximation* (3x3 Laplacian kernel via Pillow, variance of the
response). It catches obviously blurry / out-of-focus shots; it is NOT
a substitute for looking at the photo. Thresholds are configurable.
Duplicate check: average hash (8x8 greyscale) — catches exact / near
duplicates, not re-crops with different framing.
"""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageFilter, ImageStat

PLATFORM_SIZES: dict[str, int] = {
    "shopify": 2048,
    "meesho": 1000,
    "flipkart": 1000,
}
MIN_RESOLUTION: dict[str, int] = {"shopify": 1000, "meesho": 1000, "flipkart": 1000}


def average_hash(path: str | Path) -> str:
    """8x8 average hash, returned as a 16-hex-char string."""
    img = Image.open(path).convert("L").resize((8, 8), Image.LANCZOS)
    pixels = list(img.tobytes())  # L-mode: one byte per pixel
    avg = sum(pixels) / len(pixels)
    bits = "".join("1" if p >= avg else "0" for p in pixels)
    return f"{int(bits, 2):016x}"


def hamming_distance(h1: str, h2: str) -> int:
    return bin(int(h1, 16) ^ int(h2, 16)).count("1")


def mean_brightness(path: str | Path) -> float:
    """Mean greyscale brightness (0-255) of the 8x8 thumbnail.

    Used alongside aHash: two photos with the same shape but different
    colours (e.g. a black tee vs a white tee) have near-identical aHashes
    yet very different brightness — they are NOT duplicates.
    """
    img = Image.open(path).convert("L").resize((8, 8), Image.LANCZOS)
    pixels = list(img.tobytes())
    return sum(pixels) / len(pixels)


def is_duplicate(h1: str, h2: str, brightness1: float, brightness2: float,
                 max_hamming: int = 5, max_brightness_diff: float = 25.0) -> bool:
    """Duplicate only if shape-hash is close AND overall brightness is close."""
    return (hamming_distance(h1, h2) <= max_hamming
            and abs(brightness1 - brightness2) <= max_brightness_diff)


def blur_score(path: str | Path) -> float:
    """Laplacian-variance approximation. Higher = sharper. < ~20 is suspect."""
    img = Image.open(path).convert("L")
    # Downscale for speed; blur is a low-frequency property.
    img.thumbnail((400, 400), Image.LANCZOS)
    lap = img.filter(ImageFilter.Kernel((3, 3), (0, 1, 0, 1, -4, 1, 0, 1, 0), scale=1))
    return round(float(ImageStat.Stat(lap).var[0]), 2)


def is_blurry(path: str | Path, threshold: float = 20.0) -> bool:
    return blur_score(path) < threshold


def centre_crop_square(img: Image.Image) -> Image.Image:
    """Centre-crop to a square (keeps the middle; head-top matters — crop
    from the centre, and check the result visually for fashion shots)."""
    w, h = img.size
    side = min(w, h)
    left, top = (w - side) // 2, (h - side) // 2
    return img.crop((left, top, left + side, top + side))


def prepare_image(src: str | Path, dest: str | Path, size: int) -> dict:
    """Centre-crop to square, resize to ``size``x``size``, save as JPEG."""
    src, dest = Path(src), Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(src) as img:
        img = img.convert("RGB")
        orig_w, orig_h = img.size
        # White-pad if the source is smaller than the target in either
        # dimension, so we never upscale a tiny image and call it HD.
        if min(orig_w, orig_h) < size:
            padded = Image.new("RGB", (max(orig_w, size), max(orig_h, size)), "white")
            padded.paste(img, ((padded.width - orig_w) // 2, (padded.height - orig_h) // 2))
            img = padded
            orig_w, orig_h = img.size
        square = centre_crop_square(img)
        out = square.resize((size, size), Image.LANCZOS)
        out.save(dest, "JPEG", quality=90)
    return {"dest": str(dest), "size": size, "orig": [orig_w, orig_h]}


def process_photos(photos: list[str], out_dir: str | Path, base_dir: str | Path = ".") -> dict:
    """Process every photo for every platform; return a QA manifest.

    ``photos`` are paths relative to ``base_dir`` (the repo root when the
    CLI runs). Missing files are reported, not fatal — the listing can
    still be built, but the manifest flags them.
    """
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    entries: list[dict] = []
    seen_hashes: dict[str, str] = {}
    for photo in photos:
        src = Path(base_dir) / photo
        entry: dict = {"source": photo, "exists": src.exists()}
        if not src.exists():
            entry["error"] = "file not found"
            entries.append(entry)
            continue
        h = average_hash(src)
        entry["ahash"] = h
        entry["mean_brightness"] = round(mean_brightness(src), 1)
        entry["blur_score"] = blur_score(src)
        entry["is_blurry"] = entry["blur_score"] < 20.0
        entry["dimensions"] = list(Image.open(src).size)
        entry["min_resolution_ok"] = min(entry["dimensions"]) >= 500
        dup_of = None
        for (other_hash, other_brightness), other_src in seen_hashes.items():
            if is_duplicate(h, other_hash, entry["mean_brightness"], other_brightness):
                dup_of = other_src
                break
        entry["duplicate_of"] = dup_of
        seen_hashes[(h, entry["mean_brightness"])] = photo
        outputs: dict[str, str] = {}
        stem = Path(photo).stem
        for platform, size in PLATFORM_SIZES.items():
            dest = out_dir / f"{stem}-{platform}-{size}.jpg"
            outputs[platform] = prepare_image(src, dest, size)["dest"]
        entry["outputs"] = outputs
        entries.append(entry)
    manifest = {"photos": entries, "platform_sizes": PLATFORM_SIZES}
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest
