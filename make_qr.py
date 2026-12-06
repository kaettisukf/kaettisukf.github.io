"""Make branded QR codes for https://kaettisukf.github.io

Writes to qr/:
  qr-square.png   1200x1200  QR only (avatar in the middle) - for clip end cards, posts
  qr-poster.png   2160x2700  4:5 poster in the ไอ เอฟ orange style - print for the shop counter
Run: py -3 make_qr.py
"""
from pathlib import Path

import qrcode
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from qrcode.image.styledpil import StyledPilImage
from qrcode.image.styles.colormasks import SolidFillColorMask
from qrcode.image.styles.moduledrawers.pil import RoundedModuleDrawer

URL = "https://kaettisukf.github.io"
HERE = Path(__file__).parent
OUT = HERE / "qr"
FONT = Path.home() / ".claude/skills/aefcom/assets/fonts/Kanit-ExtraBold.ttf"
INK, YEL, ORG, RED = (26, 11, 6), (255, 210, 31), (255, 138, 0), (232, 64, 28)


def circle(img, size, ring=0, ring_col=ORG):
    img = img.convert("RGB").resize((size, size), Image.LANCZOS)
    m = Image.new("L", (size, size)); ImageDraw.Draw(m).ellipse((0, 0, size - 1, size - 1), fill=255)
    out = Image.new("RGBA", (size + ring * 2,) * 2, (0, 0, 0, 0))
    if ring:
        ImageDraw.Draw(out).ellipse((0, 0, size + ring * 2 - 1, size + ring * 2 - 1), fill=ring_col + (255,))
    out.paste(img, (ring, ring), m)
    return out


def qr_image(px):
    q = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_H, box_size=20, border=2)
    q.add_data(URL); q.make(fit=True)
    img = q.make_image(image_factory=StyledPilImage, module_drawer=RoundedModuleDrawer(),
                       color_mask=SolidFillColorMask(back_color=(255, 255, 255), front_color=INK)).convert("RGBA")
    img = img.resize((px, px), Image.NEAREST)
    # avatar in the middle: about 22% of the code, safe with error correction H (30%)
    a = int(px * 0.20); ring = max(6, px // 90)
    av = circle(Image.open(HERE / "avatar.jpg"), a, ring)
    pad = Image.new("RGBA", (a + ring * 2 + px // 40,) * 2, (0, 0, 0, 0))
    ImageDraw.Draw(pad).ellipse((0, 0, pad.width - 1, pad.height - 1), fill=(255, 255, 255, 255))
    img.alpha_composite(pad, ((px - pad.width) // 2,) * 2)
    img.alpha_composite(av, ((px - av.width) // 2,) * 2)
    return img


def text(d, xy, s, size, fill, stroke=0, anchor="mm"):
    f = ImageFont.truetype(str(FONT), size)
    d.text(xy, s, font=f, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=INK)


def poster():
    W, H = 2160, 2700
    bg = Image.new("RGB", (W, H), RED)
    # radial orange glow + rings, like the page
    glow = Image.new("L", (W, H)); g = ImageDraw.Draw(glow)
    for i in range(60, 0, -1):
        r = i * 45; g.ellipse((W / 2 - r, 300 - r, W / 2 + r, 300 + r), fill=int(255 * (1 - i / 60) ** 1.4))
    bg = Image.composite(Image.new("RGB", (W, H), (255, 120, 30)), bg, glow.filter(ImageFilter.GaussianBlur(60)))
    dark = Image.new("L", (W, H)); ImageDraw.Draw(dark).rectangle((0, 0, W, H), fill=0)
    for y in range(H):
        ImageDraw.Draw(dark).line((0, y, W, y), fill=int(150 * max(0, (y - 1300) / (H - 1300)) ** 1.2))
    bg = Image.composite(Image.new("RGB", (W, H), (58, 7, 2)), bg, dark)
    d = ImageDraw.Draw(bg)
    for r in range(260, 2600, 120):
        d.ellipse((W / 2 - r, 330 - r, W / 2 + r, 330 + r), outline=(255, 190, 140), width=3)
    bg = bg.convert("RGBA")
    av = circle(Image.open(HERE / "avatar.jpg"), 420, 22, YEL)
    bg.alpha_composite(av, ((W - av.width) // 2, 120))
    d = ImageDraw.Draw(bg)
    text(d, (W / 2, 720), "สแกนติดตาม ไอ เอฟ", 168, (255, 255, 255), 10)
    text(d, (W / 2, 880), "คลิปไวรัล • เกมดัง • การ์ตูนฮีโร่บ้านนอก", 74, YEL, 6)
    # white card with the code
    cs = 1240; cx, cy = (W - cs) // 2, 1000
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((cx, cy + 30, cx + cs, cy + cs + 30), 70, fill=(0, 0, 0, 150))
    bg.alpha_composite(sh.filter(ImageFilter.GaussianBlur(30)))
    d = ImageDraw.Draw(bg)
    d.rounded_rectangle((cx - 14, cy - 14, cx + cs + 14, cy + cs + 14), 84, fill=YEL)
    d.rounded_rectangle((cx, cy, cx + cs, cy + cs), 70, fill=(255, 255, 255))
    q = qr_image(cs - 120)
    bg.alpha_composite(q, (cx + 60, cy + 60))
    d = ImageDraw.Draw(bg)
    text(d, (W / 2, 2400), "kaettisukf.github.io", 110, (255, 255, 255), 8)
    text(d, (W / 2, 2560), "TikTok • YouTube • Facebook • Instagram • LINE", 66, YEL, 5)
    return bg.convert("RGB")


def main():
    OUT.mkdir(exist_ok=True)
    sq = Image.new("RGBA", (1200, 1200), (255, 255, 255, 255))
    sq.alpha_composite(qr_image(1200))
    sq.convert("RGB").save(OUT / "qr-square.png")
    poster().save(OUT / "qr-poster.png")
    print("wrote", *(p.name for p in sorted(OUT.glob("*.png"))))


if __name__ == "__main__":
    main()
