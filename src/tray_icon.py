"""System tray icon generation for TrimmyWin."""

from PIL import Image, ImageDraw


ICON_SIZE = 64


def _draw_scissors(img: Image.Image) -> None:
    """Draw the scissors design onto an RGBA image of any size."""
    size = img.width
    draw = ImageDraw.Draw(img)
    s = size / 64.0  # scale factor relative to the original 64px design

    cx = size / 2.0
    cy = size / 2.0

    blade_width = max(1, round(1 * s))
    handle_width = max(1, round(3 * s))

    # Top blade
    draw.polygon(
        [
            (cx - 2 * s, cy - 4 * s),
            (cx + 20 * s, cy - 22 * s),
            (cx + 24 * s, cy - 18 * s),
            (cx + 2 * s, cy - 2 * s),
        ],
        fill=(220, 220, 220, 255),
        outline=(180, 180, 180, 255),
        width=blade_width,
    )
    # Bottom blade
    draw.polygon(
        [
            (cx - 2 * s, cy + 4 * s),
            (cx + 20 * s, cy + 22 * s),
            (cx + 24 * s, cy + 18 * s),
            (cx + 2 * s, cy + 2 * s),
        ],
        fill=(220, 220, 220, 255),
        outline=(180, 180, 180, 255),
        width=blade_width,
    )

    # Top handle (circle)
    draw.ellipse(
        [(cx - 22 * s, cy - 20 * s), (cx - 4 * s, cy - 2 * s)],
        outline=(220, 220, 220, 255),
        width=handle_width,
    )
    # Bottom handle (circle)
    draw.ellipse(
        [(cx - 22 * s, cy + 2 * s), (cx - 4 * s, cy + 20 * s)],
        outline=(220, 220, 220, 255),
        width=handle_width,
    )

    # Center pivot
    draw.ellipse(
        [
            (cx - 4 * s, cy - 4 * s),
            (cx + 4 * s, cy + 4 * s),
        ],
        fill=(200, 200, 200, 255),
    )


def create_scissors_icon(size: int = ICON_SIZE) -> Image.Image:
    """Generate a scissors icon at the given size."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    _draw_scissors(img)
    return img


def _create_ico_frame(size: int) -> Image.Image:
    """Generate a single .ico frame with a dark background for visibility."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    r = max(2, size // 8)
    draw.rounded_rectangle(
        [(0, 0), (size - 1, size - 1)],
        radius=r,
        fill=(30, 30, 30, 255),
    )
    _draw_scissors(img)
    return img


def generate_ico(output_path: str) -> None:
    """Generate a multi-size .ico file for the application."""
    sizes = [16, 24, 32, 48, 64, 128, 256]
    frames = [_create_ico_frame(s) for s in sizes]
    frames[0].save(
        output_path,
        format="ICO",
        append_images=frames[1:],
        sizes=[(s, s) for s in sizes],
    )
