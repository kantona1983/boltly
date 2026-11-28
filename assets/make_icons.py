"""Generate Boltly icons: assets/icon.ico, assets/icon.png and extension icons."""
import os

from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
EXT_ICONS = os.path.join(HERE, "..", "extension", "src", "icons")

# lightning bolt, in 0..1 coordinates of the icon
BOLT = [(0.60, 0.07), (0.25, 0.56), (0.46, 0.56), (0.37, 0.93), (0.76, 0.41),
        (0.54, 0.41), (0.68, 0.07)]


def draw(size=1024):
    s = size
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    # diagonal gradient background, rounded square
    grad = Image.new("RGBA", (s, s))
    top, bottom = (59, 91, 255), (147, 51, 234)
    gd = ImageDraw.Draw(grad)
    for i in range(2 * s):
        t = i / (2 * s)
        c = tuple(int(top[k] + (bottom[k] - top[k]) * t) for k in range(3)) + (255,)
        gd.line([(i, 0), (0, i)], fill=c)
    mask = Image.new("L", (s, s), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, s - 1, s - 1], radius=int(s * 0.23), fill=255)
    img.paste(grad, (0, 0), mask)

    k = 0.88  # leave some padding around the bolt
    pts = [((0.5 + (x - 0.5) * k) * s, (0.5 + (y - 0.5) * k) * s) for x, y in BOLT]
    # soft glow behind the bolt
    glow = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    ImageDraw.Draw(glow).polygon(pts, fill=(255, 214, 10, 150))
    glow = glow.filter(ImageFilter.GaussianBlur(s * 0.04))
    img.alpha_composite(Image.composite(glow, Image.new("RGBA", (s, s)), mask))
    # the bolt: yellow with a lighter top half
    bolt = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bolt)
    bd.polygon(pts, fill=(255, 200, 0, 255))
    hi = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    ImageDraw.Draw(hi).polygon(pts, fill=(255, 236, 120, 255))
    half = Image.new("L", (s, s), 0)
    ImageDraw.Draw(half).rectangle([0, 0, s, int(s * 0.47)], fill=255)
    bolt = Image.composite(hi, bolt, half)
    img.alpha_composite(bolt)
    return img


def main():
    big = draw(1024)
    big.resize((256, 256), Image.LANCZOS).save(os.path.join(HERE, "icon.png"))
    big.resize((128, 128), Image.LANCZOS).save(os.path.join(HERE, "..", "ui", "logo.png"))
    # macOS app icon (Boltly.app). macOS icons have a little margin around the shape.
    mac = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    mac.alpha_composite(big.resize((824, 824), Image.LANCZOS), (100, 100))
    mac.save(os.path.join(HERE, "icon.icns"))
    big.resize((256, 256), Image.LANCZOS).save(
        os.path.join(HERE, "icon.ico"),
        sizes=[(16, 16), (20, 20), (24, 24), (32, 32), (40, 40), (48, 48), (64, 64),
               (128, 128), (256, 256)])
    os.makedirs(EXT_ICONS, exist_ok=True)
    for n in (16, 32, 48, 128):
        big.resize((n, n), Image.LANCZOS).save(os.path.join(EXT_ICONS, f"icon{n}.png"))
    print("icons written")


if __name__ == "__main__":
    main()
