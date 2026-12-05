from desi_launch.categories import CATEGORIES, mapping_for, resolve_category

EXPECTED = ["oversized-t-shirt", "regular-t-shirt", "backpack", "trackbag", "kurti", "dress", "sneakers", "wallet"]


def test_all_expected_categories_present():
    for slug in EXPECTED:
        assert slug in CATEGORIES


def test_every_category_maps_to_all_three_platforms():
    for slug, m in CATEGORIES.items():
        assert m["shopify_product_type"], slug
        assert m["meesho_category"], slug
        assert m["flipkart_category"], slug
        assert m["hsn"], slug
        assert m["required"], slug


def test_aliases():
    assert resolve_category("t-shirt") == "regular-t-shirt"
    assert resolve_category("travel-bag") == "trackbag"


def test_unknown_category_raises():
    import pytest
    with pytest.raises(ValueError):
        resolve_category("spaceship")
