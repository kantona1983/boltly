"""Pictures for the Windows installer (Inno Setup 6.7, WizardStyle=modern):
  installer/side-*.png   the tall picture on the Welcome and Finished pages (164 x 314 at 100 %)
  installer/small-*.png  the little picture at the top right of the other pages (55 x 55 at 100 %)
Each one in several sizes (100 % .. 250 % screen scaling); Inno Setup picks the best one.
Run once after changing the logo: python assets/make_installer_images.py  (the PNGs are committed)."""
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from make_icons import BOLT, draw as draw_icon

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "installer")
SCALES = (100, 125, 150, 175, 200, 250)
FONT = r"C:\Windows\Fonts\segoeuib.ttf"
FONT_LIGHT = r"C:\Windows\Fonts\segoeui.ttf"


def font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def side(scale):
    w, h = round(164 * scale / 100), round(314 * scale / 100)
    k = w / 164
    img = Image.new("RGBA", (w, h))
    # deep blue -> violet, top to bottom (the logo's colours, darker)
    top, bottom = (24, 32, 92), (78, 28, 140)
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / max(1, h - 1)
        d.line([(0, y), (w, y)], fill=tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)) + (255,))
    # soft light behind the logo
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    cx, cy, r = w / 2, h * 0.34, w * 0.42
    gd.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(120, 110, 255, 120))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(w * 0.16)))
    # a big faint bolt in the bottom corner
    deco = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    bs, bx, by = w * 1.05, w * 0.30, h * 0.56
    ImageDraw.Draw(deco).polygon([(bx + x * bs, by + y * bs) for x, y in BOLT], fill=(255, 255, 255, 16))
    img.alpha_composite(deco)
    # the logo
    s = int(w * 0.50)
    logo = draw_icon(1024).resize((s, s), Image.LANCZOS)
    shadow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle([cx - s / 2, cy - s / 2 + 6 * k, cx + s / 2, cy + s / 2 + 6 * k],
                                             radius=s * 0.23, fill=(0, 0, 0, 120))
    img.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(7 * k)))
    img.alpha_composite(logo, (int(cx - s / 2), int(cy - s / 2)))
    # the name, and a line under it
    d = ImageDraw.Draw(img)
    f = font(FONT, int(26 * k))
    name_y = cy + s / 2 + 18 * k
    bolt_w = d.textlength("Bolt", font=f)
    total = d.textlength("Boltly", font=f)
    x0 = cx - total / 2
    d.text((x0, name_y), "Bolt", font=f, fill=(255, 255, 255, 255))
    d.text((x0 + bolt_w, name_y), "ly", font=f, fill=(255, 205, 40, 255))
    f2 = font(FONT_LIGHT, int(10.5 * k))
    for i, line in enumerate(("Fast download manager", "Files · YouTube · 1800+ sites")):
        tw = d.textlength(line, font=f2)
        d.text((cx - tw / 2, name_y + 38 * k + i * 15 * k), line, font=f2, fill=(205, 208, 240, 230))
    return img.convert("RGB")


def small(scale):
    n = round(55 * scale / 100)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    s = int(n * 0.86)
    img.alpha_composite(draw_icon(1024).resize((s, s), Image.LANCZOS), ((n - s) // 2, (n - s) // 2))
    return img


def main():
    os.makedirs(OUT, exist_ok=True)
    for sc in SCALES:
        side(sc).save(os.path.join(OUT, f"side-{sc}.png"))
        small(sc).save(os.path.join(OUT, f"small-{sc}.png"))
    print("installer images written to", OUT)


if __name__ == "__main__":
    main()
