"""Original Wii-feel pointing-hand cursor (not a Nintendo asset).
Simple, flat, youthful white hand: index up, other fingers curled compactly.
No wrinkles, knuckle lines, cuff, glove seams, or player-number mark.
Crisp thin dark outline + soft drop shadow.
"""
from PIL import Image, ImageDraw, ImageFilter

W, H = 40, 48
S = 8
HX, HY = 14, 3

def flat_fill(draw, fill):
    d = draw
    def P(pts):
        return [(x * S, y * S) for x, y in pts]
    def C(cx, cy, r):
        d.ellipse([(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S], fill=fill)
    def E(cx, cy, rx, ry):
        d.ellipse([(cx - rx) * S, (cy - ry) * S, (cx + rx) * S, (cy + ry) * S], fill=fill)
    def RR(x0, y0, x1, y1, r):
        d.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], radius=r * S, fill=fill)
    def cap(x0, y0, x1, y1):
        r = (x1 - x0) / 2.0
        cx = (x0 + x1) / 2.0
        C(cx, y0 + r, r)
        C(cx, y1 - r, r)
        d.rectangle([x0 * S, (y0 + r) * S, x1 * S, (y1 - r) * S], fill=fill)

    # --- Palm first (wide rounded body, almost rectangular, no pointed wrist) ---
    # wider at the bottom so it reads as a hand/wrist, not a teardrop
    RR(9.6, 21.2, 24.6, 38.0, 6.2)
    E(17.1, 35.6, 7.4, 5.0)  # wide rounded heel, not a point

    # --- Index: slender, slightly tapered, friendly rounded tip ---
    cap(11.55, 2.25, 16.25, 22.4)
    # slightly fuller rounded tip (youthful, not a blunt stick)
    C(13.90, 4.70, 2.70)

    # --- Curled fingers: compact fist to the right of the index ---
    # three overlapping circles along a gentle arc, kept as a single mass
    # but with a soft scalloped top so it reads as fingers, not a kidney bean
    C(18.8, 20.2, 3.70)   # inner, tucked against the index
    C(23.0, 19.3, 3.95)   # middle, slightly higher
    C(27.0, 20.6, 3.85)   # outer
    # solid under-fill so there are no holes between fingers
    RR(17.0, 20.0, 29.2, 29.6, 4.2)
    C(22.6, 27.6, 4.6)

    # tight webbing at the base of the index (keeps a crisp inner corner
    # on the RIGHT of the index, where it meets the fist)
    C(14.0, 21.6, 3.05)

    # --- Thumb: short vertical-ish oval on the left, mid-palm ---
    E(8.35, 26.8, 3.70, 4.55)
    d.polygon(P([
        (7.4, 23.2), (12.0, 22.8), (12.4, 30.4), (7.0, 30.0),
    ]), fill=fill)
    C(8.5, 29.8, 3.15)
    C(11.2, 32.4, 4.2)   # smooth the thumb / lower-palm join
    C(10.4, 35.6, 3.4)


def mask_from(fn):
    im = Image.new("L", (W * S, H * S), 0)
    fn(ImageDraw.Draw(im))
    return im

body = mask_from(lambda d: flat_fill(d, 255))

def dilate(m, px):
    k = int(round(px * S)) * 2 + 1
    if k < 1:
        k = 1
    if k % 2 == 0:
        k += 1
    return m.filter(ImageFilter.MaxFilter(k))

def smooth_bin(m, blur=0.20, thr=128):
    return m.filter(ImageFilter.GaussianBlur(blur * S)).point(lambda v: 255 if v > thr else 0)

outline = smooth_bin(dilate(body, 0.95), 0.18, 130)

shadow_src = dilate(body, 0.35).filter(ImageFilter.GaussianBlur(1.15 * S))
shadow = shadow_src.transform(
    shadow_src.size, Image.AFFINE, (1, 0, -int(1.4 * S), 0, 1, -int(1.9 * S))
).point(lambda v: int(min(255, v * 0.46)))

canvas = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
sh_layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
sh_layer.putalpha(shadow)
canvas = Image.alpha_composite(canvas, sh_layer)

ol = Image.new("RGBA", canvas.size, (24, 28, 34, 255))
ol.putalpha(outline)
canvas = Image.alpha_composite(canvas, ol)

fill = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
gd = ImageDraw.Draw(fill)
for y in range(H * S):
    t = y / (H * S)
    c = int(255 - 6 * max(0, (t - 0.16) / 0.84))
    gd.line([(0, y), (W * S, y)], fill=(c, c, min(255, c + 2), 255))
fill.putalpha(body)
canvas = Image.alpha_composite(canvas, fill)

out = canvas.resize((W, H), Image.LANCZOS)
out.save("/workspace/cursor-wii/cursor_v2.png")

def prev(bg, scale=8):
    im = Image.new("RGBA", (W, H), bg)
    im = Image.alpha_composite(im, out)
    return im.resize((W * scale, H * scale), Image.NEAREST)

sheet = Image.new("RGBA", (W * 8 * 4 + 50, H * 8 + 20), (40, 40, 40, 255))
for i, bg in enumerate([
    (0x0e, 0x0e, 0x10, 255),
    (0x18, 0x14, 0x2a, 255),
    (0xEE, 0xEE, 0xEE, 255),
    (0x53, 0xFC, 0x18, 255),
]):
    sheet.paste(prev(bg), (10 + i * (W * 8 + 10), 10))
sheet.convert("RGB").save("/workspace/cursor-wii/preview-v2-zoom.png")

a = out.split()[3]
rows = [y for y in range(H) if max(a.getpixel((x, y)) for x in range(W)) > 24]
cols = [x for x in range(W) if max(a.getpixel((x, y)) for y in range(H)) > 24]
print("opaque bbox x", cols[0], cols[-1], "y", rows[0], rows[-1],
      "size", cols[-1]-cols[0]+1, "x", rows[-1]-rows[0]+1)

px = out.load()
HX, HY = 14, 3
for y in range(H):
    xs = [x for x in range(W) if px[x, y][3] > 180 and px[x, y][0] > 200]
    if xs:
        print("first white row", y, "xs", xs, "mid", (xs[0]+xs[-1]) // 2)
        HX, HY = (xs[0] + xs[-1]) // 2, y
        break
for y in range(H):
    xs = [x for x in range(W) if a.getpixel((x, y)) > 40]
    if xs:
        print("first aa row", y, "xs", xs)
        break
print("HOTSPOT", HX, HY)

with open("/workspace/cursor-wii/cursor_wii_v2.c", "w") as f:
    f.write(
        "/* Original pointing-hand cursor inspired by the general feel of a Wii pointer\n"
        "   (not a Nintendo asset). %dx%d ARGB8888, hotspot (fingertip) at (%d,%d).\n"
        "   Generated with tools/gen_cursor.py. */\n" % (W, H, HX, HY)
    )
    f.write("#include <gctypes.h>\n")
    f.write(
        "const int cursor_wii_w = %d, cursor_wii_h = %d, cursor_wii_hx = %d, cursor_wii_hy = %d;\n"
        % (W, H, HX, HY)
    )
    f.write("const u32 cursor_wii_argb[%d*%d] = {\n" % (W, H))
    for y in range(H):
        f.write(
            "    "
            + ",".join(
                "0x%02X%02X%02X%02X" % (px[x, y][3], px[x, y][0], px[x, y][1], px[x, y][2])
                for x in range(W)
            )
            + ",\n"
        )
    f.write("};\n")
