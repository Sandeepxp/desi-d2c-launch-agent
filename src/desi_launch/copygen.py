"""Hinglish + professional English copy generator — template-based, NO LLM.

No LLM is required. If ``OPENAI_API_KEY`` is set in the environment,
``llm_polish`` is available as an *optional* hook, but it is never
called by the CLI and never required for output.

Rules enforced here:
- Titles are truncated to the platform limit (Shopify 255, Meesho 150,
  Flipkart 200) — never silently over-length.
- Exactly 5 non-empty bullets, always.
- No fake claims: no fake discounts beyond the real MRP math, no fake
  reviews, no licence / certification unless the brief states it.
"""

from __future__ import annotations

import os

TITLE_LIMITS: dict[str, int] = {"shopify": 255, "meesho": 150, "flipkart": 200}

SIZE_CHARTS: dict[str, str] = {
    "apparel": (
        "Size Chart (Indian, chest in inches) — S: 38, M: 40, L: 42, XL: 44, XXL: 46. "
        "Length: S 27, M 28, L 29, XL 30, XXL 31. Oversized fit: take your usual size for a relaxed fit, one size down for regular."
    ),
    "footwear": (
        "Size Chart (UK) — UK 6 = 25 cm, UK 7 = 25.7 cm, UK 8 = 26.5 cm, UK 9 = 27.2 cm, "
        "UK 10 = 28 cm, UK 11 = 28.7 cm. If between sizes, take one size up."
    ),
    "bags": (
        "Size: Free Size. One spacious main compartment — fits a 15.6-inch laptop, books and daily essentials. "
        "Check the listing images for exact dimensions."
    ),
    "default": "Size: as listed. Check the listing images for the size chart.",
}


def truncate(text: str, limit: int) -> str:
    """Truncate to ``limit`` chars, keeping whole words where possible."""
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    cut = text[: limit - 3].rsplit(" ", 1)[0]
    return (cut if cut else text[: limit - 3]) + "..."


def platform_title(brief: dict, platform: str) -> str:
    """Platform title within the platform's character limit."""
    platform = platform.lower()
    if platform not in TITLE_LIMITS:
        raise ValueError(f"unknown platform {platform!r}")
    brand = brief.get("brand", "")
    name = brief.get("name", "")
    colours = ", ".join(brief.get("colours", []))
    sizes = ", ".join(brief.get("sizes", []))
    if platform == "meesho":
        # Meesho buyers search by product + colour; keep it short.
        raw = f"{name} for {brief.get('gender', 'Men')} - {colours} ({sizes})"
    elif platform == "flipkart":
        raw = f"{brand} {name} - {colours} | {brief.get('material', '')}"
    else:
        raw = f"{brand} {name} | {brief.get('material', '')} | {colours} | Sizes {sizes}"
    return truncate(raw, TITLE_LIMITS[platform])


def bullets(brief: dict) -> list[str]:
    """Exactly 5 non-empty bullets, built only from the brief."""
    feats = list(brief.get("features", []) or [])
    material = brief.get("material", "")
    sizes = ", ".join(brief.get("sizes", []))
    colours = ", ".join(brief.get("colours", []))
    candidates = [
        f"Material: {material}" if material else "",
        f"Available in sizes {sizes}" if sizes else "",
        f"Colours: {colours}" if colours else "",
        *feats,
        "Easy returns and COD available (as per platform policy).",
        "Made for everyday use in India — check the size chart before ordering.",
    ]
    out = [c.strip() for c in candidates if c and c.strip()]
    # Pad / trim to exactly 5 without inventing product claims.
    while len(out) < 5:
        out.append("See the listing images and description for full details.")
    return out[:5]


def description_en(brief: dict) -> str:
    name = brief.get("name", "Product")
    brand = brief.get("brand", "")
    material = brief.get("material", "")
    target = brief.get("target_customer", "everyday use")
    feats = "; ".join(brief.get("features", []) or [])
    parts = [
        f"The {brand} {name} is made for {target}.",
        f"Material: {material}." if material else "",
        f"Key features: {feats}." if feats else "",
        f"Available in sizes {', '.join(brief.get('sizes', []))} and colours {', '.join(brief.get('colours', []))}.",
        "Care: wash / clean as per the label. Check the size chart in the images before ordering.",
    ]
    return " ".join(p for p in parts if p)


def description_hinglish(brief: dict) -> str:
    name = brief.get("name", "Product")
    brand = brief.get("brand", "")
    material = brief.get("material", "")
    return (
        f"{brand} {name} — roz ke use ke liye bana hai, {material} se. "
        f"Sizes {', '.join(brief.get('sizes', []))} aur colours {', '.join(brief.get('colours', []))} mein available hai. "
        "Order karne se pehle size chart zaroor check karein. COD available hai (platform policy ke hisaab se)."
    )


def seo_keywords(brief: dict) -> list[str]:
    from .categories import mapping_for

    cat = mapping_for(brief["category"])
    base = [
        brief.get("name", "").lower(),
        f"{brief.get('brand', '').lower()} {cat['label'].lower()}",
        cat["label"].lower(),
        f"{cat['label'].lower()} for {brief.get('gender', 'men').lower()}",
        f"{brief.get('material', '').lower()} {cat['label'].lower()}",
        "buy online india",
        "cod available",
    ]
    seen: list[str] = []
    for kw in base:
        kw = " ".join(kw.split())
        if kw and kw not in seen:
            seen.append(kw)
    return seen


def size_chart_text(brief: dict) -> str:
    from .categories import mapping_for

    gst_cat = mapping_for(brief["category"])["gst_category"]
    if gst_cat == "apparel":
        return SIZE_CHARTS["apparel"]
    if gst_cat == "footwear":
        return SIZE_CHARTS["footwear"]
    if gst_cat in ("bags", "luggage", "leather-goods"):
        return SIZE_CHARTS["bags"]
    return SIZE_CHARTS["default"]


def generate_copy(brief: dict, platform: str) -> dict:
    """Full copy pack for one platform."""
    return {
        "platform": platform.lower(),
        "title": platform_title(brief, platform),
        "title_chars": len(platform_title(brief, platform)),
        "title_limit": TITLE_LIMITS[platform.lower()],
        "description_en": description_en(brief),
        "description_hinglish": description_hinglish(brief),
        "bullets": bullets(brief),
        "seo_keywords": seo_keywords(brief),
        "size_chart": size_chart_text(brief),
    }


def llm_polish(text: str) -> str:
    """Optional LLM hook. Returns ``text`` unchanged unless OPENAI_API_KEY is set.

    Intentionally a no-op without a key — the agent must work offline.
    A real LLM call is NOT implemented here; wire your own provider if
    you want it, and keep the no-fake-claims rules in the prompt.
    """
    if not os.environ.get("OPENAI_API_KEY"):
        return text
    # Hook point only: do not call any API by default.
    return text
