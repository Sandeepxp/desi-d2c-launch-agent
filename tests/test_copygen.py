from desi_launch.copygen import TITLE_LIMITS, bullets, generate_copy, platform_title

BRIEF = {
    "name": "Doctor Doom Red Logo Oversized T-Shirt",
    "brand": "Richiecrest",
    "category": "oversized-t-shirt",
    "material": "240 GSM 100% combed cotton",
    "sizes": ["S", "M", "L", "XL", "XXL"],
    "colours": ["Black", "White"],
    "gender": "Men",
    "features": ["Oversized fit with dropped shoulders", "Front print only, back plain"],
    "target_customer": "Gen-Z men in India",
}


def test_title_limits():
    for platform, limit in TITLE_LIMITS.items():
        assert len(platform_title(BRIEF, platform)) <= limit


def test_bullets_exactly_five_nonempty():
    b = bullets(BRIEF)
    assert len(b) == 5
    assert all(bi.strip() for bi in b)


def test_copy_pack_has_all_fields():
    for platform in TITLE_LIMITS:
        c = generate_copy(BRIEF, platform)
        assert c["description_en"]
        assert c["description_hinglish"]
        assert len(c["bullets"]) == 5
        assert c["seo_keywords"]
        assert c["size_chart"]
