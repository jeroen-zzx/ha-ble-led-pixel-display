"""Wake light: red while it is too early to get up, green when it is time.

Meant for a child's room. On the chosen days the display turns on at
``on_time`` and shows red, switches to green at ``green_time``, and goes off
again at ``off_time``. While it runs it is pinned on the carousel, so screens
and ordinary notifications wait (a critical notification still shows).

The colour can also be set by hand -- to teach that green means "you may get
up", or for a nap. A colour set by hand lasts until the next moment the
schedule changes something, so the next morning runs by itself again.
"""
from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import datetime, time, timedelta
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.storage import Store

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

WAKE_LIGHTS_KEY = f"{DOMAIN}_wake_lights"
STORAGE_VERSION = 1
PHASES = ("off", "red", "green")
MODES = ("auto", "red", "green", "off")

DEFAULTS: dict[str, Any] = {
    "enabled": False,
    "days": [0, 1, 2, 3, 4, 5, 6],  # Monday is 0
    "on_time": "06:30",
    "green_time": "07:00",
    "off_time": "08:00",
    "brightness": 20,
    "turn_off": True,
    "red_color": [255, 0, 0],
    "green_color": [0, 200, 0],
}

# What the display shows in each phase: the whole panel in the colour, with
# a dark moon or sun in the middle so the meaning does not rest on colour only.
PHASE_ICONS = {"red": "mdi:weather-night", "green": "mdi:white-balance-sunny"}


def _parse_time(value: Any, name: str) -> time:
    try:
        hours, minutes = str(value).split(":")[:2]
        return time(int(hours), int(minutes))
    except (TypeError, ValueError) as err:
        raise ServiceValidationError(f"{name} must be a time like 07:00.") from err


def normalize_settings(raw: dict[str, Any]) -> dict[str, Any]:
    """Check the settings and fill in defaults; raises ServiceValidationError."""
    settings = {**DEFAULTS, **{k: v for k, v in raw.items() if k in DEFAULTS and v is not None}}
    on, green, off = (
        _parse_time(settings[key], key) for key in ("on_time", "green_time", "off_time")
    )
    if not on < green < off:
        raise ServiceValidationError("The times must follow each other: on, then green, then off.")
    settings["on_time"], settings["green_time"], settings["off_time"] = (
        t.strftime("%H:%M") for t in (on, green, off)
    )
    days = sorted({int(d) for d in settings["days"] if 0 <= int(d) <= 6})
    settings["days"] = days
    settings["brightness"] = max(1, min(100, int(settings["brightness"])))
    settings["enabled"] = bool(settings["enabled"])
    settings["turn_off"] = bool(settings["turn_off"])
    for key in ("red_color", "green_color"):
        color = settings[key]
        if not (isinstance(color, (list, tuple)) and len(color) == 3):
            raise ServiceValidationError(f"{key} must be [r, g, b].")
        settings[key] = [max(0, min(255, int(c))) for c in color]
    return settings


def scheduled_phase(settings: dict[str, Any], now: datetime) -> str:
    """The phase the schedule asks for at this moment."""
    if not settings["enabled"] or now.weekday() not in settings["days"]:
        return "off"
    current = now.time()
    on, green, off = (
        _parse_time(settings[key], key) for key in ("on_time", "green_time", "off_time")
    )
    if on <= current < green:
        return "red"
    if green <= current < off:
        return "green"
    return "off"


def next_change(settings: dict[str, Any], now: datetime) -> datetime:
    """The next moment the schedule switches something (within a week)."""
    moments = [
        _parse_time(settings[key], key) for key in ("on_time", "green_time", "off_time")
    ]
    for day in range(8):
        date = (now + timedelta(days=day)).date()
        for moment in moments:
            candidate = datetime.combine(date, moment, tzinfo=now.tzinfo)
            if candidate > now:
                return candidate
    return now + timedelta(days=7)


