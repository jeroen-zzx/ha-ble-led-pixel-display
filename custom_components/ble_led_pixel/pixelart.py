"""Turn a photo into pixel art that reads on a small LED panel.

A photo scaled straight down to 64x16 turns into a muddy smear: the panel
has too few pixels for detail, LEDs show dark tones as black, and the 4:1
shape cuts most photos badly. This module does what a person drawing pixel
art would do instead:

1. **Choose the part that matters.** Crop to the panel's shape around the
   busiest region of the photo (most edges and colour), or around a point the
   caller gives, or keep the whole photo with black bars.
2. **Exaggerate.** Raise contrast and saturation before shrinking, so the
   result keeps clear shapes and colours.
3. **Shrink by averaging**, which keeps more of each region's colour than
   resampling filters meant for photos.
4. **Reduce the colours** to a few clear ones -- chosen from the photo, or
   from a fixed palette -- without dithering by default: on an LED panel a
   dither pattern reads as noise, not as an in-between shade.
5. **Clean the blacks.** Pixels darker than a threshold become fully off,
   which is how they would look anyway, but now without flicker or tint.

Everything here is plain Pillow and runs in the executor.
"""
from __future__ import annotations

import io
from dataclasses import dataclass

from PIL import Image, ImageChops, ImageEnhance, ImageFilter, ImageOps

CROP_SMART = "smart"
CROP_CENTER = "center"
CROP_FIT = "fit"
CROP_MODES = [CROP_SMART, CROP_CENTER, CROP_FIT]

PALETTE_ADAPTIVE = "adaptive"
PALETTE_VIVID = "vivid"
PALETTE_GRAYSCALE = "grayscale"
PALETTES = [PALETTE_ADAPTIVE, PALETTE_VIVID, PALETTE_GRAYSCALE]

# Bright, clearly distinct colours that LEDs render well. Black first: it is
# "off", the most common pixel on any panel.
VIVID_PALETTE: tuple[tuple[int, int, int], ...] = (
    (0, 0, 0), (255, 255, 255), (128, 128, 128),
    (255, 0, 0), (255, 96, 0), (255, 200, 0), (255, 255, 0),
    (128, 255, 0), (0, 255, 0), (0, 255, 160), (0, 255, 255),
    (0, 128, 255), (0, 0, 255), (128, 0, 255), (255, 0, 255), (255, 0, 128),
)

# Largest side a photo is analysed at. Plenty for choosing a crop, and keeps
# a 12-megapixel phone picture from taking seconds.
_WORK_SIZE = 512


@dataclass(frozen=True)
class PixelArtOptions:
    """How to convert. The defaults suit a typical photo on a 64x16 panel."""

    crop: str = CROP_SMART
    colors: int = 16
    palette: str = PALETTE_ADAPTIVE
    contrast: float = 1.25
    saturation: float = 1.4
    brightness: float = 1.0
    sharpen: bool = True
    dither: bool = False
    black_point: int = 24
    # Centre of interest as fractions of the photo (0..1); overrides "smart".
    focus_x: float | None = None
    focus_y: float | None = None
    # 1 = the largest part of the photo with the panel's shape; 2 = half as
    # wide and high (closer in), and so on.
    zoom: float = 1.0


def _open(data: bytes) -> Image.Image:
    img = Image.open(io.BytesIO(data))
    img = ImageOps.exif_transpose(img)  # phone photos are often stored rotated
    if img.mode in ("RGBA", "LA", "P"):
        img = img.convert("RGBA")
        background = Image.new("RGBA", img.size, (0, 0, 0, 255))
        img = Image.alpha_composite(background, img)
    return img.convert("RGB")


def _interest_map(img: Image.Image) -> Image.Image:
    """Greyscale map of where the photo has something to show.

    Measured on a small, softened copy: what counts is shapes that survive
    the shrink to panel size, not grain, grass or sensor noise -- at full
    size those produce more edges than the subject does.
    """
    small = img.copy()
    small.thumbnail((96, 96), Image.Resampling.BOX)
    small = small.filter(ImageFilter.GaussianBlur(1))
    # Edges in any colour channel: a red house on green grass is an edge even
    # where its brightness matches. Large even areas -- sky, lawn, a wall --
    # score nothing however colourful they are, so they do not win the crop.
    red, green, blue = (band.filter(ImageFilter.FIND_EDGES) for band in small.split())
    interest = ImageChops.lighter(ImageChops.lighter(red, green), blue)
    return interest.resize(img.size, Image.Resampling.BILINEAR)


