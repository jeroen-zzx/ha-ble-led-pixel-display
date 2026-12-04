"""Spanning groups: panels that together form one canvas.

The members sit side by side (left to right), stacked (top to bottom) or,
four of them, in a 2x2 grid (row by row). Everything is rendered once at the
size of the whole group, then cut into one piece per panel, and the pieces
are sent at the same time. Each panel then shows (and records in its own preview) its slice;
the group's preview shows the whole picture.

What cannot span: text the panel draws itself. The panel's firmware lays out
and scrolls text on its own screen only, so a group renders text with the
layout composer instead -- scrolling text becomes an animated GIF, whose
slices are cut from the same frames and therefore stay aligned. They start
when each panel has received its slice; the panels share no clock, so on
real hardware the halves can be a fraction of a second apart.
"""
from __future__ import annotations

import io
import logging
from pathlib import Path
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError

from .const import GROUP_MODE_SPAN_GRID, GROUP_MODE_SPAN_VERTICAL
from .gallery import async_load_gallery, find as find_motif
from .group import PanelGroup
from .preview import fit_image

_LOGGER = logging.getLogger(__name__)

# Text effect codes of send_text (see const.TEXT_EFFECTS).
_SCROLL_EFFECTS = {1, 2}
_BLINK_EFFECTS = {5, 6}

# Font the group renders text in when the call does not name one that the
# composer knows. VCR_OSD_MONO is bundled and is also send_text's default.
DEFAULT_SPAN_FONT = "VCR_OSD_MONO"


def _hex(color: Any, default: str = "ffffff") -> str:
    """(r, g, b) from an action, or a hex string, as 'rrggbb'."""
    if color is None:
        return default
    if isinstance(color, str):
        return color.lstrip("#").lower() or default
    return "".join(f"{int(c):02x}" for c in color)


Box = tuple[int, int, int, int]


def layout_boxes(
    mode: str, sizes: list[tuple[int, int]]
) -> tuple[list[Box], int, int]:
    """Where each member sits on the canvas, and the canvas size.

    `sizes` are the members' (width, height) in their configured order.
    Raises ValueError when the panels do not fit together in this mode:
    side by side needs equal heights, stacked equal widths, a grid four
    panels of one size.
    """
    widths = [w for w, _ in sizes]
    heights = [h for _, h in sizes]
    if mode == GROUP_MODE_SPAN_VERTICAL:
        if len(set(widths)) != 1:
            raise ValueError(f"stacked panels need the same width (they are {widths})")
        boxes, y = [], 0
        for width, height in sizes:
            boxes.append((0, y, width, y + height))
            y += height
        return boxes, widths[0], y
    if mode == GROUP_MODE_SPAN_GRID:
        if len(sizes) != 4 or len(set(sizes)) != 1:
            raise ValueError(f"a 2x2 grid needs four panels of one size (they are {sizes})")
        width, height = sizes[0]
        boxes = [
            (col * width, row * height, (col + 1) * width, (row + 1) * height)
            for row in range(2) for col in range(2)
        ]
        return boxes, 2 * width, 2 * height
    if len(set(heights)) != 1:
        raise ValueError(f"panels side by side need the same height (they are {heights})")
    boxes, x = [], 0
    for width, height in sizes:
        boxes.append((x, 0, x + width, height))
        x += width
    return boxes, x, heights[0]


def split_media(data: bytes, boxes: list[Box]) -> list[tuple[bytes, str]]:
    """Cut a picture into one piece per box (left, top, right, bottom).

    A still picture becomes PNG pieces; an animated GIF becomes GIF pieces
    with the same frames and frame durations. Runs in the executor.
    """
    from PIL import Image, ImageSequence

    with Image.open(io.BytesIO(data)) as img:
        if getattr(img, "is_animated", False) and img.format == "GIF":
            frames, durations = [], []
            for frame in ImageSequence.Iterator(img):
                durations.append(frame.info.get("duration", 100))
                frames.append(frame.convert("RGB"))
            slices = []
            for box in boxes:
                parts = [f.crop(box) for f in frames]
                out = io.BytesIO()
                parts[0].save(
                    out, format="GIF", save_all=True, append_images=parts[1:],
                    duration=durations, loop=0, disposal=2,
                )
                slices.append((out.getvalue(), ".gif"))
            return slices

        still = img.convert("RGB")
        slices = []
        for box in boxes:
            out = io.BytesIO()
            still.crop(box).save(out, format="PNG")
            slices.append((out.getvalue(), ".png"))
        return slices


