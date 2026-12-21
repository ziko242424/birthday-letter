from __future__ import annotations

import math
import random
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont


SCALE = 2
WIDTH, HEIGHT = 400, 520
W, H = WIDTH * SCALE, HEIGHT * SCALE
OUT = Path(__file__).resolve().parent / "video"
OUT.mkdir(exist_ok=True)
FONT = ImageFont.truetype(r"C:\Windows\Fonts\consola.ttf", 20)
SMALL = ImageFont.truetype(r"C:\Windows\Fonts\consola.ttf", 18)
random.seed(141222)


def smooth(value: float) -> float:
    value = min(1.0, max(0.0, value))
    return value * value * (3.0 - 2.0 * value)


def coords(box: tuple[float, ...]) -> tuple[int, ...]:
    return tuple(round(value * SCALE) for value in box)


def make_mask(draw_shapes) -> Image.Image:
    mask = Image.new("L", (W, H), 0)
    draw_shapes(ImageDraw.Draw(mask))
    return mask


def make_layer(mask: Image.Image, top, bottom, pattern: str, ink, outline) -> Image.Image:
    base = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(base)
    for y in range(H):
        t = y / H
        shine = 0.9 + 0.12 * math.sin(y * 0.012)
        color = tuple(round((top[c] * (1 - t) + bottom[c] * t) * shine) for c in range(3)) + (255,)
        draw.line((0, y, W, y), fill=color)

    td = ImageDraw.Draw(base)
    for row, y in enumerate(range(8, H, 26)):
        shift = -90 if row % 2 else 0
        for x in range(shift, W + 100, 96):
            tone = max(90, min(210, ink - (row % 3) * 13 + random.randint(-9, 9)))
            td.text((x, y), pattern, font=FONT, fill=(tone, tone - 7, tone - 3, 255))
    base.putalpha(mask)
    return base


def ellipse_mask(boxes: tuple[tuple[float, ...], ...]) -> Image.Image:
    def shapes(draw):
        for box in boxes:
            draw.ellipse(coords(box), fill=255)
    return make_mask(shapes)


def cake_layers():
    plate = make_mask(lambda d: (
        d.polygon([coords((76, 425))[0:2], coords((324, 425))[0:2], coords((299, 466))[0:2], coords((101, 466))[0:2]], fill=255),
        d.ellipse(coords((77, 406, 323, 452)), fill=255),
        d.ellipse(coords((96, 434, 304, 478)), fill=255),
    ))

    lower = make_mask(lambda d: (
        d.rectangle(coords((91, 327, 309, 423)), fill=255),
        d.ellipse(coords((91, 304, 309, 350)), fill=255),
        d.ellipse(coords((91, 400, 309, 446)), fill=255),
    ))
    upper = make_mask(lambda d: (
        d.rectangle(coords((132, 239, 268, 323)), fill=255),
        d.ellipse(coords((132, 216, 268, 262)), fill=255),
        d.ellipse(coords((132, 300, 268, 346)), fill=255),
    ))

    lower_icing = make_mask(lambda d: (
        d.ellipse(coords((88, 299, 312, 355)), fill=255),
        d.rectangle(coords((89, 323, 311, 340)), fill=255),
        *[d.ellipse(coords((x - 10, 329, x + 10, 359)), fill=255) for x in (112, 151, 198, 247, 288)],
    ))
    upper_icing = make_mask(lambda d: (
        d.ellipse(coords((128, 211, 272, 253)), fill=255),
        d.rectangle(coords((130, 230, 270, 245)), fill=255),
        *[d.ellipse(coords((x - 8, 235, x + 8, 257)), fill=255) for x in (151, 187, 223, 257)],
    ))

    decor = make_mask(lambda d: (
        *[d.ellipse(coords((x - 12, 263, x + 12, 287)), fill=255) for x in (157, 200, 243)],
        *[d.ellipse(coords((x - 5, 270, x + 5, 280)), fill=255) for x in (157, 200, 243)],
        *[d.ellipse(coords((x, y, x + 5, y + 5)), fill=255) for x, y in ((115, 370), (140, 383), (173, 363), (222, 379), (263, 362), (285, 389), (149, 320), (245, 316))],
    ))
    candle = make_mask(lambda d: (
        d.rounded_rectangle(coords((190, 139, 210, 239)), radius=5 * SCALE, fill=255),
    ))

    return [
        make_layer(plate, (226, 190, 139), (110, 75, 68), "plate[]()", 112, (255, 211, 150)),
        make_layer(lower, (246, 190, 166), (133, 53, 79), "cake()=pink", 116, (255, 180, 168)),
        make_layer(upper, (255, 221, 186), (183, 75, 98), "layer{}cake", 128, (255, 204, 178)),
        make_layer(lower_icing, (255, 239, 204), (221, 145, 145), "cream{}*", 150, (255, 219, 172)),
        make_layer(upper_icing, (255, 246, 219), (231, 162, 163), "icing()**", 150, (255, 229, 188)),
        make_layer(decor, (255, 220, 152), (219, 104, 127), "sweet*()", 125, (255, 231, 189)),
        make_layer(candle, (255, 247, 220), (215, 103, 127), "candle[]", 125, (255, 218, 161)),
    ]