class WakeLight:
    """The wake light of one panel or group."""

    def __init__(
        self,
        hass: HomeAssistant,
        key: str,
        carousel: Any,
        entity_id: Callable[[str, str], str | None],
        *,
        store: Any = None,
        now: Callable[[], datetime] | None = None,
    ) -> None:
        self.hass = hass
        self.key = key
        self._carousel = carousel
        self._entity_id = entity_id
        self._store = store if store is not None else Store(
            hass, STORAGE_VERSION, f"{DOMAIN}.wake_light_{key}"
        )
        if now is None:
            from homeassistant.util import dt as dt_util

            now = dt_util.now
        self._now = now
        self.settings: dict[str, Any] = dict(DEFAULTS)
        # A colour chosen by hand, and until when it holds.
        self.override: str | None = None
        self.override_until: datetime | None = None
        self.phase = "off"
        self._listeners: list[Callable[[], None]] = []

    async def async_load(self) -> None:
        stored = await self._store.async_load() or {}
        try:
            self.settings = normalize_settings(stored.get("settings", {}))
        except ServiceValidationError as err:
            _LOGGER.warning("Ignoring the stored wake light of %s: %s", self.key, err)

    def add_listener(self, listener: Callable[[], None]) -> Callable[[], None]:
        self._listeners.append(listener)
        return lambda: self._listeners.remove(listener)

    def as_dict(self) -> dict[str, Any]:
        return {
            **self.settings,
            "phase": self.phase,
            "mode": self.override or "auto",
            "override_until": self.override_until.isoformat() if self.override_until else None,
        }

    def wanted_phase(self) -> str:
        now = self._now()
        if self.override is not None and self.override_until is not None:
            if now < self.override_until:
                return self.override
            self.override = self.override_until = None
        return scheduled_phase(self.settings, now)

    async def async_configure(self, mode: str | None = None, **settings: Any) -> None:
        """Change the settings and/or the mode (auto, red, green, off)."""
        if settings:
            self.settings = normalize_settings({**self.settings, **settings})
            await self._store.async_save({"settings": self.settings})
        if mode is not None:
            if mode not in MODES:
                raise ServiceValidationError(f"mode must be one of {', '.join(MODES)}.")
            if mode == "auto":
                self.override = self.override_until = None
            else:
                self.override = mode
                self.override_until = next_change(self.settings, self._now())
        # A button pressed shows its colour again, even if that colour was
        # already on (and something else was typed over it since).
        await self.async_update(force=mode is not None or bool(settings))

    async def async_update(self, force: bool = False) -> None:
        """Bring the display in line with what the schedule or override asks."""
        wanted = self.wanted_phase()
        if wanted == self.phase and not (force and wanted != "off"):
            return
        previous, self.phase = self.phase, wanted
        try:
            if wanted == "off":
                self._carousel.unpin()
                if self.settings["turn_off"] and previous != "off":
                    await self._service("switch", "turn_off", "power", "switch")
            else:
                if previous == "off" or force:
                    await self._service("switch", "turn_on", "power", "switch")
                    await self._service(
                        "number", "set_value", "brightness", "number",
                        {"value": self.settings["brightness"]},
                    )
                self._carousel.pin(self._screen(wanted))
        finally:
            for listener in list(self._listeners):
                listener()

    def _screen(self, phase: str) -> dict[str, Any]:
        color = self.settings[f"{phase}_color"]
        dark = [c // 5 for c in color]
        return {
            "name": f"wake light: {phase}",
            "action": "send_mdi_icon",
            "data": {"icon": PHASE_ICONS[phase], "color": dark, "bg_color": color},
        }

    async def _service(
        self, domain: str, service: str, suffix: str, platform: str,
        data: dict[str, Any] | None = None,
    ) -> None:
        entity_id = self._entity_id(suffix, platform)
        if not entity_id:
            return
        try:
            await self.hass.services.async_call(
                domain, service, {"entity_id": entity_id, **(data or {})}, blocking=True
            )
        except Exception as err:  # noqa: BLE001 - the colour matters more than the switch
            _LOGGER.warning("Wake light %s: %s.%s failed: %s", self.key, domain, service, err)


async def async_setup_wake_light(
    hass: HomeAssistant, entry: Any, address: str, carousel: Any
) -> WakeLight:
    """Create the wake light of an entry and check it every 20 seconds."""
    from homeassistant.helpers.event import async_track_time_interval
    from homeassistant.helpers.start import async_at_started

    from .common import get_entity_id_by_unique_id

    light = WakeLight(
        hass, address, carousel,
        lambda suffix, platform: get_entity_id_by_unique_id(hass, address, suffix, platform),
    )
    await light.async_load()
    hass.data.setdefault(WAKE_LIGHTS_KEY, {})[entry.entry_id] = light

    async def _tick(_now: Any = None) -> None:
        try:
            await light.async_update()
        except Exception:  # noqa: BLE001 - try again at the next tick
            _LOGGER.exception("Wake light %s could not update", address)

    # A coroutine function, so it runs on the event loop (see the carousel).
    async def _start(_hass: HomeAssistant) -> None:
        entry.async_on_unload(async_track_time_interval(hass, _tick, timedelta(seconds=20)))
        await _tick()

    entry.async_on_unload(async_at_started(hass, _start))
    return light


def get_wake_light(hass: HomeAssistant, entry_id: str) -> WakeLight:
    light = hass.data.get(WAKE_LIGHTS_KEY, {}).get(entry_id)
    if light is None:
        raise ServiceValidationError("This display has no wake light (is it still being set up?).")
    return light
