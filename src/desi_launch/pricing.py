"""India pricing engine: GST, marketplace fees, take-home and margin math.

DISCLAIMER — READ FIRST
----------------------
All fee rates below are CONFIGURABLE DEFAULTS captured in Dec 2026 from
publicly known structures (Meesho ~0% commission, Flipkart category
commission + fixed + collection fee, Shopify plan + payment-gateway fee).
Live rates change frequently and differ by seller tier / category /
promotion. NEVER treat these numbers as guaranteed live rates.
Before publishing a listing, verify the live fee on the marketplace
seller dashboard and override the tables in ``MARKETPLACE_FEES`` /
``GST_SLABS``. This module is a planning tool, not a tax or legal
authority. Consult a CA for GST filing.

GST treatment: selling prices in India are GST-*inclusive* (the price
the customer pays). ``gst_split`` therefore backs GST out of the
inclusive price: base = price / (1 + rate).
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# GST slabs — configurable. Keys are GST categories, not product slugs.
# Each value is a list of (price_ceiling_inclusive, rate) in ascending order.
# Apparel / footwear: <= Rs 1,000 -> 5%, > Rs 1,000 -> 12% (as of 2026).
# Bags / luggage / leather goods: 18% flat.
# ---------------------------------------------------------------------------
GST_SLABS: dict[str, list[tuple[float, float]]] = {
    "apparel": [(1000.0, 0.05), (float("inf"), 0.12)],
    "footwear": [(1000.0, 0.05), (float("inf"), 0.12)],
    "bags": [(float("inf"), 0.18)],
    "luggage": [(float("inf"), 0.18)],
    "leather-goods": [(float("inf"), 0.18)],
    "default": [(float("inf"), 0.18)],
}

# Category slug -> GST category. Kept here so pricing works standalone;
# categories.py is the canonical mapping for listings.
CATEGORY_GST: dict[str, str] = {
    "oversized-t-shirt": "apparel",
    "regular-t-shirt": "apparel",
    "t-shirt": "apparel",
    "kurti": "apparel",
    "dress": "apparel",
    "sneakers": "footwear",
    "backpack": "bags",
    "trackbag": "luggage",
    "travel-bag": "luggage",
    "wallet": "leather-goods",
}

# ---------------------------------------------------------------------------
# Marketplace fee tables — CONFIGURABLE DEFAULTS (Dec 2026, see disclaimer).
# commission_pct_by_category: % of selling price. fixed_fee: Rs/order.
# collection_fee_pct: % of selling price (COD / collection). shipping: Rs/order
# borne by seller in this model (0 where the platform/customer bears it in
# the default assumption). payment_fee_pct: payment-gateway %.
# ---------------------------------------------------------------------------
MARKETPLACE_FEES: dict[str, dict] = {
    "meesho": {
        "commission_pct_by_category": {"default": 0.0},
        "fixed_fee": 0.0,
        "collection_fee_pct": 0.0,
        "shipping": 55.0,
        "payment_fee_pct": 0.0,
        "note": "Meesho charges 0% commission by default; seller bears shipping. Verify live shipping slab.",
    },
    "flipkart": {
        "commission_pct_by_category": {
            "oversized-t-shirt": 0.15,
            "regular-t-shirt": 0.15,
            "t-shirt": 0.15,
            "kurti": 0.15,
            "dress": 0.15,
            "backpack": 0.14,
            "trackbag": 0.14,
            "travel-bag": 0.14,
            "sneakers": 0.16,
            "wallet": 0.15,
            "default": 0.15,
        },
        "fixed_fee": 25.0,
        "collection_fee_pct": 0.02,
        "shipping": 0.0,
        "payment_fee_pct": 0.0,
        "note": "Flipkart commission varies by category/price slab; fixed + collection fee extra. Verify live rate card.",
    },
    "shopify": {
        "commission_pct_by_category": {"default": 0.0},
        "fixed_fee": 0.0,
        "collection_fee_pct": 0.0,
        # Shopify itself takes no commission; the 2% is a typical Indian
        # payment-gateway (Razorpay / Shopify Payments) charge. The monthly
        # plan fee is NOT per-order — amortise it separately in your P&L.
        "shipping": 60.0,
        "payment_fee_pct": 0.02,
        "note": "Shopify: no marketplace commission. 2% is payment-gateway default; monthly plan fee excluded (amortise separately).",
    },
}


def gst_category_for(category: str) -> str:
    """Return the GST category for a product-category slug."""
    return CATEGORY_GST.get(category.strip().lower(), "default")


def gst_rate(category: str, price: float) -> float:
    """GST rate for ``category`` at inclusive ``price``.

    >>> gst_rate("oversized-t-shirt", 999)
    0.05
    >>> gst_rate("oversized-t-shirt", 1000)
    0.05
    >>> gst_rate("oversized-t-shirt", 1001)
    0.12
    >>> gst_rate("backpack", 699)
    0.18
    """
    if price < 0:
        raise ValueError("price must be >= 0")
    slabs = GST_SLABS[gst_category_for(category)]
    for ceiling, rate in slabs:
        if price <= ceiling:
            return rate
    return slabs[-1][1]


def gst_split(price: float, slab: float | None = None, *, category: str = "", ) -> dict:
    """Split a GST-inclusive ``price`` into base + GST amount.

    Pass either an explicit ``slab`` (e.g. 0.05) or ``category`` + price
    (rate is then looked up). Returns rounded dict.
    """
    if price < 0:
        raise ValueError("price must be >= 0")
    rate = slab if slab is not None else gst_rate(category, price)
    base = price / (1.0 + rate)
    return {
        "price_inclusive": round(price, 2),
        "gst_rate": rate,
        "base_price": round(base, 2),
        "gst_amount": round(price - base, 2),
    }


def _commission_pct(platform: str, category: str) -> float:
    table = MARKETPLACE_FEES[platform]["commission_pct_by_category"]
    return float(table.get(category.strip().lower(), table.get("default", 0.0)))


def marketplace_take_home(selling_price: float, platform: str, category: str) -> dict:
    """Net amount the seller keeps from one order at ``selling_price``.

    Model: take_home = selling_price - GST - commission - fixed fee
    - collection fee - payment fee - seller-borne shipping.
    GST is backed out because it is collected from the customer and
    remitted to the government; it is not seller revenue.
    """
    platform = platform.strip().lower()
    if platform not in MARKETPLACE_FEES:
        raise ValueError(f"unknown platform {platform!r}; expected one of {sorted(MARKETPLACE_FEES)}")
    if selling_price < 0:
        raise ValueError("selling_price must be >= 0")
    fees = MARKETPLACE_FEES[platform]
    rate = gst_rate(category, selling_price)
    gst_amount = round(selling_price - selling_price / (1.0 + rate), 2)
    commission = round(selling_price * _commission_pct(platform, category), 2)
    fixed_fee = float(fees["fixed_fee"])
    collection_fee = round(selling_price * float(fees["collection_fee_pct"]), 2)
    payment_fee = round(selling_price * float(fees["payment_fee_pct"]), 2)
    shipping = float(fees["shipping"])
    total_fees = round(commission + fixed_fee + collection_fee + payment_fee + shipping, 2)
    take_home = round(selling_price - gst_amount - total_fees, 2)
    return {
        "platform": platform,
        "category": category,
        "selling_price": round(selling_price, 2),
        "gst_rate": rate,
        "gst_amount": gst_amount,
        "commission": commission,
        "fixed_fee": fixed_fee,
        "collection_fee": collection_fee,
        "payment_fee": payment_fee,
        "shipping": shipping,
        "total_fees_ex_gst": total_fees,
        "take_home": take_home,
        "note": fees.get("note", ""),
    }


def suggest_price(cost: float, target_margin: float, platform: str, category: str,
                  min_price: float = 99.0, max_price: float = 20000.0) -> dict:
    """Smallest whole-rupee selling price whose take-home gives >= target margin.

    target_margin is profit / cost, e.g. 0.30 = 30% on cost.
    Searches in Rs 1 steps (binary search — take-home is monotonic in price
    except at the Rs 1,000 GST step, handled by the linear scan fallback).
    """
    if cost <= 0:
        raise ValueError("cost must be > 0")
    if target_margin < 0:
        raise ValueError("target_margin must be >= 0")
    target_profit = cost * target_margin
    # Linear scan is cheap (<= 20k steps) and exact across the GST cliff.
    price = int(max(min_price, cost))
    while price <= max_price:
        th = marketplace_take_home(float(price), platform, category)
        if th["take_home"] - cost >= target_profit:
            return {
                "platform": platform,
                "category": category,
                "cost": round(cost, 2),
                "target_margin": target_margin,
                "suggested_price": float(price),
                "take_home": th["take_home"],
                "profit": round(th["take_home"] - cost, 2),
            }
        price += 1
    raise ValueError(f"no price <= {max_price} reaches {target_margin:.0%} margin on {platform}")


def profit_table(cost: float, selling_price: float, mrp: float, category: str) -> dict:
    """Per-platform profit table for one selling price, plus discount vs MRP."""
    if mrp < selling_price:
        raise ValueError("MRP must be >= selling price — never inflate MRP to fake a discount")
    if selling_price <= 0 or cost <= 0:
        raise ValueError("cost and selling_price must be > 0")
    discount_pct = round((mrp - selling_price) / mrp * 100, 1) if mrp else 0.0
    platforms: dict[str, dict] = {}
    for platform in ("shopify", "meesho", "flipkart"):
        th = marketplace_take_home(selling_price, platform, category)
        profit = round(th["take_home"] - cost, 2)
        platforms[platform] = {
            **th,
            "cost": round(cost, 2),
            "profit": profit,
            "margin_on_cost_pct": round(profit / cost * 100, 1),
        }
    best = max(platforms, key=lambda p: platforms[p]["take_home"])
    return {
        "cost": round(cost, 2),
        "selling_price": round(selling_price, 2),
        "mrp": round(mrp, 2),
        "discount_vs_mrp_pct": discount_pct,
        "category": category,
        "platforms": platforms,
        "best_platform_by_take_home": best,
    }
