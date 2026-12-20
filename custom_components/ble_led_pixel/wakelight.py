"""Wake light: red while it is too early to get up, green when it is time.

Meant for a child's room. On the chosen days the display turns on at
``on_time`` and shows red, switches to green at ``green_time``, and goes off
again at ``off_time``. Each colour fills the display gradually with an effect
(a loading bar, a growing circle, a sunrise...) over a chosen number of
minutes, so the room does not light up all at once; see wake_effects.py. While it runs it is pinned on the carousel, so screens
and ordinary notifications wait (a critical notification still shows).

Separately, the panel's brightness can build up: from ``ramp_start``, over
``ramp_minutes``, from ``ramp_from`` to ``ramp_to`` per cent -- or, with
``ramp_down``, the other way round, after which the panel goes off (a
night light that slowly goes out).

The colour can also be set by hand -- to teach that green means "you may get
up", or for a nap. A colour set by hand lasts until the next moment the
schedule changes something, so the next morning runs by itself again.
"""
from __future__ import annotations

import asyncio
import logging
import math
from collections.abc import Awaitable, Callable
from datetime import datetime, time, timedelta
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.storage import Store

from .const import DOMAIN
from .wake_effects import EFFECTS, render_png_base64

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
    # How each colour comes on, and in how many minutes it is complete.
    "red_effect": "left_to_right",
    "red_minutes": 10,
    "green_effect": "instant",
    "green_minutes": 0,
    # The colours themselves at this %: dimmer than the lowest brightness.
    "strength": 100,
    # The brightness builds up (or, ramp_down, dies away) on the same days.
    "ramp_enabled": False,
    "ramp_start": "07:00",
    "ramp_minutes": 30,
    "ramp_from": 1,
    "ramp_to": 40,
    "ramp_down": False,
}

# How often the schedule and the brightness ramp are checked.
TICK_SECONDS = 5

# A new picture at most this often while an effect runs.
MIN_FRAME_SECONDS = 3.0
MAX_FRAMES = 60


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
    for phase in ("red", "green"):
        if settings[f"{phase}_effect"] not in EFFECTS:
            raise ServiceValidationError(
                f"{phase}_effect must be one of {', '.join(EFFECTS)}."
            )
        settings[f"{phase}_minutes"] = max(0.0, min(120.0, float(settings[f"{phase}_minutes"])))
    settings["strength"] = max(1, min(100, int(settings["strength"])))
    settings["ramp_enabled"] = bool(settings["ramp_enabled"])
    settings["ramp_down"] = bool(settings["ramp_down"])
    settings["ramp_start"] = _parse_time(settings["ramp_start"], "ramp_start").strftime("%H:%M")
    settings["ramp_minutes"] = max(1.0, min(240.0, float(settings["ramp_minutes"])))
    for key in ("ramp_from", "ramp_to"):
        settings[key] = max(1, min(100, int(settings[key])))
    return settings


def ramp_level(settings: dict[str, Any], now: datetime) -> tuple[int, bool] | None:
    """(brightness, finished) while the brightness ramp runs, else None.

    The ramp may run past midnight: one that starts at 23:50 is still going
    at 00:10, and belongs to the day it started on.
    """
    if not settings["ramp_enabled"]:
        return None
    moment = _parse_time(settings["ramp_start"], "ramp_start")
    length = timedelta(minutes=settings["ramp_minutes"])
    for back in (0, 1):
        date = (now - timedelta(days=back)).date()
        start = datetime.combine(date, moment, tzinfo=now.tzinfo)
        if date.weekday() in settings["days"] and start <= now < start + length:
            progress = (now - start) / length
            low, high = settings["ramp_from"], settings["ramp_to"]
            if settings["ramp_down"]:
                low, high = high, low
            return round(low + (high - low) * progress), False
    return None


