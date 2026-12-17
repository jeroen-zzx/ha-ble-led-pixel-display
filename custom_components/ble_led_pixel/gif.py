"""Animated GIFs the panel plays right.

The panel's firmware draws every GIF frame whole and uses only the GIF's
first (global) colour table. Pillow by default stores only the part of a
frame that changed and gives each frame its own colour table; on the
panel a walking duck then became an orange trail, and a scrolling text in
several colours can show the wrong ones.

Every animation the integration makes goes through save_gif: walking
animals (walkers.py), transitions (transitions.py), scrolling and blinking
layouts (device/composer.py) and the pieces of a group (group_span.py).
They are then sent to the panel byte for byte (``as_is`` in
device/image.py), because pypixelcolor would re-encode them frame by
frame, each with its own colour table again.
"""
from __future__ import annotations

import io

from PIL import Image


def save_gif(
    frames: list[Image.Image], durations: list[int], *, colors: int = 256, loop: int = 0,
) -> bytes:
    """Frames as a GIF with whole frames and one shared colour table."""
    rgb = [f.convert("RGB") for f in frames]
    width, height = rgb[0].size
    strip = Image.new("RGB", (width, height * len(rgb)))
    for i, frame in enumerate(rgb):
        strip.paste(frame, (0, i * height))
    palette = strip.quantize(
        colors=max(2, min(256, colors)), method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE,
    )
    indexed = [f.quantize(palette=palette, dither=Image.Dither.NONE) for f in rgb]
    # Only as many colours as the frames use: a smaller table, fewer bytes
    # over Bluetooth.
    used = max(max(f.getdata()) for f in indexed) + 1
    out = io.BytesIO()
    indexed[0].save(
        out, format="GIF", save_all=True, append_images=indexed[1:],
        duration=durations if len(indexed) > 1 else durations[0], loop=loop,
        disposal=2, optimize=False,
        # Handing Pillow the palette is what keeps it from adding a colour
        # table per frame; disposal=2 makes it write every frame whole.
        palette=bytes(palette.getpalette()[: 3 * used]),
    )
    return out.getvalue()


def size_of(data: bytes) -> tuple[int, int] | None:
    """(width, height) of a GIF from its header, or None if it is no GIF."""
    if len(data) < 10 or data[:3] != b"GIF":
        return None
    return int.from_bytes(data[6:8], "little"), int.from_bytes(data[8:10], "little")
