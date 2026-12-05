"""Flipkart payload builder — listing JSON."""

from __future__ import annotations

from ..categories import mapping_for
from ..copygen import generate_copy
from ..pricing import gst_rate


def validate(brief: dict) -> list[str]:
    errors: list[str] = []
    for field in ("brand", "name", "category", "selling_price", "mrp", "sizes", "colours", "hsn"):
        if not brief.get(field):
            errors.append(f"missing required field: {field}")
    if brief.get("mrp") and brief.get("selling_price") and brief["mrp"] < brief["selling_price"]:
        errors.append("mrp must be >= selling_price")
    if brief.get("selling_price") is not None and brief["selling_price"] <= 0:
        errors.append("selling_price must be > 0")
    try:
        mapping_for(brief.get("category", ""))
    except ValueError as exc:
        errors.append(str(exc))
    return errors


def build_payload(brief: dict) -> dict:
    errors = validate(brief)
    if errors:
        raise ValueError("Flipkart validation failed: " + "; ".join(errors))
    cat = mapping_for(brief["category"])
    copy = generate_copy(brief, "flipkart")
    return {
        "listing": {
            "title": copy["title"],
            "category": cat["flipkart_category"],
            "brand": brief["brand"],
            "mrp": brief["mrp"],
            "selling_price": brief["selling_price"],
            "gst_percent": round(gst_rate(brief["category"], brief["selling_price"]) * 100, 1),
            "hsn": str(brief["hsn"]),
            "sizes": brief["sizes"],
            "colours": brief["colours"],
            "material": brief.get("material", ""),
            "gender": brief.get("gender", ""),
            "description": copy["description_en"],
            "highlights": copy["bullets"],
            "seo_keywords": copy["seo_keywords"],
            "size_chart": copy["size_chart"],
        }
    }
