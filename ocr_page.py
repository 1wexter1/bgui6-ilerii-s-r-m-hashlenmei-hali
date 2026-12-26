from pathlib import Path
import sys
import pymupdf


def recognize(path, number):
    with pymupdf.open(path) as doc:
        page = doc[number - 1]
        rect = page.rect
        scale = min(2.5, 2700 / max(rect.width, rect.height, 1))
        pix = page.get_pixmap(matrix=pymupdf.Matrix(scale,scale), colorspace=pymupdf.csRGB, alpha=False)
        raw = pix.pdfocr_tobytes(language='tur', tessdata=str(Path(__file__).with_name('tessdata')))
    with pymupdf.open(stream=raw, filetype='pdf') as result:
        return result[0].get_text('text',sort=True).strip()[:60000]


if __name__ == '__main__':
    sys.stdout.buffer.write(recognize(sys.argv[1],int(sys.argv[2])).encode('utf-8'))
