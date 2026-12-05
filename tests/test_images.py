from pathlib import Path
from desi_launch.images import average_hash, blur_score, hamming_distance, is_duplicate, mean_brightness, prepare_image, process_photos

SAMPLES = Path(__file__).resolve().parents[1] / "examples" / "sample-photos"


def test_ahash_stable_and_hex():
    h = average_hash(SAMPLES / "tee-black.png")
    assert len(h) == 16
    assert h == average_hash(SAMPLES / "tee-black.png")


def test_different_images_different_hash():
    assert hamming_distance(
        average_hash(SAMPLES / "tee-black.png"),
        average_hash(SAMPLES / "tee-white.png"),
    ) > 0


def test_prepare_image_square(tmp_path):
    out = prepare_image(SAMPLES / "tee-black.png", tmp_path / "out.jpg", 1000)
    from PIL import Image
    assert Image.open(out["dest"]).size == (1000, 1000)


def test_black_vs_white_tee_not_duplicates():
    # Same shape, different colour: aHash alone says close (hamming 2),
    # brightness must stop the false duplicate.
    a, b = SAMPLES / "tee-black.png", SAMPLES / "tee-white.png"
    assert is_duplicate(average_hash(a), average_hash(b), mean_brightness(a), mean_brightness(b)) is False
    assert is_duplicate(average_hash(a), average_hash(a), mean_brightness(a), mean_brightness(a)) is True


def test_process_photos_manifest(tmp_path):
    m = process_photos(["examples/sample-photos/tee-black.png"], tmp_path, base_dir=Path(__file__).resolve().parents[1])
    assert m["photos"][0]["exists"] is True
    assert "shopify" in m["photos"][0]["outputs"]
    assert (tmp_path / "manifest.json").exists()