def _best_window(
    interest: Image.Image, win_w: int, win_h: int, focus: tuple[float, float] | None
) -> tuple[int, int]:
    """Top-left corner of the crop window holding the most interest.

    The window only moves along the axis where the photo is too long, so this
    is a one-dimensional search over a few dozen candidate positions.
    """
    width, height = interest.size
    if focus is not None:
        fx, fy = focus
        left = round(fx * width - win_w / 2)
        top = round(fy * height - win_h / 2)
        return (
            max(0, min(width - win_w, left)),
            max(0, min(height - win_h, top)),
        )

    span_x, span_y = width - win_w, height - win_h
    steps = 32
    best, best_pos = -1.0, (span_x // 2, span_y // 2)
    for i in range(steps + 1):
        left = round(span_x * i / steps) if span_x > 0 else 0
        top = round(span_y * i / steps) if span_y > 0 else 0
        region = interest.crop((left, top, left + win_w, top + win_h))
        histogram = region.histogram()
        score = sum(value * count for value, count in enumerate(histogram))
        # A slight pull to the centre, so a flat photo is cut in the middle.
        offset = abs(i - steps / 2) / (steps / 2)
        score *= 1.0 - 0.15 * offset
        if score > best:
            best, best_pos = score, (left, top)
        if span_x <= 0 and span_y <= 0:
            break
    return best_pos


def _crop_to_shape(img: Image.Image, width: int, height: int, options: PixelArtOptions) -> Image.Image:
    """Crop to the target's aspect ratio, or pad it (fit)."""
    target_ratio = width / height
    src_w, src_h = img.size

    if options.crop == CROP_FIT:
        scale = min(width / src_w, height / src_h)
        new_w, new_h = max(1, round(src_w * scale)), max(1, round(src_h * scale))
        # Shrink here only to the final size's multiple; averaging happens later.
        canvas = Image.new("RGB", (round(height * target_ratio * 8), height * 8), (0, 0, 0))
        inner = img.resize((new_w * 8, new_h * 8), Image.Resampling.LANCZOS)
        canvas.paste(inner, ((canvas.width - inner.width) // 2, (canvas.height - inner.height) // 2))
        return canvas

    if src_w / src_h > target_ratio:
        win_w, win_h = max(1, round(src_h * target_ratio)), src_h
    else:
        win_w, win_h = src_w, max(1, round(src_w / target_ratio))
    zoom = max(1.0, float(options.zoom or 1.0))
    if zoom > 1.0:
        win_w, win_h = max(1, round(win_w / zoom)), max(1, round(win_h / zoom))

    focus = None
    if options.focus_x is not None or options.focus_y is not None:
        focus = (
            0.5 if options.focus_x is None else min(1.0, max(0.0, options.focus_x)),
            0.5 if options.focus_y is None else min(1.0, max(0.0, options.focus_y)),
        )

    if options.crop == CROP_CENTER and focus is None:
        left, top = (src_w - win_w) // 2, (src_h - win_h) // 2
    else:
        left, top = _best_window(_interest_map(img), win_w, win_h, focus)
    return img.crop((left, top, left + win_w, top + win_h))


def _palette_image(colors: tuple[tuple[int, int, int], ...]) -> Image.Image:
    flat: list[int] = []
    for color in colors:
        flat.extend(color)
    flat.extend(flat[:3] * (256 - len(colors)))
    pal = Image.new("P", (1, 1))
    pal.putpalette(flat)
    return pal


def _reduce_colors(img: Image.Image, options: PixelArtOptions) -> Image.Image:
    dither = Image.Dither.FLOYDSTEINBERG if options.dither else Image.Dither.NONE
    colors = max(2, min(256, int(options.colors)))
    if options.palette == PALETTE_GRAYSCALE:
        grey = img.convert("L")
        levels = colors - 1
        grey = grey.point(lambda v: round(round(v / 255 * levels) * 255 / levels))
        return grey.convert("RGB")
    if options.palette == PALETTE_VIVID:
        return img.quantize(palette=_palette_image(VIVID_PALETTE), dither=dither).convert("RGB")
    return img.quantize(colors=colors, method=Image.Quantize.MEDIANCUT, dither=dither).convert("RGB")


def _clean_blacks(img: Image.Image, black_point: int) -> Image.Image:
    if black_point <= 0:
        return img
    luminance = img.convert("L")
    mask = luminance.point(lambda v: 255 if v < black_point else 0)
    black = Image.new("RGB", img.size, (0, 0, 0))
    return Image.composite(black, img, mask)


def photo_to_pixel_art_image(
    data: bytes, width: int, height: int, options: PixelArtOptions | None = None
) -> Image.Image:
    """Convert a photo (any Pillow format) into a width x height RGB image."""
    options = options or PixelArtOptions()
    img = _open(data)
    img.thumbnail((_WORK_SIZE, _WORK_SIZE), Image.Resampling.LANCZOS)

    img = _crop_to_shape(img, width, height, options)

    img = ImageOps.autocontrast(img, cutoff=1)
    if options.contrast != 1.0:
        img = ImageEnhance.Contrast(img).enhance(options.contrast)
    if options.saturation != 1.0:
        img = ImageEnhance.Color(img).enhance(options.saturation)
    if options.brightness != 1.0:
        img = ImageEnhance.Brightness(img).enhance(options.brightness)
    if options.sharpen:
        img = img.filter(ImageFilter.UnsharpMask(radius=2, percent=120, threshold=2))

    # Shrink in two stages: averaging (BOX) keeps the colour of each region,
    # the second stage lands exactly on the panel's size.
    img = img.reduce(max(1, min(img.width // (width * 2), img.height // (height * 2))))
    img = img.resize((width, height), Image.Resampling.BOX)

    img = _reduce_colors(img, options)
    return _clean_blacks(img, options.black_point)


def photo_to_pixel_art(
    data: bytes, width: int, height: int, options: PixelArtOptions | None = None
) -> bytes:
    """Like photo_to_pixel_art_image, encoded as PNG bytes."""
    out = io.BytesIO()
    photo_to_pixel_art_image(data, width, height, options).save(out, format="PNG")
    return out.getvalue()
