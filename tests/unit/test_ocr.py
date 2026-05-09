from core.ocr.ocr_engine import OCREngine


def test_ocr_engine_missing_file(tmp_path):
    engine = OCREngine()
    assert engine.extract_text(tmp_path / "missing.png") == ""

def test_ocr_engine_empty_or_mock(tmp_path, monkeypatch):
    # Create a dummy image
    img_path = tmp_path / "test.png"

    try:
        from PIL import Image
        img = Image.new('RGB', (60, 30), color='white')
        img.save(img_path)
    except ImportError:
        img_path.write_bytes(b"not an image")

    # If tesseract is actually installed, it might run and return nothing.
    # Otherwise it gracefully handles missing tesseract.
    engine = OCREngine()
    result = engine.extract_text(img_path)
    assert isinstance(result, str)
