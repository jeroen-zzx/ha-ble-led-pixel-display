"""A week schedule per display: when it stays dark, and what it does otherwise.

The schedule has four layers, each a list of time blocks on chosen days:

- ``dnd`` (do not disturb): the panel is switched off and nothing else of
  the schedule happens. No other block may overlap it.
- ``carousel``: the carousel runs.
- ``animals``: animals walk across, as often as the block says.
- ``brightness``: the panel's brightness.

The layers other than ``dnd`` may overlap each other: animals walk over the
carousel, brightness applies to whatever is shown. When no carousel or
animals block is running, the panel is switched off.

The wake light is not part of the schedule (it has its own settings) but
goes first: while it shows a colour or raises the brightness, the schedule
leaves power and brightness alone.

The schedule acts when what it wants changes, at the edge of a block.
Outside do not disturb, switching the panel or the carousel by hand in
between is not undone until the next change. During do not disturb nothing
may come on: the panel and the carousel are switched off again.
"""
from __future__ import annotations

import logging
import uuid
from collections.abc import Callable
from datetime import datetime, time, timedelta
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.storage import Store

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

SCHEDULES_KEY = f"{DOMAIN}_schedules"
STORAGE_VERSION = 1
TICK_SECONDS = 10

DND = "dnd"
CAROUSEL = "carousel"
ANIMALS = "animals"
BRIGHTNESS = "brightness"
LAYERS = (DND, CAROUSEL, ANIMALS, BRIGHTNESS)

DAY = 24 * 60
WEEK = 7 * DAY
MAX_BLOCKS = 100

# What the schedule wants at a moment.
STATE_WAKE = "wake"   # the wake light has the panel
STATE_DND = "dnd"     # dark: do not disturb
STATE_OFF = "off"     # nothing planned: dark
STATE_ON = "on"       # carousel and/or animals


def _parse_time(value: Any, name: str) -> time:
    if isinstance(value, time):
        return value
    try:
        hours, minutes = str(value).split(":")[:2]
        return time(int(hours), int(minutes))
    except (TypeError, ValueError) as err:
        raise ServiceValidationError(f"{name} must be a time like 07:30, not {value!r}.") from err


def _minute(t: time) -> int:
    return t.hour * 60 + t.minute


def normalize_block(raw: dict[str, Any]) -> dict[str, Any]:
    """One block, checked; raises ServiceValidationError."""
    if not isinstance(raw, dict):
        raise ServiceValidationError("A schedule block must be an object.")
    layer = raw.get("layer")
    if layer not in LAYERS:
        raise ServiceValidationError(f"Unknown schedule layer {layer!r}. Use: {', '.join(LAYERS)}.")
    try:
        days = sorted({int(d) for d in raw.get("days", [])})
    except (TypeError, ValueError) as err:
        raise ServiceValidationError("Schedule days are numbers, Monday 0 to Sunday 6.") from err
    if not days or days[0] < 0 or days[-1] > 6:
        raise ServiceValidationError("A schedule block needs one or more days, Monday 0 to Sunday 6.")
    block = {
        "id": str(raw.get("id") or uuid.uuid4().hex[:8]),
        "layer": layer,
        "days": days,
        "start": _parse_time(raw.get("start"), "start").strftime("%H:%M"),
        "end": _parse_time(raw.get("end"), "end").strftime("%H:%M"),
    }
    if layer == ANIMALS:
        low = max(1.0, min(240.0, float(raw.get("min_minutes", 10))))
        high = max(1.0, min(240.0, float(raw.get("max_minutes", 20))))
        block["min_minutes"], block["max_minutes"] = min(low, high), max(low, high)
        block["count"] = max(1, min(60, int(raw.get("count", 1))))
    elif layer == BRIGHTNESS:
        block["value"] = max(1, min(100, int(raw.get("value", 50))))
    return block


def spans(block: dict[str, Any]) -> list[tuple[int, int]]:
    """The block as minutes of the week (Monday 00:00 is 0), half open.

    An end before the start runs past midnight into the next day (Sunday
    night into Monday). An end equal to the start is the whole day.
    """
    start = _minute(_parse_time(block["start"], "start"))
    end = _minute(_parse_time(block["end"], "end"))
    length = (end - start) % DAY or DAY
    out = []
    for day in block["days"]:
        first = day * DAY + start
        last = first + length
        if last <= WEEK:
            out.append((first, last))
        else:
            out.extend([(first, WEEK), (0, last - WEEK)])
    return out


def overlap(a: dict[str, Any], b: dict[str, Any]) -> bool:
    return any(s1 < e2 and s2 < e1 for s1, e1 in spans(a) for s2, e2 in spans(b))


