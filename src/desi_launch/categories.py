"""Category mapping: one canonical slug -> Shopify / Meesho / Flipkart.

Every category maps to ALL THREE platforms. Required attributes are
listed per platform so validate() can fail loudly instead of letting
a listing go live with a missing HSN / GST / size.
"""

from __future__ import annotations

# slug -> mapping. hsn is the most common HSN for the category — verify
# against your invoice / CA; it is a default, not tax advice.
CATEGORIES: dict[str, dict] = {
    "oversized-t-shirt": {
        "label": "Oversized T-Shirt",
        "shopify_product_type": "Oversized T-Shirt",
        "meesho_category": "Men's Oversized T-Shirts",
        "flipkart_category": "Men's T-Shirts",
        "hsn": "6109",
        "gst_category": "apparel",
        "sizes": ["S", "M", "L", "XL", "XXL"],
        "required": ["brand", "material", "sizes", "colours", "hsn", "gender"],
    },
    "regular-t-shirt": {
        "label": "Regular T-Shirt",
        "shopify_product_type": "T-Shirt",
        "meesho_category": "Men's T-Shirts",
        "flipkart_category": "Men's T-Shirts",
        "hsn": "6109",
        "gst_category": "apparel",
        "sizes": ["S", "M", "L", "XL", "XXL"],
        "required": ["brand", "material", "sizes", "colours", "hsn", "gender"],
    },
    "backpack": {
        "label": "Backpack",
        "shopify_product_type": "Backpack",
        "meesho_category": "Backpacks",
        "flipkart_category": "Backpacks",
        "hsn": "4202",
        "gst_category": "bags",
        "sizes": ["Free Size"],
        "required": ["brand", "material", "colours", "hsn"],
    },
    "trackbag": {
        "label": "Trackbag / Travel Bag",
        "shopify_product_type": "Travel Bag",
        "meesho_category": "Travel Bags",
        "flipkart_category": "Travel Bags & Duffles",
        "hsn": "4202",
        "gst_category": "luggage",
        "sizes": ["Free Size"],
        "required": ["brand", "material", "colours", "hsn"],
    },
    "kurti": {
        "label": "Kurti",
        "shopify_product_type": "Kurti",
        "meesho_category": "Women's Kurtis",
        "flipkart_category": "Women's Kurtis & Kurtas",
        "hsn": "6206",
        "gst_category": "apparel",
        "sizes": ["S", "M", "L", "XL", "XXL"],
        "required": ["brand", "material", "sizes", "colours", "hsn", "gender"],
    },
    "dress": {
        "label": "Dress",
        "shopify_product_type": "Dress",
        "meesho_category": "Women's Dresses",
        "flipkart_category": "Women's Dresses",
        "hsn": "6204",
        "gst_category": "apparel",
        "sizes": ["S", "M", "L", "XL", "XXL"],
        "required": ["brand", "material", "sizes", "colours", "hsn", "gender"],
    },
    "sneakers": {
        "label": "Sneakers",
        "shopify_product_type": "Sneakers",
        "meesho_category": "Men's Sneakers",
        "flipkart_category": "Men's Sports Shoes",
        "hsn": "6404",
        "gst_category": "footwear",
        "sizes": ["UK 6", "UK 7", "UK 8", "UK 9", "UK 10", "UK 11"],
        "required": ["brand", "material", "sizes", "colours", "hsn", "gender"],
    },
    "wallet": {
        "label": "Wallet",
        "shopify_product_type": "Wallet",
        "meesho_category": "Men's Wallets",
        "flipkart_category": "Wallets",
        "hsn": "4202",
        "gst_category": "leather-goods",
        "sizes": ["Free Size"],
        "required": ["brand", "material", "colours", "hsn"],
    },
}

# Friendly aliases so a brief can say "t-shirt" and still resolve.
ALIASES: dict[str, str] = {
    "t-shirt": "regular-t-shirt",
    "tshirt": "regular-t-shirt",
    "tee": "oversized-t-shirt",
    "oversized-tee": "oversized-t-shirt",
    "travel-bag": "trackbag",
    "duffle": "trackbag",
    "bag": "backpack",
}


def resolve_category(raw: str) -> str:
    """Normalise a category string to a canonical slug, or raise ValueError."""
    key = raw.strip().lower().replace(" ", "-")
    if key in CATEGORIES:
        return key
    if key in ALIASES:
        return ALIASES[key]
    raise ValueError(f"unknown category {raw!r}; known: {sorted(CATEGORIES)}")


def mapping_for(category: str) -> dict:
    """Full mapping dict for a category slug (aliases accepted)."""
    return CATEGORIES[resolve_category(category)]


def required_attributes(category: str) -> list[str]:
    return list(mapping_for(category)["required"])