async def async_canvas(group: PanelGroup) -> tuple[list[Any], list[Box], int, int]:
    """Members, where each sits, and the canvas width and height.

    Every member must be set up and the sizes must fit the mode: a piece
    that is missing or a different size would tear the picture apart.
    """
    apis = group.member_apis()
    if len(apis) != len(group.members):
        raise HomeAssistantError(
            f"Group '{group.name}' spans {len(group.members)} panels, but only "
            f"{len(apis)} are set up. Spanning needs all of them."
        )
    sizes = []
    for api in apis:
        info = await api.get_device_info()
        width, height = api._resolved_dimensions(info)
        sizes.append((int(width), int(height)))
    try:
        boxes, width, height = layout_boxes(group.mode, sizes)
    except ValueError as err:
        raise HomeAssistantError(f"Group '{group.name}' cannot span: {err}.") from err
    group._device_info = {"width": width, "height": height}
    return apis, boxes, width, height


async def async_span_picture(
    hass: HomeAssistant,
    group: PanelGroup,
    data: bytes,
    *,
    resize_method: str = "crop",
    save_slot: int = 0,
    mode: str = "image",
    already_sized: bool = False,
) -> None:
    """Scale a picture to the whole group, cut it and send every slice."""
    apis, boxes, total, height = await async_canvas(group)
    if already_sized:
        shown = data
        content_type = "image/gif" if data[:3] == b"GIF" else "image/png"
    else:
        shown, content_type = await hass.async_add_executor_job(
            fit_image, data, total, height, resize_method
        )
    slices = await hass.async_add_executor_job(split_media, shown, boxes)

    async def send(index: int) -> None:
        piece, ext = slices[index]
        ok = await apis[index].send_image_bytes(
            piece, ext, resize_method="crop", save_slot=save_slot,
            label=f"slice {index + 1} of group '{group.name}'",
        )
        if not ok:
            raise HomeAssistantError(
                f"Panel {index + 1} of group '{group.name}' did not take its slice"
            )

    await group.async_each("Sending a slice", range(len(apis)), send)
    try:
        group.preview.set_image(shown, content_type, kind="image", mode=mode)
    except Exception as err:  # noqa: BLE001 - the preview is cosmetic
        _LOGGER.debug("Could not record the preview of group '%s': %s", group.name, err)


async def _span_layout(hass: HomeAssistant, group: PanelGroup, **layout: Any) -> None:
    """Render a layout at the size of the whole group and spread it."""
    save_slot = int(layout.pop("save_slot", 0) or 0)
    apis, _boxes, width, height = await async_canvas(group)
    data, _ext = await apis[0].render_layout(width, height, **layout)
    await async_span_picture(
        hass, group, data, save_slot=save_slot, mode="layout", already_sized=True
    )


def _text_layout(
    text: str,
    width: int,
    height: int,
    *,
    color: str,
    font: str | None,
    scroll: bool,
    blink: bool,
    speed: int,
    bg_color: str,
) -> dict[str, Any]:
    """One line of text filling the group's height, as send_layout arguments.

    Still text is centred on the whole canvas (the composer anchors centred
    text at its middle). Scrolling text starts at the left edge, which is
    also where it stays when it turns out to fit.
    """
    # Speed 0-100 like send_text; 100 is the fastest. A frame of 30-200 ms.
    frame_ms = int(200 - max(0, min(100, speed)) * 1.7)
    return {
        "texts": [{
            "text": text,
            "x": 0 if scroll else width // 2,
            "y": 0,
            "size": height,
            "font": font or DEFAULT_SPAN_FONT,
            "color_hex": color,
            "wrap": False,
            "align": "left" if scroll else "center",
            "scroll": scroll,
            "line_spacing": 0,
            "blink": blink,
            "blink_interval_ms": 500,
        }],
        "scroll_frame_ms": frame_ms,
        "scroll_step": 1,
        "bg_color": bg_color,
    }


# --- action handlers (called by the group's Display entity) -----------------


async def _require_allowed_path(hass: HomeAssistant, path: str) -> None:
    from .text import _require_allowed_path as check

    await check(hass, path)


async def span_send_image_file(
    hass: HomeAssistant, group: PanelGroup, file_path: str,
    resize_method: str = "crop", save_slot: int = 0,
) -> None:
    await _require_allowed_path(hass, file_path)
    data = await hass.async_add_executor_job(Path(file_path).read_bytes)
    await async_span_picture(hass, group, data, resize_method=resize_method, save_slot=save_slot)


async def span_show_gallery_image(
    hass: HomeAssistant, group: PanelGroup, motif: str,
    save_slot: int = 0, resize_method: str = "fit",
) -> None:
    found = find_motif(await async_load_gallery(hass), motif)
    if found is None:
        raise ServiceValidationError(f"No bundled picture called '{motif}'.")
    data = await hass.async_add_executor_job(Path(found.path).read_bytes)
    await async_span_picture(hass, group, data, resize_method=resize_method, save_slot=save_slot)


