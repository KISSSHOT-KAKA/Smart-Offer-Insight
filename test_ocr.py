import sys
from pathlib import Path

from paddleocr import PaddleOCR


def main():
    if len(sys.argv) < 2:
        print("Usage: python test_ocr.py <image_path>")
        return

    image_path = Path(sys.argv[1])
    if not image_path.exists():
        raise FileNotFoundError(f"Image file not found: {image_path}")

    ocr = PaddleOCR(use_textline_orientation=True, lang="ch")
    result = ocr.ocr(str(image_path), cls=True)

    if not result or result[0] is None:
        print("No text detected.")
        return

    for line in result[0]:
        print(line[1][0])


if __name__ == "__main__":
    main()