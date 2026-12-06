"""The equity curve, drawn identically for every aspect ratio.

Only weights change between formats: the 16:9 strip is shorter, so its line,
dots and labels are lighter. Geometry and data logic are shared.
"""

from dataclasses import dataclass

from PIL import Image, ImageDraw

from . import theme


@dataclass(frozen=True)
class EquityStyle:
    glow: int = 10
    width: int = 3
    dot: int = 12
    dot_in: int = 5
    label_size: int = 14
    label_dy: int = 9
    min_points: int = 2
    month_marks: bool = True
    month_size: int = 13
    month_dy: int = 12
    month_offset: int = 4


VERTICAL = EquityStyle(min_points=1, label_size=17, month_size=16, dot=13)

WIDE = EquityStyle(
    glow=8,
    width=2,
    dot=10,
    dot_in=4,
    label_size=11,
    label_dy=7,
    min_points=2,
    month_marks=False,
    month_size=10,
    month_dy=8,
)

_GRADIENTS = {}


def _gradient(size, area):
    key = (size, area)
    if key in _GRADIENTS:
        return _GRADIENTS[key]
    x0, y0, x1, y1 = area
    grad = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(grad)
    for y in range(y0, y1):
        alpha = int(58 * (1 - (y - y0) / max(y1 - y0, 1)))
        draw.line((x0, y, x1, y), fill=(245, 158, 11, alpha))
    _GRADIENTS[key] = grad
    return grad


def draw(img, values, total, area, lo, hi, tick_values, month_stops,
         style=VERTICAL):
    """Draw the closed-trade equity curve into `img` in place.

    `values` is the realized balance at each frame; `total` is the number of
    frames in the full run so the x-axis does not rescale while it grows.
    """
    x0, y0, x1, y1 = area
    base = img.convert("RGBA")

    def y_of(value):
        return y1 - (y1 - y0) * (value - lo) / (hi - lo)

    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw_overlay = ImageDraw.Draw(overlay)

    for value in tick_values:
        y = y_of(value)
        draw_overlay.line((x0, y, x1, y), fill=(30, 38, 50, 190), width=1)
        draw_overlay.text(
            (x0 - 12, y - style.label_dy),
            str(value),
            font=theme.regular(style.label_size),
            fill=(120, 130, 145, 225),
            anchor="rm",
        )

    baseline = y_of(1000)
    for x in range(x0, x1, 26):
        draw_overlay.line(
            (x, baseline, min(x + 13, x1), baseline),
            fill=(120, 130, 145, 150),
            width=2,
        )

    if len(values) > style.min_points:
        points = [
            (x0 + (x1 - x0) * i / max(total - 1, 1), y_of(v))
            for i, v in enumerate(values)
        ]

        mask = Image.new("L", img.size, 0)
        ImageDraw.Draw(mask).polygon(
            points + [(points[-1][0], y1), (x0, y1)], fill=255
        )
        base.alpha_composite(
            Image.composite(
                _gradient(img.size, (x0, y0, x1, y1)),
                Image.new("RGBA", img.size, (0, 0, 0, 0)),
                mask,
            )
        )

        draw_overlay.line(points, fill=(245, 158, 11, 55),
                          width=style.glow, joint="curve")
        draw_overlay.line(points, fill=(245, 158, 11, 255),
                          width=style.width, joint="curve")

        cx, cy = points[-1]
        draw_overlay.ellipse(
            (cx - style.dot, cy - style.dot, cx + style.dot, cy + style.dot),
            fill=(245, 158, 11, 55),
        )
        draw_overlay.ellipse(
            (cx - style.dot_in, cy - style.dot_in,
             cx + style.dot_in, cy + style.dot_in),
            fill=(255, 255, 255, 255),
        )

    base.alpha_composite(overlay)
    img.paste(base, (0, 0))

    draw = ImageDraw.Draw(img)
    for fraction, label in month_stops:
        x = x0 + (x1 - x0) * fraction
        if style.month_marks:
            draw.line(
                (x, y1 + style.month_offset, x, y1 + style.month_offset + 6),
                fill=theme.LINE,
                width=1,
            )
        anchor = "lm" if fraction == 0 else ("rm" if fraction == 1 else "mm")
        draw.text(
            (x, y1 + style.month_dy),
            label,
            font=theme.bold(style.month_size),
            fill=(120, 130, 145),
            anchor=anchor,
        )
