"""Shopify payload builder — productCreate GraphQL-style payload.

Fresh listing only: this builds a *new* product payload. It never
updates / overwrites an existing product.
"""

from __future__ import annotations

from ..categories import mapping_for
from ..copygen import generate_copy
from ..pricing import gst_rate


def validate(brief: dict) -> list[str]:
    """Return a list of validation errors (empty = valid)."""
    errors: list[str] = []
    for field in ("brand", "name", "category", "selling_price", "mrp", "sizes", "colours", "hsn"):
        if not brief.get(field):
            errors.append(f"missing required field: {field}")
    if brief.get("mrp") and brief.get("selling_price") and brief["mrp"] < brief["selling_price"]:
        errors.append("mrp must be >= selling_price")
    if brief.get("selling_price") is not None and brief["selling_price"] <= 0:
        errors.append("selling_price must be > 0")
    if not brief.get("sizes"):
        errors.append("at least one size is required")
    try:
        mapping_for(brief.get("category", ""))
    except ValueError as exc:
        errors.append(str(exc))
    return errors


def build_payload(brief: dict, image_urls: list[str] | None = None) -> dict:
    """Return a productCreate-style payload dict."""
    errors = validate(brief)
    if errors:
        raise ValueError("Shopify validation failed: " + "; ".join(errors))
    cat = mapping_for(brief["category"])
    copy = generate_copy(brief, "shopify")
    variants = []
    for colour in brief["colours"]:
        for size in brief["sizes"]:
            sku = f"{brief['brand'][:4].upper()}-{brief['name'][:12].upper().replace(' ', '-')}-{size}-{colour[:3].upper()}"
            variants.append({
                "sku": sku,
                "title": f"{colour} / {size}",
                "price": f"{brief['selling_price']:.2f}",
                "compareAtPrice": f"{brief['mrp']:.2f}",
                "inventoryQuantity": 500,
                "optionValues": [
                    {"optionName": "Color", "name": colour},
                    {"optionName": "Size", "name": size},
                ],
            })
    desc_html = "<p>" + copy["description_en"] + "</p><ul>" + "".join(
        f"<li>{b}</li>" for b in copy["bullets"]) + "</ul>"
    return {
        "productCreate": {
            "input": {
                "title": copy["title"],
                "descriptionHtml": desc_html,
                "vendor": brief["brand"],
                "productType": cat["shopify_product_type"],
                "tags": copy["seo_keywords"],
                "status": "DRAFT",
                "variants": variants,
                "images": [{"src": u} for u in (image_urls or [])],
                "metafields": [
                    {"namespace": "desi_launch", "key": "hsn", "value": str(brief["hsn"])},
                    {"namespace": "desi_launch", "key": "gst_rate", "value": str(gst_rate(brief["category"], brief["selling_price"]))},
                    {"namespace": "desi_launch", "key": "material", "value": brief.get("material", "")},
                ],
            }
        }
    }