async def span_send_layout(hass: HomeAssistant, group: PanelGroup, **kwargs: Any) -> None:
    if kwargs.get("image_path"):
        await _require_allowed_path(hass, kwargs["image_path"])
    for key in ("icon_color", "text_color", "bg_color"):
        if key in kwargs:
            kwargs[key] = _hex(kwargs[key], "000000" if key == "bg_color" else "ffffff")
    await _span_layout(hass, group, **kwargs)


async def span_send_text(
    hass: HomeAssistant, group: PanelGroup, text: str,
    color: Any = (255, 255, 255), bg_color: Any = None, font: str | None = None,
    animation: int = 0, speed: int = 80, rainbow_mode: int = 0, save_slot: int = 0,
) -> None:
    if rainbow_mode:
        _LOGGER.debug("Group '%s': rainbow text is drawn by the panel and cannot span", group.name)
    _apis, _boxes, width, height = await async_canvas(group)
    layout = _text_layout(
        text, width, height,
        color=_hex(color), font=font,
        scroll=animation in _SCROLL_EFFECTS, blink=animation in _BLINK_EFFECTS,
        speed=speed, bg_color=_hex(bg_color, "000000"),
    )
    await _span_layout(hass, group, save_slot=save_slot, **layout)


async def span_send_mdi_icon(
    hass: HomeAssistant, group: PanelGroup, icon: str,
    color: Any = (255, 255, 255), bg_color: Any = (0, 0, 0),
    scale: int = 100, save_slot: int = 0,
) -> None:
    _apis, _boxes, total, height = await async_canvas(group)
    size = max(1, round(min(total, height) * max(1, min(100, scale)) / 100))
    await _span_layout(
        hass, group, save_slot=save_slot,
        icons=[{
            "icon": icon, "x": (total - size) // 2, "y": (height - size) // 2,
            "size": size, "color_hex": _hex(color),
        }],
        bg_color=_hex(bg_color, "000000"),
    )


async def span_send_photo(
    hass: HomeAssistant, group: PanelGroup,
    file_path: str | None = None, url: str | None = None, media: str | None = None,
    save_slot: int = 0, **options: Any,
) -> None:
    """A photo converted once for the whole canvas, then cut per panel."""
    from .photo import async_load_picture
    from .pixelart import PixelArtOptions, photo_to_pixel_art

    data = await async_load_picture(hass, file_path=file_path, url=url, media=media)
    _apis, _boxes, width, height = await async_canvas(group)
    try:
        art = await hass.async_add_executor_job(
            photo_to_pixel_art, data, width, height, PixelArtOptions(**options)
        )
    except Exception as err:  # noqa: BLE001 - Pillow raises many kinds
        raise HomeAssistantError(f"Could not read the photo: {err}") from err
    await async_span_picture(
        hass, group, art, save_slot=save_slot, mode="photo", already_sized=True
    )


async def span_send_image_data(
    hass: HomeAssistant, group: PanelGroup, data: str,
    resize_method: str = "fit", save_slot: int = 0,
) -> None:
    from .image_data import decode_image_data

    picture, _ext = decode_image_data(data)
    await async_span_picture(
        hass, group, picture, resize_method=resize_method, save_slot=save_slot
    )


async def span_show_drawing(
    hass: HomeAssistant, group: PanelGroup, name: str,
    resize_method: str = "fit", save_slot: int = 0,
) -> None:
    from .drawings import read_drawing

    picture = await hass.async_add_executor_job(read_drawing, hass, name)
    await async_span_picture(
        hass, group, picture, resize_method=resize_method, save_slot=save_slot
    )


async def async_span_text_value(hass: HomeAssistant, group: PanelGroup, text: str) -> None:
    """Text typed into the group's Display: scrolls when it is too wide."""
    _apis, _boxes, width, height = await async_canvas(group)
    layout = _text_layout(
        text, width, height, color="ffffff", font=None, scroll=True, blink=False,
        speed=60, bg_color="000000",
    )
    await _span_layout(hass, group, **layout)


SPAN_ACTIONS = {
    "send_image_file": span_send_image_file,
    "show_gallery_image": span_show_gallery_image,
    "send_layout": span_send_layout,
    "send_text": span_send_text,
    "send_mdi_icon": span_send_mdi_icon,
    "send_photo": span_send_photo,
    "send_image_data": span_send_image_data,
    "show_drawing": span_show_drawing,
}