def check_blocks(raw: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """All blocks checked against each other; raises ServiceValidationError.

    Nothing may overlap a do-not-disturb block, and blocks of one layer may
    not overlap each other (which of two would count?).
    """
    if len(raw) > MAX_BLOCKS:
        raise ServiceValidationError(f"At most {MAX_BLOCKS} schedule blocks.")
    blocks = [normalize_block(b) for b in raw]
    ids = [b["id"] for b in blocks]
    if len(set(ids)) != len(ids):
        raise ServiceValidationError("Two schedule blocks have the same id.")
    for i, a in enumerate(blocks):
        for b in blocks[i + 1:]:
            if not overlap(a, b):
                continue
            if DND in (a["layer"], b["layer"]):
                other = b if a["layer"] == DND else a
                raise ServiceValidationError(
                    f"Do not disturb is already set for that time: the {other['layer']} "
                    f"block {other['start']}–{other['end']} overlaps it."
                )
            if a["layer"] == b["layer"]:
                raise ServiceValidationError(
                    f"Two {a['layer']} blocks overlap ({a['start']}–{a['end']} and "
                    f"{b['start']}–{b['end']})."
                )
    return blocks


def minute_of_week(now: datetime) -> int:
    return now.weekday() * DAY + now.hour * 60 + now.minute


def active(blocks: list[dict[str, Any]], now: datetime) -> dict[str, dict[str, Any] | None]:
    """The running block of each layer (None where none runs)."""
    m = minute_of_week(now)
    found: dict[str, dict[str, Any] | None] = dict.fromkeys(LAYERS)
    for block in blocks:
        if found[block["layer"]] is None and any(s <= m < e for s, e in spans(block)):
            found[block["layer"]] = block
    return found


def outcome(blocks: list[dict[str, Any]], now: datetime, wake: bool = False) -> dict[str, Any]:
    """What the schedule wants now."""
    running = active(blocks, now)
    carousel = running[CAROUSEL] is not None
    animals = running[ANIMALS]
    brightness = running[BRIGHTNESS]["value"] if running[BRIGHTNESS] else None
    if running[DND] is not None:
        carousel, animals, brightness = False, None, None
    if wake:
        # The wake light is an alarm: it goes first, even in do not disturb.
        state = STATE_WAKE
    elif running[DND] is not None:
        state = STATE_DND
    else:
        state = STATE_ON if (carousel or animals) else STATE_OFF
    return {"state": state, "carousel": carousel, "animals": animals, "brightness": brightness}


class Schedule:
    """The schedule of one panel or group."""

    def __init__(
        self,
        hass: HomeAssistant,
        key: str,
        *,
        entity_id: Callable[[str, str], str | None],
        carousel: Callable[[], Any],
        wake_busy: Callable[[], bool],
        store: Any = None,
        now: Callable[[], datetime] | None = None,
    ) -> None:
        self.hass = hass
        self.key = key
        self._entity_id = entity_id
        self._carousel = carousel
        self._wake_busy = wake_busy
        self._store = store if store is not None else Store(
            hass, STORAGE_VERSION, f"{DOMAIN}.schedule_{key}"
        )
        if now is None:
            from homeassistant.util import dt as dt_util

            now = dt_util.now
        self._now = now
        self.enabled = False
        self.blocks: list[dict[str, Any]] = []
        # What was last put into effect, per part, so only changes act.
        self._applied: dict[str, Any] = {}
        self._listeners: list[Callable[[], None]] = []

    async def async_load(self) -> None:
        stored = await self._store.async_load() or {}
        self.enabled = bool(stored.get("enabled", False))
        try:
            self.blocks = check_blocks(stored.get("blocks", []))
        except ServiceValidationError as err:
            _LOGGER.warning("Ignoring the stored schedule of %s: %s", self.key, err)
            self.blocks = []

    def add_listener(self, listener: Callable[[], None]) -> Callable[[], None]:
        self._listeners.append(listener)
        return lambda: self._listeners.remove(listener)

    def _changed(self) -> None:
        for listener in list(self._listeners):
            try:
                listener()
            except Exception:  # noqa: BLE001 - one broken listener must not stop the rest
                _LOGGER.exception("Schedule listener failed")

    def now(self) -> dict[str, Any]:
        return outcome(self.blocks, self._now(), self._wake_busy())

    def as_dict(self) -> dict[str, Any]:
        current = self.now()
        animals = current["animals"]
        return {
            "enabled": self.enabled,
            "blocks": self.blocks,
            "now": {**current, "animals": animals["id"] if animals else None},
        }

    async def async_configure(
        self, enabled: bool | None = None, blocks: list[dict[str, Any]] | None = None,
    ) -> None:
        if blocks is not None:
            self.blocks = check_blocks(blocks)
        if enabled is not None:
            self.enabled = bool(enabled)
        await self._store.async_save({"enabled": self.enabled, "blocks": self.blocks})
        # Put the new schedule into effect at once, all parts.
        self._applied = {}
        await self.async_update()
        self._changed()

    def animal_timing(self) -> dict[str, Any] | None:
        """For the walking animals: None while the schedule is off."""
        if not self.enabled:
            return None
        current = self.now()
        block = current["animals"]
        if block is None or current["state"] == STATE_DND:
            return {"active": False, "min_minutes": 1, "max_minutes": 1, "count": 1}
        return {
            "active": True, "min_minutes": block["min_minutes"],
            "max_minutes": block["max_minutes"], "count": block["count"],
        }

    async def async_update(self) -> None:
        """Act on what changed since the last time."""
        if not self.enabled:
            self._applied = {}
            return
        current = self.now()
        state = current["state"]
        if state == STATE_WAKE:
            # The wake light has the panel; afterwards everything is put
            # into effect again.
            self._applied = {"state": state}
            return
        changes = {
            "state": state,
            "carousel": current["carousel"],
            "brightness": current["brightness"],
        }
        todo = {k: v for k, v in changes.items() if self._applied.get(k, object()) != v}
        if not todo:
            if state == STATE_DND:
                await self._keep_dark()
            return
        self._applied = {**self._applied, **changes}
        carousel = self._carousel()
        if "carousel" in todo and carousel is not None and carousel.enabled != current["carousel"]:
            await carousel.async_set_enabled(current["carousel"])
        if "state" in todo:
            if state == STATE_ON:
                await self._service("switch", "turn_on", "power", "switch")
            else:
                await self._service("switch", "turn_off", "power", "switch")
        if current["brightness"] is not None and ("brightness" in todo or "state" in todo):
            await self._service(
                "number", "set_value", "brightness", "number", {"value": current["brightness"]}
            )
        self._changed()

    async def _keep_dark(self) -> None:
        """Do not disturb: whatever came on goes off again."""
        carousel = self._carousel()
        if carousel is not None and carousel.enabled:
            _LOGGER.info("Schedule %s: do not disturb, the carousel goes off again", self.key)
            await carousel.async_set_enabled(False)
        power = self._entity_id("power", "switch")
        state = self.hass.states.get(power) if power else None
        if state is not None and state.state == "on":
            _LOGGER.info("Schedule %s: do not disturb, the panel goes off again", self.key)
            await self._service("switch", "turn_off", "power", "switch")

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
        except Exception as err:  # noqa: BLE001 - try the rest of the schedule anyway
            _LOGGER.warning("Schedule %s: %s.%s failed: %s", self.key, domain, service, err)


async def async_setup_schedule(
    hass: HomeAssistant, entry: Any, address: str, carousel: Any,
) -> Schedule:
    """Create the schedule of an entry and check it every few seconds."""
    from homeassistant.helpers.event import async_track_time_interval
    from homeassistant.helpers.start import async_at_started

    from .common import get_entity_id_by_unique_id
    from .wakelight import WAKE_LIGHTS_KEY

    def wake_busy() -> bool:
        wake = hass.data.get(WAKE_LIGHTS_KEY, {}).get(entry.entry_id)
        if wake is None:
            return False
        return wake.phase != "off" or wake.ramp_brightness is not None

    schedule = Schedule(
        hass, address,
        entity_id=lambda suffix, platform: get_entity_id_by_unique_id(hass, address, suffix, platform),
        carousel=lambda: carousel,
        wake_busy=wake_busy,
    )
    await schedule.async_load()
    hass.data.setdefault(SCHEDULES_KEY, {})[entry.entry_id] = schedule

    async def _tick(_now: Any = None) -> None:
        try:
            await schedule.async_update()
        except Exception:  # noqa: BLE001 - try again at the next tick
            _LOGGER.exception("Schedule %s could not update", address)

    async def _start(_hass: HomeAssistant) -> None:
        entry.async_on_unload(
            async_track_time_interval(hass, _tick, timedelta(seconds=TICK_SECONDS))
        )
        await _tick()

    entry.async_on_unload(async_at_started(hass, _start))
    return schedule


def get_schedule(hass: HomeAssistant, entry_id: str) -> Schedule:
    schedule = hass.data.get(SCHEDULES_KEY, {}).get(entry_id)
    if schedule is None:
        raise ServiceValidationError("This display has no schedule (is it still being set up?).")
    return schedule
