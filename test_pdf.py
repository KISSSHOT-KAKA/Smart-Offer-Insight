import sys
import tempfile
from pathlib import Path

import fitz
from paddleocr import PaddleOCR


def main():
    if len(sys.argv) < 2:
        print("Usage: python test_pdf.py <pdf_path>")
        return

    pdf_path = Path(sys.argv[1])
    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF file not found: {pdf_path}")

    ocr = PaddleOCR(use_textline_orientation=True, lang="ch")

    with fitz.open(str(pdf_path)) as doc, tempfile.TemporaryDirectory() as temp_dir:
        print(f"Opened PDF successfully. Total pages: {doc.page_count}")
        for page_num in range(doc.page_count):
            page = doc[page_num]
            pix = page.get_pixmap(matrix=fitz.Matrix(2.0, 2.0))
            temp_img_path = Path(temp_dir) / f"page_{page_num}.png"
            pix.save(str(temp_img_path))

            print(f"========== OCR page {page_num + 1} ==========")
            result = ocr.ocr(str(temp_img_path), cls=True)
            if result and result[0] is not None:
                for line in result[0]:
                    print(line[1][0])


if __name__ == "__main__":
    main()