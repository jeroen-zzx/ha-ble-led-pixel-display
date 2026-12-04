"""Saved drawings: small PNGs made with the pixel editor card.

They live in ``<config>/ble_led_pixel/drawings/<name>.png`` -- inside the
configuration directory, so automations can use them through
``show_drawing`` or ``send_image_file``, but outside ``www/``, so they are not
served to anyone without a login.
"""
from __future__ import annotations

import base64
import re
from pathlib import Path

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError

NAME_PATTERN = re.compile(r"^[a-z0-9][a-z0-9_-]{0,39}$")
# A 64x16 drawing is a few hundred bytes; even 128x32 animated stays far below.
MAX_DRAWING_BYTES = 256 * 1024
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def drawings_dir(hass: HomeAssistant) -> Path:
    return Path(hass.config.path("ble_led_pixel", "drawings"))


def normalize_name(name: str) -> str:
    """'My Heart!' -> 'my-heart'; refused when nothing usable is left."""
    slug = re.sub(r"[^a-z0-9_-]+", "-", str(name).strip().lower()).strip("-_")[:40]
    if not NAME_PATTERN.match(slug):
        raise ServiceValidationError(
            "A drawing needs a name of letters, digits, '-' or '_' (at most 40)."
        )
    return slug


def drawing_path(hass: HomeAssistant, name: str) -> Path:
    return drawings_dir(hass) / f"{normalize_name(name)}.png"


def list_drawings(hass: HomeAssistant) -> list[dict]:
    """Every saved drawing with its picture as base64. Runs in the executor."""
    folder = drawings_dir(hass)
    if not folder.is_dir():
        return []
    result = []
    for path in sorted(folder.glob("*.png")):
        if not NAME_PATTERN.match(path.stem):
            continue
        data = path.read_bytes()
        if len(data) > MAX_DRAWING_BYTES:
            continue
        result.append({
            "name": path.stem,
            "path": str(path),
            "data": base64.b64encode(data).decode("ascii"),
        })
    return result


def save_drawing(hass: HomeAssistant, name: str, png: bytes) -> Path:
    """Write a drawing, replacing one of the same name. Runs in the executor."""
    if not png.startswith(PNG_MAGIC):
        raise ServiceValidationError("A drawing must be a PNG picture.")
    if len(png) > MAX_DRAWING_BYTES:
        raise ServiceValidationError("The drawing is too large.")
    path = drawing_path(hass, name)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(png)
    tmp.replace(path)
    return path


def delete_drawing(hass: HomeAssistant, name: str) -> bool:
    path = drawing_path(hass, name)
    if path.is_file():
        path.unlink()
        return True
    return False


def read_drawing(hass: HomeAssistant, name: str) -> bytes:
    path = drawing_path(hass, name)
    if not path.is_file():
        raise ServiceValidationError(f"There is no saved drawing called '{name}'.")
    return path.read_bytes()
