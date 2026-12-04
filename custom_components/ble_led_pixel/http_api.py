"""HTTP endpoint the dashboard card uses to preview a photo as pixel art.

The pixel editor card lets someone pick a photo on their phone or computer,
see what it becomes on the panel, adjust it, and only then send it. The
conversion is the same code as the send_photo action, so the preview is
exactly what will be shown. Requires a logged-in user, like the rest of
Home Assistant's API.
"""
from __future__ import annotations

import base64
import binascii
from typing import Any

from aiohttp import web

from homeassistant.components.http import HomeAssistantView

from .pixelart import CROP_MODES, PALETTES, PixelArtOptions, photo_to_pixel_art

URL = "/api/ble_led_pixel/pixelart"
# The card shrinks a photo to about 1024 px before uploading it.
MAX_UPLOAD_BYTES = 8 * 1024 * 1024
MAX_SIDE = 512

_FLOAT_LIMITS = {
    "contrast": (0.5, 3.0),
    "saturation": (0.0, 3.0),
    "brightness": (0.3, 2.0),
    "focus_x": (0.0, 1.0),
    "focus_y": (0.0, 1.0),
}


def options_from_request(body: dict[str, Any]) -> PixelArtOptions:
    """Validated conversion options from the card's request (bad values: defaults)."""
    kwargs: dict[str, Any] = {}
    if body.get("crop") in CROP_MODES:
        kwargs["crop"] = body["crop"]
    if body.get("palette") in PALETTES:
        kwargs["palette"] = body["palette"]
    for key, (low, high) in _FLOAT_LIMITS.items():
        if body.get(key) is not None:
            try:
                kwargs[key] = min(high, max(low, float(body[key])))
            except (TypeError, ValueError):
                pass
    for key, low, high in (("colors", 2, 64), ("black_point", 0, 128)):
        if body.get(key) is not None:
            try:
                kwargs[key] = min(high, max(low, int(body[key])))
            except (TypeError, ValueError):
                pass
    for key in ("sharpen", "dither"):
        if key in body:
            kwargs[key] = bool(body[key])
    return PixelArtOptions(**kwargs)


class PixelArtPreviewView(HomeAssistantView):
    """POST a photo (base64) and a size, get the pixel art back (base64 PNG)."""

    url = URL
    name = "api:ble_led_pixel:pixelart"
    requires_auth = True

    async def post(self, request: web.Request) -> web.Response:
        hass = request.app["hass"]
        try:
            body = await request.json()
            width = int(body["width"])
            height = int(body["height"])
            text = str(body["data"])
        except (ValueError, KeyError, TypeError):
            return self.json_message("Expected JSON with data, width and height", 400)
        if not (1 <= width <= MAX_SIDE and 1 <= height <= MAX_SIDE):
            return self.json_message("width and height must be 1-512", 400)
        if text.startswith("data:"):
            text = text.partition(",")[2]
        if len(text) > MAX_UPLOAD_BYTES * 4 // 3 + 4:
            return self.json_message("The photo is too large", 413)
        try:
            photo = base64.b64decode(text, validate=True)
        except (binascii.Error, ValueError):
            return self.json_message("data is not valid base64", 400)

        try:
            art = await hass.async_add_executor_job(
                photo_to_pixel_art, photo, width, height, options_from_request(body)
            )
        except Exception:  # noqa: BLE001 - anything Pillow cannot read
            return self.json_message("Could not read the photo", 400)
        return self.json({"data": base64.b64encode(art).decode("ascii"), "width": width, "height": height})