def background(seconds: float) -> Image.Image:
    canvas = Image.new("RGBA", (W, H), (4, 4, 6, 255))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    power = round(18 + 44 * smooth(seconds / 3.2))
    gd.ellipse(coords((75, 160, 325, 500)), fill=(255, 153, 74, power))
    glow = glow.filter(ImageFilter.GaussianBlur(70 * SCALE))
    canvas.alpha_composite(glow)

    rays = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    rd = ImageDraw.Draw(rays)
    opacity = round(20 + 40 * smooth(seconds / 3.5))
    for offset in (-210, -110, -10, 95):
        rd.polygon([coords((offset, 0))[0:2], coords((offset + 52, 0))[0:2], coords((255 + offset * .15, 390))[0:2], coords((205 + offset * .15, 390))[0:2]], fill=(255, 190, 119, opacity))
    rays = rays.filter(ImageFilter.GaussianBlur(20 * SCALE))
    canvas.alpha_composite(rays)
    return canvas


def reveal(layer: Image.Image, progress: float) -> Image.Image:
    progress = smooth(progress)
    alpha = layer.getchannel("A")
    mask = Image.new("L", (W, H), 0)
    cut = H - round(H * progress)
    ImageDraw.Draw(mask).rectangle((0, cut, W, H), fill=255)
    layer = layer.copy()
    layer.putalpha(ImageChops.multiply(alpha, mask))
    return layer


def draw_frame(seconds: float, layers: list[Image.Image]) -> Image.Image:
    canvas = background(seconds)
    timings = ((0.05, .95), (.38, 1.75), (.95, 2.42), (1.42, 2.66), (1.85, 2.92), (2.18, 3.35), (2.30, 3.52))
    for layer, (start, end) in zip(layers, timings):
        canvas.alpha_composite(reveal(layer, (seconds - start) / (end - start)))

    # A few warm code-like sparks sweep inward as each tier assembles.
    particles = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pd = ImageDraw.Draw(particles)
    for i in range(56):
        delay = (i % 14) * .075
        progress = smooth((seconds - delay) / 3.75)
        angle = i * 2.399 + seconds * .32
        start_x = 200 + math.cos(angle) * (165 + (i % 4) * 11)
        start_y = 325 + math.sin(angle) * (185 + (i % 3) * 12)
        end_x = 200 + math.cos(angle * 1.5) * (42 + i % 48)
        end_y = 334 + math.sin(angle * 1.5) * (65 + i % 70)
        x = (start_x * (1 - progress) + end_x * progress) * SCALE
        y = (start_y * (1 - progress) + end_y * progress) * SCALE
        alpha = round(205 * (1 - progress) * smooth((seconds - delay) / .25))
        if alpha > 3:
            shade = (255, 204 + i % 35, 144 + i % 62, alpha)
            pd.text((round(x), round(y)), (".*+"[i % 3] if i % 3 else "cake()"), font=SMALL, fill=shade)
    canvas.alpha_composite(particles)

    # Fine luminous dust carries the warm, grainy finish of the reference.
    dust = ImageDraw.Draw(canvas)
    for i in range(35):
        x = (i * 83 + 17) % W
        y = (i * 137 + round(seconds * (18 + i % 11) * SCALE)) % H
        twinkle = .25 + .75 * abs(math.sin(seconds * 2.2 + i))
        alpha = round(150 * twinkle * smooth(seconds / 1.3))
        dust.text((x, y), ".+*"[i % 3], font=SMALL, fill=(255, 215, 162, alpha))
    return canvas.convert("RGB").resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS)


def main() -> None:
    layers = cake_layers()
    frames = [draw_frame(min(i / 10, 4.4), layers) for i in range(45)]
    OUT.mkdir(exist_ok=True)
    frames[0].save(OUT / "cake_ascii.webp", format="WEBP", save_all=True,
                   append_images=frames[1:], duration=100, loop=1, quality=91, method=5)
    frames[-1].save(OUT / "cake_ascii_final.png", format="PNG", optimize=True)
    print(f"Rendered {len(frames)} frames: {OUT / 'cake_ascii.webp'}")
    print(f"Final frame: {OUT / 'cake_ascii_final.png'}")


if __name__ == "__main__":
    main()
