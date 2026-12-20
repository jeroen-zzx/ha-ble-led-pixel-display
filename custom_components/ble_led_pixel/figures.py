"""Your own walking figures: two shapes that take turns, and how they move.

Made on the LED Panels page (Drawing tab) and walked across the panel like
the built-in animals (walkers.py). Each figure is one small JSON file in
``<config>/ble_led_pixel/figures/<name>.json``, next to the drawings:

    {"name": "cat", "motion": "hop", "height": 3, "frames": [<png>, <png>]}

with the two shapes as base64 PNGs. Black is see-through, like in a
walking drawing.
"""
from __future__ import annotations

import base64
import binascii
import io
import json
from pathlib import Path
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError

from .drawings import NAME_PATTERN, PNG_MAGIC, normalize_name

# walk: like the animals; run: twice as fast; hop: every other step up by
# `height` pixels; fly: up and down in a wave, in the middle of the panel.
MOTIONS = ("walk", "run", "hop", "fly")
MAX_SIDE = 32
MAX_FRAME_BYTES = 64 * 1024
MAX_HOP = 8


def figures_dir(hass: HomeAssistant) -> Path:
    return Path(hass.config.path("ble_led_pixel", "figures"))


def figure_path(hass: HomeAssistant, name: str) -> Path:
    return figures_dir(hass) / f"{normalize_name(name)}.json"


def _frame(text: Any) -> str:
    """One shape: a small PNG, as base64 without a data: prefix."""
    from PIL import Image

    text = str(text)
    if text.startswith("data:"):
        text = text.partition(",")[2]
    try:
        png = base64.b64decode(text, validate=True)
    except (binascii.Error, ValueError) as err:
        raise ServiceValidationError("A figure's shape must be a base64 PNG.") from err
    if not png.startswith(PNG_MAGIC) or len(png) > MAX_FRAME_BYTES:
        raise ServiceValidationError("A figure's shape must be a small PNG picture.")
    with Image.open(io.BytesIO(png)) as img:
        if img.width > MAX_SIDE or img.height > MAX_SIDE:
            raise ServiceValidationError(f"A figure's shape is at most {MAX_SIDE}×{MAX_SIDE} pixels.")
    return base64.b64encode(png).decode("ascii")


def normalize_figure(raw: dict[str, Any]) -> dict[str, Any]:
    """Check a figure; raises ServiceValidationError."""
    if not isinstance(raw, dict):
        raise ServiceValidationError("A figure must be an object.")
    frames = raw.get("frames")
    if not isinstance(frames, list) or len(frames) != 2:
        raise ServiceValidationError("A figure has two shapes.")
    motion = raw.get("motion", "walk")
    if motion not in MOTIONS:
        raise ServiceValidationError(f"Unknown motion {motion!r}. Use: {', '.join(MOTIONS)}.")
    try:
        height = max(0, min(MAX_HOP, int(raw.get("height", 3))))
    except (TypeError, ValueError) as err:
        raise ServiceValidationError("A figure's hop height is a number.") from err
    return {
        "name": normalize_name(raw.get("name", "")),
        "motion": motion,
        "height": height,
        "frames": [_frame(f) for f in frames],
    }


def list_figures(hass: HomeAssistant) -> list[dict[str, Any]]:
    """Every saved figure. Runs in the executor."""
    folder = figures_dir(hass)
    if not folder.is_dir():
        return []
    result = []
    for path in sorted(folder.glob("*.json")):
        if not NAME_PATTERN.match(path.stem):
            continue
        try:
            result.append(normalize_figure(json.loads(path.read_text())))
        except (ValueError, ServiceValidationError):
            continue
    return result


def save_figure(hass: HomeAssistant, raw: dict[str, Any]) -> dict[str, Any]:
    """Write a figure, replacing one of the same name. Runs in the executor."""
    figure = normalize_figure(raw)
    path = figure_path(hass, figure["name"])
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(figure))
    tmp.replace(path)
    return figure


def delete_figure(hass: HomeAssistant, name: str) -> bool:
    path = figure_path(hass, name)
    if path.is_file():
        path.unlink()
        return True
    return False


def read_figure(hass: HomeAssistant, name: str) -> dict[str, Any]:
    path = figure_path(hass, name)
    if not path.is_file():
        raise ServiceValidationError(f"There is no saved figure called '{name}'.")
    return normalize_figure(json.loads(path.read_text()))
