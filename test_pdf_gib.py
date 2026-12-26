"""1 GiB sınırında, belleğe topluca almadan görselli test PDF'si üretir."""
from pathlib import Path


def generate(path: Path, compact=False):
    size = 1024**3
    with path.open('xb') as f:
        offsets = [0]

        def obj(value):
            offsets.append(f.tell())
            f.write(f'{len(offsets)-1} 0 obj\n{value}\nendobj\n'.encode())

        f.write(b'%PDF-1.6\n%\xe2\xe3\xcf\xd3\n')
        obj('<< /Type /Catalog /Pages 2 0 R >>')
        kids = ' '.join(f'{4+i*3} 0 R' for i in range(1000))
        obj(f'<< /Type /Pages /Count 1000 /Kids [{kids}] >>')
        obj('<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>')
        def image(n, i):
            offsets[image_positions[n]] = f.tell()
            f.write((f'{i+2} 0 obj\n<< /Type /XObject /Subtype /Image /Width 500 /Height 715 '
                     '/ColorSpace /DeviceRGB /BitsPerComponent 8 /Length 1072500 >>\nstream\n').encode())
            f.write(bytes([220+n%30,230+n%25,240+n%15])*357500)
            f.write(b'\nendstream\nendobj\n')

        image_positions = []
        for n in range(1000):
            i = 4+n*3
            obj('<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] '
                f'/Resources << /Font << /F 3 0 R >> /XObject << /I {i+2} 0 R >> >> '
                f'/Contents {i+1} 0 R >>')
            text = f'q 595 0 0 842 0 0 cm /I Do Q BT /F 18 Tf 40 700 Td (Sayfa {n+1}) Tj ET'
            obj(f'<< /Length {len(text)} >>\nstream\n{text}\nendstream')
            image_positions.append(len(offsets))
            offsets.append(0)
            if not compact:
                image(n, i)
        if compact:
            for n in range(1000):
                image(n, 4+n*3)
        table = f'xref\n0 {len(offsets)}\n0000000000 65535 f \n'
        table += ''.join(f'{pos:010} 00000 n \n' for pos in offsets[1:])
        table += f'trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n'
        pos = size-len(table)-len('0000000000\n%%EOF\n')
        assert pos > f.tell()
        f.write(b'\n'*(pos-f.tell()))
        f.write((table+f'{pos}\n%%EOF\n').encode())
        assert f.tell() == size

