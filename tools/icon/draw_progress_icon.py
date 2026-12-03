from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw

REPO = Path(__file__).resolve().parents[2]
DEFAULT_ICO = REPO / "src" / "claude_tracker" / "assets" / "ClaudeTracker.ico"
ICO_SIZES = (16, 24, 32, 48, 64, 128, 256)
SMALL_SIZES = (16, 24)
SUPERSAMPLE = 4
FILLS = (0.45, 0.72, 1.0)
PREVIEW_SIZES = (256, 64, 48, 32, 24, 16)


@dataclass(frozen=True)
class Variant:
    name: str
    background_top: str
    background_bottom: str
    track: tuple[int, int, int, int]
    fill_start: str
    fill_end: str
    done: str
    knob: bool


VARIANTS = {
    "a": Variant("a", "#2B3350", "#121626", (255, 255, 255, 30), "#38BDF8", "#6366F1", "#34D399", False),
    "b": Variant("b", "#2A2420", "#120F0D", (255, 255, 255, 28), "#FBBF24", "#F97316", "#F97316", True),
    "c": Variant("c", "#F4F6FB", "#DCE2EE", (20, 30, 60, 28), "#2563EB", "#7C3AED", "#059669", False),
}


def hex_rgb(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    return tuple(int(value[index:index + 2], 16) for index in (0, 2, 4))


def mix(start: str, end: str, amount: float) -> tuple[int, int, int, int]:
    first, second = hex_rgb(start), hex_rgb(end)
    return (*(round(a + (b - a) * amount) for a, b in zip(first, second)), 255)


def vertical_gradient(size: int, top: str, bottom: str) -> Image.Image:
    image = Image.new("RGBA", (size, size))
    draw = ImageDraw.Draw(image)
    for y in range(size):
        draw.line([(0, y), (size, y)], fill=mix(top, bottom, y / max(1, size - 1)))
    return image


def horizontal_gradient(width: int, height: int, start: str, end: str) -> Image.Image:
    image = Image.new("RGBA", (width, height))
    draw = ImageDraw.Draw(image)
    for x in range(width):
        draw.line([(x, 0), (x, height)], fill=mix(start, end, x / max(1, width - 1)))
    return image


def rounded_mask(width: int, height: int, radius: int) -> Image.Image:
    mask = Image.new("L", (width, height), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, width - 1, height - 1], radius=radius, fill=255)
    return mask


def paste_rounded(canvas: Image.Image, fill: Image.Image, box: tuple[int, int, int, int], radius: int) -> None:
    left, top, right, bottom = box
    width, height = right - left, bottom - top
    if width <= 0 or height <= 0:
        return
    canvas.alpha_composite(
        Image.composite(fill.resize((width, height)), Image.new("RGBA", (width, height)), rounded_mask(width, height, radius)),
        (left, top),
    )


def draw_large(variant: Variant, size: int) -> Image.Image:
    scale = size * SUPERSAMPLE / 256
    full = round(256 * scale)
    canvas = Image.new("RGBA", (full, full))
    margin = round(8 * scale)
    plate = full - 2 * margin
    paste_rounded(
        canvas,
        vertical_gradient(plate, variant.background_top, variant.background_bottom),
        (margin, margin, margin + plate, margin + plate),
        round(52 * scale),
    )
    left, right = round(50 * scale), round(206 * scale)
    bar, gap = round(32 * scale), round(20 * scale)
    top = (full - (3 * bar + 2 * gap)) // 2
    radius = bar // 2
    for index, amount in enumerate(FILLS):
        y = top + index * (bar + gap)
        track = Image.new("RGBA", (right - left, bar), variant.track)
        paste_rounded(canvas, track, (left, y, right, y + bar), radius)
        end = left + max(bar, round((right - left) * amount))
        if amount >= 1.0:
            fill = Image.new("RGBA", (end - left, bar), hex_rgb(variant.done) + (255,))
        else:
            fill = horizontal_gradient(end - left, bar, variant.fill_start, variant.fill_end)
        paste_rounded(canvas, fill, (left, y, end, y + bar), radius)
        if variant.knob and amount < 1.0:
            knob = round(bar * 1.3)
            cx, cy = end - bar // 2, y + bar // 2
            ImageDraw.Draw(canvas).ellipse(
                [cx - knob // 2, cy - knob // 2, cx + knob // 2, cy + knob // 2], fill=(255, 255, 255, 255)
            )
    return canvas.convert("RGBa").resize((size, size), Image.BOX).convert("RGBA")


def draw_small(variant: Variant, size: int) -> Image.Image:
    canvas = Image.new("RGBA", (size, size))
    draw = ImageDraw.Draw(canvas)
    radius = 3 if size == 16 else 5
    background = vertical_gradient(size, variant.background_top, variant.background_bottom)
    canvas.paste(background, (0, 0), rounded_mask(size, size, radius))
    bar = 2 if size == 16 else 3
    gap = 2 if size == 16 else 3
    left, right = (3, 13) if size == 16 else (4, 20)
    top = (size - (3 * bar + 2 * gap)) // 2
    for index, amount in enumerate(FILLS):
        y = top + index * (bar + gap)
        draw.rectangle([left, y, right - 1, y + bar - 1], fill=variant.track)
        end = left + max(2, round((right - left) * amount))
        colour = hex_rgb(variant.done) + (255,) if amount >= 1.0 else mix(variant.fill_start, variant.fill_end, amount)
        draw.rectangle([left, y, end - 1, y + bar - 1], fill=colour)
    return canvas


def render(variant: Variant, size: int) -> Image.Image:
    return draw_small(variant, size) if size in SMALL_SIZES else draw_large(variant, size)


def write_ico(variant: Variant, out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    images = [render(variant, size) for size in ICO_SIZES]
    images[-1].save(out, format="ICO", sizes=[(size, size) for size in ICO_SIZES], append_images=images[:-1], bitmap_format="bmp")


def write_preview(names: list[str], out: Path) -> None:
    pad = 24
    zoom = 4
    row_height = 256 + 2 * pad
    widths = [256] + [size * zoom for size in PREVIEW_SIZES[1:]]
    sheet = Image.new("RGBA", (sum(widths) + pad * (len(widths) + 1), row_height * len(names)), (128, 128, 128, 255))
    for row, name in enumerate(names):
        x = pad
        for size, width in zip(PREVIEW_SIZES, widths):
            image = render(VARIANTS[name], size)
            if size != 256:
                image = image.resize((width, width), Image.NEAREST)
            sheet.alpha_composite(image, (x, row * row_height + pad + (256 - width) // 2))
            x += width + pad
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Draw the ClaudeTracker progress-bars icon as a multi-size .ico.")
    parser.add_argument("--variant", choices=sorted(VARIANTS), default="a", help="colour variant for the .ico")
    parser.add_argument("--out", type=Path, default=DEFAULT_ICO, help="where to write the .ico")
    parser.add_argument("--preview", type=Path, help="write a PNG sheet of every variant at 256-16 px (small sizes zoomed 4x) and stop")
    args = parser.parse_args(argv)
    if args.preview is not None:
        write_preview(sorted(VARIANTS), args.preview)
        print(args.preview)
        return 0
    write_ico(VARIANTS[args.variant], args.out)
    print(args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
