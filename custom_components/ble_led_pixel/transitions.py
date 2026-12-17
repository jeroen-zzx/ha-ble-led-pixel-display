"""Transitions between carousel screens, played by the panel itself.

Sending a picture per animation step over Bluetooth would be far too slow.
Instead the step from the old picture to the new one is built here as a
short animated GIF: a dozen quick frames, then the new picture held for a
long time. The panel plays the GIF on its own, so a transition costs one
send, like the screen itself.

Only still pictures get a transition. A screen that is already a GIF
(scrolling or blinking text) would replay the transition every loop, so it
simply appears.

The carousel says which transition to use through a context variable
(``use_transition``), so none of the display actions needs an extra
argument: whatever picture the action sends while the carousel shows a
screen is turned into a transition from what the panel showed before.

The LED Panels page draws the same transitions in its preview
(``www/ble-led-pixel-panel.js``, ``transitionPixel``); keep the two in step.
"""
from __future__ import annotations

import contextlib
import contextvars
import io
import logging
import math
import random
from collections.abc import Iterator
from typing import Any

from PIL import Image

from .wake_effects import level as fill_level

_LOGGER = logging.getLogger(__name__)

TRANSITIONS = (
    "flip",          # a split-flap clock: the top half folds down
    "dissolve",      # pixel by pixel, in a fixed random order
    "rain",          # the new picture falls in, column by column
    "push",          # the new picture pushes the old one out to the left
    "slide_up",      # the new picture slides up over the old one
    "wipe",          # a loading bar from left to right
    "circle",        # a circle growing from the middle
    "fade",          # the old picture fades out, the new one fades in
)
# Besides the transitions themselves.
NONE = "none"
RANDOM = "random"
CHOICES = (NONE, RANDOM, *TRANSITIONS)

FRAMES = 12
FRAME_MS = 80
# GIF frame times are stored in hundredths of a second, at most 65535: the
# new picture is held for ten minutes, longer than any screen stays, so the
# transition plays once.
HOLD_MS = 600_000

_CURRENT: contextvars.ContextVar[dict[str, Any] | None] = contextvars.ContextVar(
    "ble_led_pixel_transition", default=None
)

RGB = tuple[int, int, int]


def pick(name: str | None, rng: random.Random | None = None) -> str | None:
    """The transition to play for a setting: None for 'none' or unknown."""
    if name == RANDOM:
        return (rng or random).choice(TRANSITIONS)
    return name if name in TRANSITIONS else None


@contextlib.contextmanager
def use_transition(name: str | None, accent: RGB | list[int] | None = None) -> Iterator[None]:
    """Pictures sent inside this block get the transition `name`."""
    effect = pick(name)
    token = _CURRENT.set(
        {"effect": effect, "accent": tuple(accent or (255, 255, 255))} if effect else None
    )
    try:
        yield
    finally:
        _CURRENT.reset(token)


def current() -> dict[str, Any] | None:
    return _CURRENT.get()


def _mix(a: RGB, b: RGB, k: float) -> RGB:
    return (
        round(a[0] + (b[0] - a[0]) * k),
        round(a[1] + (b[1] - a[1]) * k),
        round(a[2] + (b[2] - a[2]) * k),
    )


def _dim(c: RGB, k: float) -> RGB:
    return (round(c[0] * k), round(c[1] * k), round(c[2] * k))


def pixel(effect: str, w: int, h: int, x: int, y: int, t: float, old, new, accent: RGB) -> RGB:
    """The colour of pixel (x, y) at moment t (0 = old picture, 1 = new).

    `old` and `new` are pixel accessors: old[x, y] -> (r, g, b).
    """
    if t <= 0:
        return old[x, y]
    if t >= 1:
        return new[x, y]

    if effect in ("wipe", "circle", "dissolve"):
        fill, scale = {
            "wipe": ("left_to_right", w),
            "circle": ("center_out", math.hypot(w / 2, h / 2)),
            "dissolve": ("sparkle", 40.0),
        }[effect]
        k = fill_level(fill, w, h, x, y, t)
        if k <= 0.0:
            return old[x, y]
        # The edge: pixels that switched over within the last pixel and a
        # half (or, for dissolve, are just switching) light up in the accent.
        if k < 1.0 or fill_level(fill, w, h, x, y, t - 1.5 / scale) < 1.0:
            return accent
        return new[x, y]

    if effect == "fade":
        return _dim(old[x, y], 1 - 2 * t) if t < 0.5 else _dim(new[x, y], 2 * t - 1)

    if effect == "push":
        shift = round(t * w)
        sx = x + shift
        return old[sx, y] if sx < w else new[sx - w, y]

    if effect == "slide_up":
        top = round((1 - t) * h)  # where the new picture's top edge is
        return old[x, y] if y < top else new[x, y - top]

    if effect == "rain":
        # Each column starts at its own moment and falls for half the time.
        start = _column_start(x) * 0.5
        local = min(1.0, max(0.0, (t - start) / 0.5))
        gap = round((1 - local) * h)  # rows of the new picture still above the panel
        sy = y + gap
        return new[x, sy] if sy < h else old[x, y]

    if effect == "flip":
        mid = h / 2
        if t < 0.5:
            # The old top half folds down onto the middle line.
            a = t * 2
            if y >= mid:
                return old[x, y]
            flap = (1 - a) * mid
            if y < mid - flap:
                return new[x, y]
            sy = int(mid - (mid - y - 0.5) / max(1 - a, 1e-6))
            return _dim(old[x, min(h - 1, max(0, sy))], 1 - 0.5 * a)
        # The new bottom half unfolds from the middle line.
        b = (t - 0.5) * 2
        if y < mid:
            return new[x, y]
        flap = b * mid
        if y >= mid + flap:
            return old[x, y]
        sy = int(mid + (y + 0.5 - mid) / max(b, 1e-6))
        return _dim(new[x, min(h - 1, max(0, sy))], 0.5 + 0.5 * b)

    return new[x, y]


