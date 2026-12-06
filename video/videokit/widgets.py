"""Small repeated drawing pieces: loss grids, eyebrow labels."""

from PIL import Image, ImageDraw

from . import theme


def loss_grid(img, x, y, count, cols=5, size=66, gap=10, radius=10):
    """One red block per losing trade. Rows grow with the count, so the grid
    is honest for a 5-trade streak as well as a 20-trade one."""
    count = max(0, int(count))
    if count == 0:
        return
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    for i in range(count):
        row, col = divmod(i, cols)
        bx = x + col * (size + gap)
        by = y + row * (size + gap)
        shade = 210 - (i * 3)
        draw.rounded_rectangle(
            (bx, by, bx + size, by + size),
            radius=radius,
            fill=(239, 68, 68, max(shade, 120)),
        )
        draw.rounded_rectangle(
            (bx, by, bx + size, by + size),
            radius=radius,
            outline=(255, 120, 120, 90),
            width=1,
        )
    base = img.convert("RGBA")
    base.alpha_composite(overlay)
    img.paste(base.convert("RGB"), (0, 0))


def eyebrow(draw, label, bar=True, x=56, bar_y=300, text_y=330, size=20):
    if bar:
        draw.rectangle((x, bar_y, x + 80, bar_y + 4), fill=theme.ORANGE)
    draw.text(
        (x, text_y), label, font=theme.bold(size), fill=theme.MUTED
    )
