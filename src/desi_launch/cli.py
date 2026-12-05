"""CLI for Desi D2C Launch Agent.

Usage:
    python -m desi_launch launch --input examples/richiecrest-tee.json --out out/richiecrest-tee/
    python -m desi_launch price --cost 550 --mrp 1999 --platform flipkart --category t-shirt
    python -m desi_launch check --input examples/richiecrest-tee.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .categories import resolve_category
from .copygen import generate_copy
from .images import process_photos
from .platforms import flipkart, meesho, shopify
from .pricing import marketplace_take_home, profit_table, suggest_price

REQUIRED_BRIEF_FIELDS = [
    "name", "brand", "category", "cost_price", "selling_price", "mrp",
    "material", "sizes", "colours",
]


def load_brief(path: str | Path) -> dict:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"brief not found: {p}")
    brief = json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(brief, dict):
        raise ValueError("brief must be a JSON object")
    return brief


def validate_brief(brief: dict) -> list[str]:
    errors: list[str] = []
    for field in REQUIRED_BRIEF_FIELDS:
        if brief.get(field) in (None, "", []):
            errors.append(f"missing required field: {field}")
    if brief.get("cost_price") is not None and brief["cost_price"] <= 0:
        errors.append("cost_price must be > 0")
    if brief.get("mrp") and brief.get("selling_price") and brief["mrp"] < brief["selling_price"]:
        errors.append("mrp must be >= selling_price (never inflate MRP to fake a discount)")
    try:
        brief["category"] = resolve_category(brief.get("category", ""))
    except ValueError as exc:
        errors.append(str(exc))
    for platform_mod, label in ((shopify, "shopify"), (meesho, "meesho"), (flipkart, "flipkart")):
        for err in platform_mod.validate(brief):
            errors.append(f"{label}: {err}")
    return sorted(set(errors))


def cmd_check(args: argparse.Namespace) -> int:
    try:
        brief = load_brief(args.input)
    except (FileNotFoundError, ValueError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    errors = validate_brief(brief)
    if errors:
        print("INVALID brief:")
        for e in errors:
            print(f"  - {e}")
        return 1
    print(f"OK: {brief.get('brand')} {brief.get('name')} ({brief.get('category')}) — brief is valid.")
    return 0


def cmd_price(args: argparse.Namespace) -> int:
    try:
        table = profit_table(args.cost, args.selling_price or args.mrp, args.mrp, args.category)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    # --selling-price overrides the table price; default to MRP if not given.
    selling = args.selling_price if args.selling_price is not None else args.mrp
    table = profit_table(args.cost, selling, args.mrp, args.category)
    print(f"Cost Rs {args.cost} | Selling Rs {selling} | MRP Rs {args.mrp} | "
          f"Discount {table['discount_vs_mrp_pct']}% | Category {args.category}")
    for platform, row in table["platforms"].items():
        print(f"  {platform:9s} take-home Rs {row['take_home']:>8.2f}  "
              f"profit Rs {row['profit']:>8.2f}  margin {row['margin_on_cost_pct']:>6.1f}%  "
              f"(GST Rs {row['gst_amount']}, fees Rs {row['total_fees_ex_gst']})")
    print(f"Best take-home: {table['best_platform_by_take_home']}")
    if args.target_margin is not None:
        try:
            s = suggest_price(args.cost, args.target_margin, args.platform, args.category)
            print(f"Suggested price for {args.target_margin:.0%} margin on {args.platform}: "
                  f"Rs {s['suggested_price']:.0f} (take-home Rs {s['take_home']}, profit Rs {s['profit']})")
        except ValueError as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 2
    return 0


def cmd_launch(args: argparse.Namespace) -> int:
    try:
        brief = load_brief(args.input)
    except (FileNotFoundError, ValueError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    errors = validate_brief(brief)
    if errors:
        print("ERROR: brief is invalid:", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        return 1

    out = Path(args.out)
    (out / "images").mkdir(parents=True, exist_ok=True)
    # Photos are repo-relative in the examples; resolve from the repo root
    # (cli.py is at <root>/src/desi_launch/cli.py, so parents[2] is <root>).
    # If the brief lives elsewhere, fall back to the current working dir.
    repo_root = Path(__file__).resolve().parents[2]
    if not (repo_root / "examples").exists():
        repo_root = Path.cwd()
    photos = brief.get("photos", [])
    manifest = process_photos(photos, out / "images", base_dir=repo_root)

    pricing = profit_table(brief["cost_price"], brief["selling_price"], brief["mrp"], brief["category"])
    copies = {p: generate_copy(brief, p) for p in ("shopify", "meesho", "flipkart")}
    shopify_payload = shopify.build_payload(brief)
    meesho_payload = meesho.build_payload(brief)
    flipkart_payload = flipkart.build_payload(brief)

    (out / "shopify.json").write_text(json.dumps(shopify_payload, indent=2), encoding="utf-8")
    (out / "meesho.json").write_text(json.dumps(meesho_payload, indent=2), encoding="utf-8")
    (out / "meesho.csv").write_text(meesho.to_csv(brief), encoding="utf-8")
    (out / "flipkart.json").write_text(json.dumps(flipkart_payload, indent=2), encoding="utf-8")
    (out / "pricing.json").write_text(json.dumps(pricing, indent=2), encoding="utf-8")

    lines = [
        f"# {brief['brand']} — {brief['name']}",
        "",
        f"Category: {brief['category']} | Material: {brief.get('material','')} | "
        f"Sizes: {', '.join(brief['sizes'])} | Colours: {', '.join(brief['colours'])}",
        f"Cost Rs {brief['cost_price']} | Selling Rs {brief['selling_price']} | MRP Rs {brief['mrp']} "
        f"({pricing['discount_vs_mrp_pct']}% off MRP)",
        "",
        "## Pricing (take-home per order)",
        "",
    ]
    for platform, row in pricing["platforms"].items():
        lines.append(f"- **{platform}**: take-home Rs {row['take_home']} | profit Rs {row['profit']} "
                     f"| margin {row['margin_on_cost_pct']}%")
    lines += ["", "## Copy", ""]
    for platform, copy in copies.items():
        lines += [
            f"### {platform.title()} — title ({copy['title_chars']}/{copy['title_limit']} chars)",
            copy["title"], "",
            "**Description (EN):** " + copy["description_en"], "",
            "**Description (Hinglish):** " + copy["description_hinglish"], "",
            "**Bullets:**",
            *[f"- {b}" for b in copy["bullets"]],
            "",
            "**SEO:** " + ", ".join(copy["seo_keywords"]), "",
            "**Size chart:** " + copy["size_chart"], "",
        ]
    (out / "copy.md").write_text("\n".join(lines), encoding="utf-8")

    print(f"Done. Wrote to {out}/")
    print("  shopify.json, meesho.json, meesho.csv, flipkart.json, pricing.json, copy.md, images/manifest.json")
    print(f"  Best take-home: {pricing['best_platform_by_take_home']} "
          f"(Rs {pricing['platforms'][pricing['best_platform_by_take_home']]['take_home']})")
    blurry = [p["source"] for p in manifest["photos"] if p.get("is_blurry")]
    if blurry:
        print(f"  WARNING: blurry photos (check before upload): {blurry}")
    missing = [p["source"] for p in manifest["photos"] if not p.get("exists")]
    if missing:
        print(f"  WARNING: missing photos: {missing}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="desi_launch", description="Desi D2C Launch Agent — 1 brief, 3 marketplace listings.")
    sub = p.add_subparsers(dest="command", required=True)

    launch = sub.add_parser("launch", help="Build all 3 listings from a brief JSON.")
    launch.add_argument("--input", required=True, help="Path to brief JSON, e.g. examples/richiecrest-tee.json")
    launch.add_argument("--out", required=True, help="Output directory")
    launch.set_defaults(func=cmd_launch)

    price = sub.add_parser("price", help="Show take-home / profit per platform.")
    price.add_argument("--cost", type=float, required=True)
    price.add_argument("--mrp", type=float, required=True)
    price.add_argument("--selling-price", type=float, default=None, dest="selling_price")
    price.add_argument("--platform", default="flipkart")
    price.add_argument("--category", default="t-shirt")
    price.add_argument("--target-margin", type=float, default=None, dest="target_margin",
                       help="e.g. 0.30 for 30% margin on cost")
    price.set_defaults(func=cmd_price)

    check = sub.add_parser("check", help="Validate a brief JSON.")
    check.add_argument("--input", required=True)
    check.set_defaults(func=cmd_check)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