def _column_start(x: int) -> float:
    """A fixed pseudo-random moment per column, 0..1 (same as the page)."""
    m = 0xFFFFFFFF
    v = (x * 2654435761) & m
    v ^= v >> 15
    v = (v * 2246822519) & m
    v ^= v >> 13
    return (v % 1000) / 1000


def _still(data: bytes, width: int, height: int) -> Image.Image | None:
    """The picture as an RGB image of the panel's size, or None if animated."""
    img = Image.open(io.BytesIO(data))
    if getattr(img, "n_frames", 1) > 1:
        return None
    img = img.convert("RGB")
    if img.size != (width, height):
        img = _cover(img, width, height)
    return img


def _first_frame(data: bytes, width: int, height: int) -> Image.Image:
    img = Image.open(io.BytesIO(data))
    img.seek(0)
    img = img.convert("RGB")
    return img if img.size == (width, height) else _cover(img, width, height)


def _cover(img: Image.Image, width: int, height: int) -> Image.Image:
    """Fill width x height, cropping the middle (like the panel's 'crop')."""
    scale = max(width / img.width, height / img.height)
    resized = img.resize((max(1, round(img.width * scale)), max(1, round(img.height * scale))))
    left, top = (resized.width - width) // 2, (resized.height - height) // 2
    return resized.crop((left, top, left + width, top + height))


def build_gif(
    old: bytes, new: bytes, width: int, height: int, effect: str, accent: RGB = (255, 255, 255),
) -> bytes | None:
    """The transition from `old` to `new` as a GIF, or None when it cannot be one.

    None when the new picture is itself animated, or something cannot be
    read; the caller then sends the new picture as it is.
    """
    try:
        new_img = _still(new, width, height)
        if new_img is None:
            return None
        old_img = _first_frame(old, width, height)
    except Exception as err:  # noqa: BLE001 - a transition is decoration only
        _LOGGER.debug("No transition: %s", err)
        return None

    o, n = old_img.load(), new_img.load()
    accent = tuple(accent)
    frames = []
    for step in range(1, FRAMES + 1):
        t = step / (FRAMES + 1)
        frame = Image.new("RGB", (width, height))
        px = frame.load()
        for y in range(height):
            for x in range(width):
                px[x, y] = pixel(effect, width, height, x, y, t, o, n, accent)
        frames.append(frame)
    frames.append(new_img)

    return save_gif(frames, [FRAME_MS] * FRAMES + [HOLD_MS])


def save_gif(frames: list[Image.Image], durations: list[int]) -> bytes:
    """Frames as a GIF the panel plays right: whole frames, one colour table.

    The panel's firmware only uses the GIF's first (global) colour table
    and draws whole frames. Pillow by default gives each frame its own
    colour table and stores only the part that changed; on the panel a
    walking duck then became an orange trail. So: one palette made from
    all frames together, every frame mapped onto it, and disposal=2 (which
    makes Pillow write each frame whole, as the scrolling text does).
    """
    rgb = [f.convert("RGB") for f in frames]
    width, height = rgb[0].size
    strip = Image.new("RGB", (width, height * len(rgb)))
    for i, frame in enumerate(rgb):
        strip.paste(frame, (0, i * height))
    palette = strip.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    indexed = [f.quantize(palette=palette, dither=Image.Dither.NONE) for f in rgb]
    out = io.BytesIO()
    indexed[0].save(
        out, format="GIF", save_all=True, append_images=indexed[1:],
        duration=durations, loop=0, disposal=2, optimize=False,
        # Handing Pillow the palette is what keeps it from adding a colour
        # table per frame.
        palette=bytes(palette.getpalette()[:768]),
    )
    return out.getvalue()


def transition_for_send(
    old: bytes | None, new: bytes, file_extension: str, width: int, height: int, save_slot: int = 0,
    spec: dict[str, Any] | None = None,
) -> tuple[bytes, str] | None:
    """(GIF, '.gif') when the carousel asked for a transition, else None.

    `spec` is what current() gave: read it on the event loop and pass it
    in. This runs in an executor thread, and a worker thread does not see
    the carousel's context variable.

    Not for pictures saved to a memory slot: those are kept, not shown.
    """
    if not spec or not old or save_slot or not width or not height:
        return None
    gif = build_gif(old, new, width, height, spec["effect"], spec["accent"])
    if gif is None:
        return None
    return gif, ".gif"
