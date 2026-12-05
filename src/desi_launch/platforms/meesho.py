"""Meesho payload builder — catalogue JSON + CSV row for bulk upload."""

from __future__ import annotations

import csv
import io

from ..categories import mapping_for
from ..copygen import generate_copy
from ..pricing import gst_rate

CSV_COLUMNS = [
    "Product Name", "Category", "Brand", "MRP (Rs)", "Selling Price (Rs)",
    "GST %", "HSN", "Sizes", "Colours", "Material", "Description", "Gender",
]


def validate(brief: dict) -> list[str]:
    errors: list[str] = []
    for field in ("brand", "name", "category", "selling_price", "mrp", "sizes", "colours", "hsn"):
        if not brief.get(field):
            errors.append(f"missing required field: {field}")
    if brief.get("mrp") and brief.get("selling_price") and brief["mrp"] < brief["selling_price"]:
        errors.append("mrp must be >= selling_price")
    try:
        mapping_for(brief.get("category", ""))
    except ValueError as exc:
        errors.append(str(exc))
    return errors


def build_payload(brief: dict) -> dict:
    errors = validate(brief)
    if errors:
        raise ValueError("Meesho validation failed: " + "; ".join(errors))
    cat = mapping_for(brief["category"])
    copy = generate_copy(brief, "meesho")
    return {
        "catalogue": {
            "product_name": copy["title"],
            "category": cat["meesho_category"],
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
            "description_hinglish": copy["description_hinglish"],
            "bullets": copy["bullets"],
            "seo_keywords": copy["seo_keywords"],
        }
    }


def to_csv_row(brief: dict) -> dict:
    copy = generate_copy(brief, "meesho")
    cat = mapping_for(brief["category"])
    return {
        "Product Name": copy["title"],
        "Category": cat["meesho_category"],
        "Brand": brief["brand"],
        "MRP (Rs)": brief["mrp"],
        "Selling Price (Rs)": brief["selling_price"],
        "GST %": round(gst_rate(brief["category"], brief["selling_price"]) * 100, 1),
        "HSN": str(brief["hsn"]),
        "Sizes": ", ".join(brief["sizes"]),
        "Colours": ", ".join(brief["colours"]),
        "Material": brief.get("material", ""),
        "Description": copy["description_en"],
        "Gender": brief.get("gender", ""),
    }


def to_csv(brief: dict) -> str:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=CSV_COLUMNS)
    w.writeheader()
    w.writerow(to_csv_row(brief))
    return buf.getvalue()
