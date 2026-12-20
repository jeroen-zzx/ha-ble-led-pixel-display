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
    "zoom": (1.0, 8.0),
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


DRAWINGS_URL = "/api/ble_led_pixel/drawings"


class DrawingsView(HomeAssistantView):
    """List, save and delete the pixel editor's drawings.

    Anyone logged in may look at them, save them and delete them: the LED
    Panels page is for every user of the household. The files stay inside
    the drawings folder (normalize_name allows no paths).
    """

    url = DRAWINGS_URL
    name = "api:ble_led_pixel:drawings"
    requires_auth = True

    async def get(self, request: web.Request) -> web.Response:
        from .drawings import list_drawings

        hass = request.app["hass"]
        return self.json({"drawings": await hass.async_add_executor_job(list_drawings, hass)})

    async def post(self, request: web.Request) -> web.Response:
        from homeassistant.exceptions import HomeAssistantError

        from .drawings import normalize_name, save_drawing

        hass = request.app["hass"]
        try:
            body = await request.json()
            name = normalize_name(body["name"])
            text = str(body["data"])
            if text.startswith("data:"):
                text = text.partition(",")[2]
            png = base64.b64decode(text, validate=True)
            path = await hass.async_add_executor_job(save_drawing, hass, name, png)
        except (KeyError, TypeError, ValueError, binascii.Error):
            return self.json_message("Expected JSON with name and data (base64 PNG)", 400)
        except HomeAssistantError as err:
            return self.json_message(str(err), 400)
        return self.json({"name": name, "path": str(path)})

    async def delete(self, request: web.Request) -> web.Response:
        from homeassistant.exceptions import HomeAssistantError

        from .drawings import delete_drawing

        hass = request.app["hass"]
        try:
            removed = await hass.async_add_executor_job(
                delete_drawing, hass, request.query.get("name", "")
            )
        except HomeAssistantError as err:
            return self.json_message(str(err), 400)
        return self.json({"removed": removed})


class FiguresView(HomeAssistantView):
    """List, save and delete your own walking figures (figures.py)."""

    url = "/api/ble_led_pixel/figures"
    name = "api:ble_led_pixel:figures"
    requires_auth = True

    async def get(self, request: web.Request) -> web.Response:
        from .figures import list_figures

        hass = request.app["hass"]
        return self.json({"figures": await hass.async_add_executor_job(list_figures, hass)})

    async def post(self, request: web.Request) -> web.Response:
        from homeassistant.exceptions import HomeAssistantError

        from .figures import save_figure

        hass = request.app["hass"]
        try:
            body = await request.json()
            figure = await hass.async_add_executor_job(save_figure, hass, body)
        except (TypeError, ValueError):
            return self.json_message("Expected JSON with name, motion, height and two frames", 400)
        except HomeAssistantError as err:
            return self.json_message(str(err), 400)
        return self.json({"name": figure["name"]})

    async def delete(self, request: web.Request) -> web.Response:
        from homeassistant.exceptions import HomeAssistantError

        from .figures import delete_figure

        hass = request.app["hass"]
        try:
            removed = await hass.async_add_executor_job(
                delete_figure, hass, request.query.get("name", "")
            )
        except HomeAssistantError as err:
            return self.json_message(str(err), 400)
        return self.json({"removed": removed})


class OverviewView(HomeAssistantView):
    """Panels, groups, their entities and carousels, for the LED Panels page."""

    url = "/api/ble_led_pixel/overview"
    name = "api:ble_led_pixel:overview"
    requires_auth = True

    async def get(self, request: web.Request) -> web.Response:
        from .panel import build_overview

        # Every logged-in user: the page is for the whole household.
        return self.json(build_overview(request.app["hass"]))


class GroupLayoutView(HomeAssistantView):
    """Change a group's mode and the order of its panels from the LED Panels page."""

    url = "/api/ble_led_pixel/group_layout"
    name = "api:ble_led_pixel:group_layout"
    requires_auth = True

    async def post(self, request: web.Request) -> web.Response:
        from .config_flow import _members_errors
        from .const import CONF_GROUP_MODE, CONF_MEMBERS, DOMAIN, GROUP_MODES
        from .group import is_group_entry

        hass = request.app["hass"]
        user = request.get("hass_user")
        if user is None or not user.is_admin:
            return self.json_message("Administrators only", 403)
        try:
            body = await request.json()
            entry = hass.config_entries.async_get_entry(str(body["entry_id"]))
            mode = str(body["mode"])
            members = [str(m) for m in body["members"]]
        except (KeyError, TypeError, ValueError):
            return self.json_message("Expected entry_id, mode and members", 400)
        if entry is None or entry.domain != DOMAIN or not is_group_entry(entry):
            return self.json_message("Not a panel group", 404)
        panels = {
            e.entry_id for e in hass.config_entries.async_entries(DOMAIN)
            if not is_group_entry(e) and e.source != "ignore"
        }
        if mode not in GROUP_MODES or len(set(members)) != len(members) or not set(members) <= panels:
            return self.json_message("Unknown mode or panel", 400)
        errors = _members_errors(members, mode)
        if errors:
            return self.json_message(next(iter(errors.values())), 400)
        # The group reloads itself when its options change.
        hass.config_entries.async_update_entry(
            entry, options={**entry.options, CONF_MEMBERS: members, CONF_GROUP_MODE: mode}
        )
        return self.json({"ok": True})
