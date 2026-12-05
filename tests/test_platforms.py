import pytest
from desi_launch.platforms import shopify, meesho, flipkart

BRIEF = {
    "name": "Everyday Backpack 25L",
    "brand": "Richpack",
    "category": "backpack",
    "material": "Water-resistant polyester",
    "sizes": ["Free Size"],
    "colours": ["Black"],
    "gender": "Unisex",
    "hsn": "4202",
    "selling_price": 699,
    "mrp": 1499,
    "cost_price": 380,
    "features": ["25L main compartment"],
    "target_customer": "Students in India",
}


def test_shopify_payload_structure():
    p = shopify.build_payload(BRIEF)
    inp = p["productCreate"]["input"]
    assert inp["vendor"] == "Richpack"
    assert inp["status"] == "DRAFT"
    assert inp["variants"]
    assert inp["variants"][0]["price"] == "699.00"
    assert inp["variants"][0]["compareAtPrice"] == "1499.00"


def test_meesho_csv_has_header_and_row():
    csv_text = meesho.to_csv(BRIEF)
    assert "Product Name" in csv_text
    assert "Richpack" in csv_text or "Everyday Backpack" in csv_text


def test_flipkart_payload():
    p = flipkart.build_payload(BRIEF)
    assert p["listing"]["hsn"] == "4202"
    assert p["listing"]["gst_percent"] == 18.0


def test_validate_catches_missing_hsn_and_price():
    bad = dict(BRIEF)
    del bad["hsn"]
    assert shopify.validate(bad)
    assert meesho.validate(bad)
    assert flipkart.validate(bad)
    bad2 = dict(BRIEF, selling_price=0)
    assert shopify.validate(bad2)
    bad3 = dict(BRIEF, mrp=100)  # mrp < selling
    assert shopify.validate(bad3)
