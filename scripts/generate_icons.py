#!/usr/bin/env python3
"""
PWA ikonkalarini standart kutubxona (zlib + struct) yordamida generatsiya qiladi.
Tashqi paketlar (Pillow va h.k.) talab qilinmaydi.

Yaratiladigan fayllar:
  icons/icon-192.png
  icons/icon-512.png
  icons/icon-maskable-512.png
  icons/apple-touch-icon-180.png
  icons/favicon-32.png
"""
import os
import zlib
import struct

# Master (yuqori aniqlikdagi) o'lcham — keyin pasaytirib silliqlanadi (anti-aliasing)
MS = 1024


def write_png(path, width, height, rgba):
    """RGBA bytearray ni PNG faylга yozadi (color type 6, 8-bit)."""
    raw = bytearray()
    stride = width * 4
    for y in range(height):
        raw.append(0)  # filter type 0 (None)
        raw.extend(rgba[y * stride:(y + 1) * stride])
    compressed = zlib.compress(bytes(raw), 9)

    def chunk(typ, data):
        out = struct.pack(">I", len(data)) + typ + data
        out += struct.pack(">I", zlib.crc32(typ + data) & 0xffffffff)
        return out

    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")
        f.write(chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)))
        f.write(chunk(b"IDAT", compressed))
        f.write(chunk(b"IEND", b""))


def build_master():
    """Master tasvirni (MS x MS, RGB tuple ro'yxati) chizadi."""
    c1 = (123, 92, 255)   # #7b5cff (binafsha)
    c2 = (245, 87, 108)   # #f5576c (pushti)
    master = [None] * (MS * MS)

    # Diagonal gradient fon (to'liq to'ldirilgan — maskable uchun xavfsiz)
    denom = 2 * (MS - 1)
    for y in range(MS):
        base = y * MS
        for x in range(MS):
            t = (x + y) / denom
            r = int(c1[0] + (c2[0] - c1[0]) * t)
            g = int(c1[1] + (c2[1] - c1[1]) * t)
            b = int(c1[2] + (c2[2] - c1[2]) * t)
            master[base + x] = [r, g, b]

    def rrect(x0, y0, x1, y1, rad, color):
        """To'ldirilgan yumaloq burchakli to'rtburchak (SDF asosida)."""
        ix0, iy0 = int(x0), int(y0)
        ix1, iy1 = int(x1), int(y1)
        rx0, rx1 = x0 + rad, x1 - rad
        ry0, ry1 = y0 + rad, y1 - rad
        r2 = rad * rad
        for y in range(iy0, iy1 + 1):
            cy = ry0 if y < ry0 else (ry1 if y > ry1 else y)
            base = y * MS
            for x in range(ix0, ix1 + 1):
                cx = rx0 if x < rx0 else (rx1 if x > rx1 else x)
                dx = x - cx
                dy = y - cy
                if dx * dx + dy * dy <= r2:
                    master[base + x] = list(color)

    # Kalkulator korpusi (oq, yumaloq)
    bx0 = 0.205 * MS
    by0 = 0.205 * MS
    bx1 = 0.795 * MS
    by1 = 0.795 * MS
    rrect(bx0, by0, bx1, by1, 0.07 * MS, (250, 250, 255))

    pad = 0.045 * MS

    # Ekran (to'q rang)
    dx0 = bx0 + pad
    dy0 = by0 + pad
    dx1 = bx1 - pad
    dy1 = by0 + 0.17 * MS
    rrect(dx0, dy0, dx1, dy1, 0.025 * MS, (43, 39, 80))

    # Tugmalar to'ri (3 x 3)
    gx0 = bx0 + pad
    gx1 = bx1 - pad
    gy0 = dy1 + pad
    gy1 = by1 - pad
    gap = 0.028 * MS
    bw = (gx1 - gx0 - 2 * gap) / 3
    bh = (gy1 - gy0 - 2 * gap) / 3
    brad = 0.02 * MS
    for row in range(3):
        for col in range(3):
            x0 = gx0 + col * (bw + gap)
            y0 = gy0 + row * (bh + gap)
            if row == 2 and col == 2:
                color = (245, 87, 108)   # aksent (pushti)
            elif row == 0:
                color = (123, 92, 255)   # yuqori qator (binafsha)
            else:
                color = (208, 210, 230)  # oddiy tugmalar (kulrang)
            rrect(x0, y0, x0 + bw, y0 + bh, brad, color)

    return master


def resample(master, size):
    """Master tasvirni berilgan o'lchamga maydon-o'rtacha usulida pasaytiradi."""
    out = bytearray(size * size * 4)
    scale = MS / size
    for ty in range(size):
        sy0 = int(ty * scale)
        sy1 = int((ty + 1) * scale)
        if sy1 <= sy0:
            sy1 = sy0 + 1
        for tx in range(size):
            sx0 = int(tx * scale)
            sx1 = int((tx + 1) * scale)
            if sx1 <= sx0:
                sx1 = sx0 + 1
            rs = gs = bs = cnt = 0
            for sy in range(sy0, sy1):
                b = sy * MS
                for sx in range(sx0, sx1):
                    p = master[b + sx]
                    rs += p[0]
                    gs += p[1]
                    bs += p[2]
                    cnt += 1
            idx = (ty * size + tx) * 4
            out[idx] = rs // cnt
            out[idx + 1] = gs // cnt
            out[idx + 2] = bs // cnt
            out[idx + 3] = 255
    return out


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    icons_dir = os.path.join(here, "..", "icons")
    os.makedirs(icons_dir, exist_ok=True)

    print("Master tasvir chizilmoqda...")
    master = build_master()

    targets = {
        "icon-192.png": 192,
        "icon-512.png": 512,
        "icon-maskable-512.png": 512,
        "apple-touch-icon-180.png": 180,
        "favicon-32.png": 32,
    }
    for name, size in targets.items():
        print(f"  {name} ({size}x{size}) yaratilmoqda...")
        data = resample(master, size)
        write_png(os.path.join(icons_dir, name), size, size, data)

    print("Tayyor! Barcha ikonkalar yaratildi.")


if __name__ == "__main__":
    main()
