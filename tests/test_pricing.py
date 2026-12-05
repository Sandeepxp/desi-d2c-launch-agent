import pytest
from desi_launch.pricing import gst_rate, gst_split, marketplace_take_home, profit_table, suggest_price


def test_gst_apparel_boundary():
    assert gst_rate("oversized-t-shirt", 999) == 0.05
    assert gst_rate("oversized-t-shirt", 1000) == 0.05
    assert gst_rate("oversized-t-shirt", 1001) == 0.12
    assert gst_rate("oversized-t-shirt", 1299) == 0.12


def test_gst_bags_flat_18():
    assert gst_rate("backpack", 699) == 0.18
    assert gst_rate("backpack", 5000) == 0.18


def test_gst_split_math():
    s = gst_split(1120, slab=0.12)
    assert s["base_price"] == 1000.0
    assert s["gst_amount"] == 120.0


def test_take_home_less_than_selling():
    for platform in ("shopify", "meesho", "flipkart"):
        th = marketplace_take_home(1299, platform, "oversized-t-shirt")
        assert th["take_home"] < 1299
        assert th["take_home"] > 0


def test_meesho_zero_commission():
    th = marketplace_take_home(1299, "meesho", "oversized-t-shirt")
    assert th["commission"] == 0.0


def test_flipkart_commission_positive():
    th = marketplace_take_home(1299, "flipkart", "oversized-t-shirt")
    assert th["commission"] > 0


def test_profit_table_mrp_guard():
    with pytest.raises(ValueError):
        profit_table(550, 1999, 1299, "oversized-t-shirt")


def test_profit_table_margin_math():
    t = profit_table(550, 1299, 1999, "oversized-t-shirt")
    assert t["discount_vs_mrp_pct"] == 35.0
    for row in t["platforms"].values():
        assert row["profit"] == round(row["take_home"] - 550, 2)
    assert t["best_platform_by_take_home"] in t["platforms"]


def test_suggest_price_reaches_margin():
    s = suggest_price(550, 0.30, "flipkart", "oversized-t-shirt")
    assert s["suggested_price"] > 550
    th = marketplace_take_home(s["suggested_price"], "flipkart", "oversized-t-shirt")
    assert th["take_home"] - 550 >= 550 * 0.30 - 1.0  # within Rs 1 rounding