def ramp_ended(settings: dict[str, Any], now: datetime, last_check: datetime) -> bool:
    """Whether a ramp ended between the last check and now."""
    if not settings["ramp_enabled"]:
        return False
    moment = _parse_time(settings["ramp_start"], "ramp_start")
    length = timedelta(minutes=settings["ramp_minutes"])
    for back in (0, 1):
        date = (now - timedelta(days=back)).date()
        end = datetime.combine(date, moment, tzinfo=now.tzinfo) + length
        if date.weekday() in settings["days"] and last_check < end <= now:
            return True
    return False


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
        sleep: Callable[[float], Awaitable[Any]] = asyncio.sleep,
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
        self._sleep = sleep
        # The running effect: sends the next picture until the colour is full.
        self._animation: asyncio.Task | None = None
        self.progress = 0.0
        # The brightness ramp: what was last sent, and when it was checked.
        self.ramp_brightness: int | None = None
        self._ramp_checked: datetime | None = None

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
            "progress": round(self.progress, 2),
            "mode": self.override or "auto",
            "override_until": self.override_until.isoformat() if self.override_until else None,
            "ramp_now": self.ramp_brightness,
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

    def brightness_now(self) -> int:
        """The brightness to use now: the ramp's while it runs."""
        level = ramp_level(self.settings, self._now())
        return self.settings["brightness"] if level is None else level[0]

    async def async_update(self, force: bool = False) -> None:
        """Bring the display in line with what the schedule or override asks."""
        await self._update_phase(force)
        await self._update_ramp()

    async def _update_ramp(self) -> None:
        """Follow the brightness ramp: a little brighter (or darker) each time."""
        now = self._now()
        last, self._ramp_checked = self._ramp_checked, now
        level = ramp_level(self.settings, now)
        if level is None:
            if self.ramp_brightness is None:
                return
            self.ramp_brightness = None
            ended = last is not None and ramp_ended(self.settings, now, last)
            if ended:
                # Up: stay at the end value. Down: the light goes out.
                target = self.settings["ramp_from" if self.settings["ramp_down"] else "ramp_to"]
                await self._service("number", "set_value", "brightness", "number", {"value": target})
                if self.settings["ramp_down"]:
                    await self._service("switch", "turn_off", "power", "switch")
            self._notify()
            return
        value = level[0]
        if value == self.ramp_brightness:
            return
        if self.ramp_brightness is None:
            await self._service("switch", "turn_on", "power", "switch")
        self.ramp_brightness = value
        await self._service("number", "set_value", "brightness", "number", {"value": value})
        self._notify()

    def _notify(self) -> None:
        for listener in list(self._listeners):
            listener()

    async def _update_phase(self, force: bool) -> None:
        wanted = self.wanted_phase()
        if wanted == self.phase and not (force and wanted != "off"):
            return
        previous, self.phase = self.phase, wanted
        self.stop()
        try:
            if wanted == "off":
                self.progress = 0.0
                self._carousel.unpin()
                if previous != "off":
                    await self._clear()
                if self.settings["turn_off"] and previous != "off":
                    await self._service("switch", "turn_off", "power", "switch")
            else:
                if previous == "off" or force:
                    await self._service("switch", "turn_on", "power", "switch")
                    await self._service(
                        "number", "set_value", "brightness", "number",
                        {"value": self.brightness_now()},
                    )
                await self._start_effect(wanted)
        finally:
            self._notify()

    async def _clear(self) -> None:
        """Leave the panel empty, unless the carousel takes over.

        Letting go of the colour does not change the panel by itself: it
        kept showing it, and the integration kept counting it as the
        current picture. A walking animal that keeps the picture behind
        then brought the old colour back on a panel that looked empty.
        """
        carousel = self._carousel
        if getattr(carousel, "enabled", False) and getattr(carousel, "screens", None):
            return
        width, height = self._size()
        black = render_png_base64("instant", width, height, 0.0, (0, 0, 0))
        await self._service(
            "ble_led_pixel", "send_image_data", "text_display", "text", {"data": black}
        )

    # --- the effect ----------------------------------------------------------

    def stop(self) -> None:
        """Stop a running effect (the picture on the display stays)."""
        task, self._animation = self._animation, None
        if task is not None and not task.done():
            task.cancel()

    def _phase_started(self, phase: str) -> datetime:
        """When this colour began: now when set by hand, else its time today.

        So after a restart in the middle of the morning the effect continues
        where it would have been instead of starting over.
        """
        now = self._now()
        if self.override is not None:
            return now
        moment = _parse_time(self.settings["on_time" if phase == "red" else "green_time"], "time")
        started = datetime.combine(now.date(), moment, tzinfo=now.tzinfo)
        return started if started <= now else now

    def _size(self) -> tuple[int, int]:
        entity_id = self._entity_id("preview", "image")
        states = getattr(self.hass, "states", None)
        state = states.get(entity_id) if (states is not None and entity_id) else None
        attrs = getattr(state, "attributes", None) or {}
        try:
            width, height = int(attrs.get("width") or 0), int(attrs.get("height") or 0)
        except (TypeError, ValueError):
            width = height = 0
        return (width, height) if width > 0 and height > 0 else (64, 16)

    def _frame(self, phase: str, progress: float) -> dict[str, Any]:
        width, height = self._size()
        data = render_png_base64(
            self.settings[f"{phase}_effect"], width, height, progress,
            self.settings[f"{phase}_color"], self.settings["strength"],
        )
        return {
            "name": f"wake light: {phase}",
            "action": "send_image_data",
            "data": {"data": data},
        }

    async def _start_effect(self, phase: str) -> None:
        started = self._phase_started(phase)
        ramp = 0.0
        if self.settings[f"{phase}_effect"] != "instant":
            ramp = self.settings[f"{phase}_minutes"] * 60.0
        steps = max(1, min(MAX_FRAMES, int(ramp // MIN_FRAME_SECONDS)))
        step = self._show_step(phase, started, ramp, steps, None)
        if step < steps:
            create = getattr(self.hass, "async_create_background_task", None)
            coro = self._animate(phase, started, ramp, steps, step)
            self._animation = (
                create(coro, f"{DOMAIN} wake light {self.key}") if create
                else asyncio.get_running_loop().create_task(coro)
            )

    def _show_step(
        self, phase: str, started: datetime, ramp: float, steps: int, last: int | None
    ) -> int:
        """Pin the picture of this moment if it differs from the last one."""
        elapsed = (self._now() - started).total_seconds()
        progress = 1.0 if ramp <= 0 else min(1.0, max(0.0, elapsed / ramp))
        step = math.floor(progress * steps)
        if step != last:
            self.progress = step / steps
            self._carousel.pin(self._frame(phase, self.progress))
        return step

    async def _animate(
        self, phase: str, started: datetime, ramp: float, steps: int, step: int
    ) -> None:
        while step < steps:
            elapsed = (self._now() - started).total_seconds()
            await self._sleep(max(MIN_FRAME_SECONDS, (step + 1) / steps * ramp - elapsed))
            if self.phase != phase:
                return
            try:
                step = self._show_step(phase, started, ramp, steps, step)
            except Exception:  # noqa: BLE001 - try again at the next step
                _LOGGER.exception("Wake light %s: could not draw the next step", self.key)
            for listener in list(self._listeners):
                listener()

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
    """Create the wake light of an entry and check it every 5 seconds."""
    from homeassistant.helpers.event import async_track_time_interval
    from homeassistant.helpers.start import async_at_started

    from .common import get_entity_id_by_unique_id

    light = WakeLight(
        hass, address, carousel,
        lambda suffix, platform: get_entity_id_by_unique_id(hass, address, suffix, platform),
    )
    await light.async_load()
    entry.async_on_unload(light.stop)
    hass.data.setdefault(WAKE_LIGHTS_KEY, {})[entry.entry_id] = light

    async def _tick(_now: Any = None) -> None:
        try:
            await light.async_update()
        except Exception:  # noqa: BLE001 - try again at the next tick
            _LOGGER.exception("Wake light %s could not update", address)

    # A coroutine function, so it runs on the event loop (see the carousel).
    async def _start(_hass: HomeAssistant) -> None:
        entry.async_on_unload(async_track_time_interval(hass, _tick, timedelta(seconds=TICK_SECONDS)))
        await _tick()

    entry.async_on_unload(async_at_started(hass, _start))
    return light


def get_wake_light(hass: HomeAssistant, entry_id: str) -> WakeLight:
    light = hass.data.get(WAKE_LIGHTS_KEY, {}).get(entry_id)
    if light is None:
        raise ServiceValidationError("This display has no wake light (is it still being set up?).")
    return light
