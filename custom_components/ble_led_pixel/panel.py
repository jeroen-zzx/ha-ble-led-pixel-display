"""The "LED Panels" page in the sidebar.

As soon as one panel (or group) is set up, the integration adds a page to
Home Assistant's sidebar where everything can be managed in one place: every
panel and group with its preview, power, brightness and text, the pixel
editor, the carousel of each display, and test notifications. Nothing has to
be configured for it; it disappears again when the last entry is removed.

The page is a web component served by the integration, like the cards. It
reads the list of panels and groups from ``GET /api/ble_led_pixel/overview``
and changes things only through the integration's own entities and actions.
Administrators only, like the pages under Settings.
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from homeassistant.core import HomeAssistant

from .const import CONF_ADDRESS, CONF_NAME, DOMAIN

_LOGGER = logging.getLogger(__name__)

PANEL_URL_PATH = "ble-led-pixel"
PANEL_ELEMENT = "ble-led-pixel-panel"
PANEL_FILE = Path(__file__).parent / "www" / "ble-led-pixel-panel.js"
PANEL_JS_URL = f"/{DOMAIN}/ble-led-pixel-panel.js"
PANEL_TITLE = "LED Panels"
PANEL_ICON = "mdi:led-strip-variant"
_REGISTERED = f"{DOMAIN}_panel_registered"
_STATIC = f"{DOMAIN}_panel_static"

# Entity of each kind, found by the suffix of its unique id and its platform.
ENTITY_KEYS: dict[str, tuple[str, str]] = {
    "display": ("text_display", "text"),
    "preview": ("preview", "image"),
    "power": ("power", "switch"),
    "brightness": ("brightness", "number"),
    "carousel": ("carousel", "switch"),
    "carousel_screen": ("carousel_screen", "sensor"),
    "carousel_next": ("carousel_next", "button"),
    "orientation": ("orientation_select", "select"),
    "resync": ("resync", "button"),
}


async def async_ensure_panel(hass: HomeAssistant) -> None:
    """Add the sidebar page once. Never raises: the page is optional."""
    if hass.data.get(_REGISTERED):
        return
    # Claimed before the first await: panels and groups are set up at the
    # same time, and a second registration of the same path fails.
    hass.data[_REGISTERED] = True
    try:
        from homeassistant.components import panel_custom
        from homeassistant.components.http import StaticPathConfig

        from .card import _version

        if not hass.data.get(_STATIC):
            await hass.http.async_register_static_paths(
                [StaticPathConfig(PANEL_JS_URL, str(PANEL_FILE), False)]
            )
            hass.data[_STATIC] = True
        version = await hass.async_add_executor_job(_version)
        await panel_custom.async_register_panel(
            hass,
            frontend_url_path=PANEL_URL_PATH,
            webcomponent_name=PANEL_ELEMENT,
            sidebar_title=PANEL_TITLE,
            sidebar_icon=PANEL_ICON,
            module_url=f"{PANEL_JS_URL}?v={version}",
            # For every user: the household uses the panels, not only admins.
            require_admin=False,
            config={},
        )
    except Exception as err:  # noqa: BLE001
        hass.data[_REGISTERED] = False
        _LOGGER.warning("Could not add the LED Panels page to the sidebar: %s", err)


def async_remove_panel_if_unused(hass: HomeAssistant, leaving_entry_id: str) -> None:
    """Take the page away when the entry being unloaded is the last one."""
    if not hass.data.get(_REGISTERED):
        return
    if any(entry_id != leaving_entry_id for entry_id in hass.data.get(DOMAIN, {})):
        return
    try:
        from homeassistant.components import frontend

        frontend.async_remove_panel(hass, PANEL_URL_PATH)
    except Exception as err:  # noqa: BLE001
        _LOGGER.debug("Could not remove the LED Panels page: %s", err)
    hass.data[_REGISTERED] = False


def build_overview(hass: HomeAssistant) -> dict[str, Any]:
    """Every set-up panel and group, its entities and its carousel."""
    from .carousel import CAROUSELS_KEY
    from .wakelight import WAKE_LIGHTS_KEY
    from .common import get_entity_id_by_unique_id
    from .group import group_unique_prefix, is_group_entry

    carousels = hass.data.get(CAROUSELS_KEY, {})
    wake_lights = hass.data.get(WAKE_LIGHTS_KEY, {})
    from .walkers import ANIMALS, PALETTE, WALKERS_KEY

    all_walkers = hass.data.get(WALKERS_KEY, {})
    from .schedule import SCHEDULES_KEY

    schedules = hass.data.get(SCHEDULES_KEY, {})
    loaded = hass.data.get(DOMAIN, {})
    displays: list[dict[str, Any]] = []
    for entry in hass.config_entries.async_entries(DOMAIN):
        if entry.source == "ignore":
            continue
        group = is_group_entry(entry)
        if group:
            address = group_unique_prefix(entry.entry_id)
            runtime = loaded.get(entry.entry_id)
            members = list(getattr(runtime, "members", []))
            mode = getattr(runtime, "mode", None)
        else:
            address = entry.data.get(CONF_ADDRESS, "")
            members, mode = [], None
        entities = {
            key: get_entity_id_by_unique_id(hass, address, suffix, platform)
            for key, (suffix, platform) in ENTITY_KEYS.items()
        }
        carousel = carousels.get(entry.entry_id)
        wake = wake_lights.get(entry.entry_id)
        walkers = all_walkers.get(entry.entry_id)
        displays.append({
            "entry_id": entry.entry_id,
            "title": entry.title or entry.data.get(CONF_NAME) or address,
            "kind": "group" if group else "panel",
            "mode": mode,
            "members": members,
            "loaded": entry.entry_id in loaded,
            "entities": entities,
            "wake_light": None if wake is None else wake.as_dict(),
            "walkers": None if walkers is None else walkers.as_dict(),
            "schedule": None if entry.entry_id not in schedules else schedules[entry.entry_id].as_dict(),
            "carousel": None if carousel is None else {
                "enabled": carousel.enabled,
                "current": carousel.current_name,
                "queued": carousel.queued,
                "screens": carousel.screens,
                "transition": carousel.transition,
                "theme": carousel.theme,
                "transition_text": getattr(carousel, "transition_text", True),
                "pinned": (carousel.pinned or {}).get("name"),
            },
        })
    # Panels first, then groups, each by name.
    displays.sort(key=lambda d: (d["kind"] != "panel", d["title"].lower()))
    return {
        "displays": displays,
        # So the page can show the animals without a copy of the drawings.
        "animals": {
            "palette": {k: list(v) for k, v in PALETTE.items()},
            "sprites": {name: spec["frames"] for name, spec in ANIMALS.items()},
        },
    }
