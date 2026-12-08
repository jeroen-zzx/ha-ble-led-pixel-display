"""How the wake light fills the display: pictures of an effect at a moment.

Each effect gives every pixel a place in the order of lighting up (``rank``,
0 = first, 1 = last). At ``progress`` p a pixel is lit when its rank is below
p, with a soft edge one pixel (or one step) wide, so a fill looks smooth on
a display of only 16 rows.

The LED Panels page draws the same effects in its preview
(``www/ble-led-pixel-panel.js``, ``wakeLevel``); keep the two in step.
"""
from __future__ import annotations

import base64
import io
import math

from PIL import Image

EFFECTS = (
    "instant",        # all at once
    "fade",           # everything together, slowly brighter
    "left_to_right",  # a loading bar
    "right_to_left",
    "bottom_up",      # rising like water
    "center_out",     # a circle growing from the middle
    "outside_in",     # from the edges to the middle
    "sunrise",        # a half circle rising from the bottom
    "sparkle",        # pixel by pixel, in a fixed random order
)

# Lowest level of "fade" once it has started, so the first step is visible.
_FADE_START = 0.03
# How sharp the sparkle is: higher = each pixel switches on quicker.
_SPARKLE_SHARPNESS = 40.0


def _sparkle_rank(x: int, y: int) -> float:
    """A fixed pseudo-random rank per pixel (same formula as the page)."""
    m = 0xFFFFFFFF
    h = (x * 374761393 + y * 668265263) & m
    h = ((h ^ (h >> 13)) * 1274126177) & m
    h ^= h >> 16
    return (h % 10007) / 10007


def level(effect: str, width: int, height: int, x: int, y: int, progress: float) -> float:
    """How lit pixel (x, y) is, 0..1, at progress 0..1."""
    p = min(1.0, max(0.0, progress))
    if effect == "instant":
        return 1.0
    if p <= 0.0:
        return 0.0
    if effect == "fade":
        return max(_FADE_START, p)

    cx, cy = x + 0.5, y + 0.5
    if effect == "left_to_right":
        rank, scale = cx / width, float(width)
    elif effect == "right_to_left":
        rank, scale = (width - cx) / width, float(width)
    elif effect == "bottom_up":
        rank, scale = (height - cy) / height, float(height)
    elif effect in ("center_out", "outside_in"):
        reach = math.hypot(width / 2, height / 2)
        distance = math.hypot(cx - width / 2, cy - height / 2) / reach
        rank = distance if effect == "center_out" else 1.0 - distance
        scale = reach
    elif effect == "sunrise":
        reach = math.hypot(width / 2, height)
        rank, scale = math.hypot(cx - width / 2, cy - height) / reach, reach
    elif effect == "sparkle":
        rank, scale = _sparkle_rank(x, y), _SPARKLE_SHARPNESS
    else:
        return 1.0
    # At p = 1 every pixel is fully lit; at p = 0 none.
    return min(1.0, max(0.0, p * (scale + 1) - rank * scale))


def render(
    effect: str, width: int, height: int, progress: float,
    color: tuple[int, int, int] | list[int], strength: int = 100,
) -> Image.Image:
    """The display at this moment of the effect, in `color` at `strength` %."""
    factor = max(1, min(100, int(strength))) / 100
    r, g, b = (c * factor for c in color)
    img = Image.new("RGB", (width, height))
    pixels = img.load()
    for y in range(height):
        for x in range(width):
            v = level(effect, width, height, x, y, progress)
            pixels[x, y] = (round(r * v), round(g * v), round(b * v))
    return img


def render_png_base64(*args, **kwargs) -> str:
    out = io.BytesIO()
    render(*args, **kwargs).save(out, format="PNG", optimize=True)
    return base64.b64encode(out.getvalue()).decode("ascii")
