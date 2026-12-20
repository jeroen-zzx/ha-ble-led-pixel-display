"""Carousel and notifications: screens that take turns, and messages that interrupt.

Every panel and every group has one carousel. It holds a list of **screens**;
each screen is a display action (``send_text``, ``send_layout``,
``send_photo``, ...) with its data and how long it stays. While the carousel
is switched on it shows them in turn, forever.

**Notifications** go in front of that. One is shown as soon as it arrives
when its priority beats what is on the panel: ``low`` waits for the current
screen to end, ``normal`` and above cut a screen short, and a higher priority
also cuts a lower notification short -- which is then shown again, for the
time it had left, once the higher one is done. When no notification is left,
the carousel continues. Notifications are shown whether the carousel is on or
off; with it off, the last one simply stays on the panel.

A screen or notification is shown by calling the action on the Display
entity through Home Assistant, exactly as an automation would. So it works
the same for a panel and for a group, and every action keeps its own checks.
Text in the data may hold templates (``{{ states('sensor.x') }}``); they are
rendered each time the screen comes round, which is how entity values get on
the panel. A screen with ``show_if`` is skipped while that template is false.

Each carousel also has a **style**: a transition between screens (see
transitions.py) and a colour theme. A screen's data may say ``"@text"``,
``"@icon"``, ``"@background"`` or ``"@accent"`` where a colour goes; that
becomes the theme's colour when the screen is shown, so changing the theme
recolours every such screen at once.

The screens, the on/off state and the style are stored, so they survive a
restart; notifications are not.
"""
from __future__ import annotations

import asyncio
import contextlib
import heapq
import itertools
import logging
import time
from collections.abc import Awaitable, Callable
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers.storage import Store

from .const import DOMAIN
from .transitions import CHOICES as TRANSITION_CHOICES
from .transitions import NONE as NO_TRANSITION
from .transitions import use_transition

_LOGGER = logging.getLogger(__name__)

CAROUSELS_KEY = f"{DOMAIN}_carousels"
STORAGE_VERSION = 1

PRIORITIES = {"low": 0, "normal": 1, "high": 2, "critical": 3}
DEFAULT_SCREEN_SECONDS = 10.0
DEFAULT_NOTIFICATION_SECONDS = 8.0
MIN_SECONDS = 2.0
MAX_SECONDS = 3600.0
MAX_SCREENS = 50
MAX_QUEUED_NOTIFICATIONS = 20

# "text" is the Display's own value, like typing in it; the rest are the
# integration's display actions.
SCREEN_ACTIONS = (
    "text",
    "send_text",
    "send_layout",
    "send_mdi_icon",
    "send_image_file",
    "send_photo",
    "send_image_data",
    "show_drawing",
    "show_gallery_image",
    "show_emoji",
    "show_slot",
    "show_preset",
    "set_scoreboard",
    "set_countdown",
    "set_stopwatch",
    "send_test_pattern",
)

THEME_ROLES = ("text", "icon", "background", "accent")
DEFAULT_THEME: dict[str, Any] = {
    "name": "classic",
    "text": [255, 255, 255],
    "icon": [255, 200, 0],
    "background": [0, 0, 0],
    "accent": [255, 255, 255],
}


def normalize_theme(raw: Any) -> dict[str, Any]:
    """A theme: a name and an [r, g, b] per role; missing roles from the default."""
    if not isinstance(raw, dict):
        raise ServiceValidationError("A theme is a mapping of text, icon, background and accent colours.")
    theme: dict[str, Any] = {"name": str(raw.get("name") or "custom")[:40]}
    for role in THEME_ROLES:
        color = raw.get(role, DEFAULT_THEME[role])
        if isinstance(color, str):
            text = color.strip().lstrip("#")
            if len(text) != 6:
                raise ServiceValidationError(f"Theme colour {role}: use #rrggbb or [r, g, b].")
            try:
                color = [int(text[i:i + 2], 16) for i in (0, 2, 4)]
            except ValueError as err:
                raise ServiceValidationError(f"Theme colour {role}: use #rrggbb or [r, g, b].") from err
        if not (isinstance(color, (list, tuple)) and len(color) == 3):
            raise ServiceValidationError(f"Theme colour {role}: use #rrggbb or [r, g, b].")
        theme[role] = [max(0, min(255, int(c))) for c in color]
    return theme


def normalize_transition(raw: Any, *, allow_default: bool = False) -> str:
    value = str(raw or "")
    if allow_default and value == "":
        return ""
    if value not in TRANSITION_CHOICES:
        raise ServiceValidationError(
            f"Unknown transition '{value}'. Use one of: {', '.join(TRANSITION_CHOICES)}."
        )
    return value


def apply_theme(value: Any, theme: dict[str, Any]) -> Any:
    """Replace "@text", "@icon", "@background" and "@accent" by the theme's colours."""
    if isinstance(value, str) and value.startswith("@") and value[1:] in THEME_ROLES:
        return list(theme[value[1:]])
    if isinstance(value, dict):
        return {k: apply_theme(v, theme) for k, v in value.items()}
    if isinstance(value, list):
        return [apply_theme(v, theme) for v in value]
    return value


Renderer = Callable[[Any], Awaitable[Any]]
Condition = Callable[[str], Awaitable[bool]]


def _seconds(value: Any, default: float) -> float:
    try:
        seconds = float(value)
    except (TypeError, ValueError):
        return default
    return max(MIN_SECONDS, min(MAX_SECONDS, seconds))


def normalize_screen(raw: dict[str, Any], index: int = 0) -> dict[str, Any]:
    """Check one screen and fill in the defaults; raises ServiceValidationError."""
    if not isinstance(raw, dict):
        raise ServiceValidationError(f"Screen {index + 1} is not a mapping.")
    action = str(raw.get("action", "text"))
    if action not in SCREEN_ACTIONS:
        raise ServiceValidationError(
            f"Screen {index + 1}: '{action}' cannot be a carousel screen. "
            f"Use one of: {', '.join(SCREEN_ACTIONS)}."
        )
    data = raw.get("data") or {}
    if not isinstance(data, dict):
        raise ServiceValidationError(f"Screen {index + 1}: data must be a mapping.")
    if action == "text":
        value = raw.get("text", data.get("value"))
        if value in (None, ""):
            raise ServiceValidationError(f"Screen {index + 1}: a text screen needs text.")
        data = {"value": str(value)}
    screen = {
        "name": str(raw.get("name") or f"screen {index + 1}"),
        "action": action,
        "data": data,
        "duration": _seconds(raw.get("duration"), DEFAULT_SCREEN_SECONDS),
    }
    if raw.get("show_if"):
        screen["show_if"] = str(raw["show_if"])
    # A list of data to take turns with: each time the screen comes up, the
    # next one is laid over `data` (a photo album: show_drawing with a
    # different name each round).
    rotate = raw.get("rotate")
    if rotate:
        if (
            not isinstance(rotate, list)
            or len(rotate) > MAX_SCREENS
            or not all(isinstance(item, dict) for item in rotate)
        ):
            raise ServiceValidationError(
                f"Screen {index + 1}: rotate must be a list of at most {MAX_SCREENS} mappings."
            )
        if action == "text":
            raise ServiceValidationError(f"Screen {index + 1}: a text screen cannot rotate.")
        screen["rotate"] = rotate
    # The transition into this screen; "" or missing: the carousel's own.
    if raw.get("transition"):
        screen["transition"] = normalize_transition(raw["transition"])
    # What the LED Panels page built the screen from (a sensor, the weather,
    # the calendar...), so it can be edited in that form again. Not used here.
    if isinstance(raw.get("widget"), dict):
        screen["widget"] = raw["widget"]
    return screen


def normalize_screens(raw: Any) -> list[dict[str, Any]]:
    if not isinstance(raw, list):
        raise ServiceValidationError("screens must be a list.")
    if len(raw) > MAX_SCREENS:
        raise ServiceValidationError(f"A carousel holds at most {MAX_SCREENS} screens.")
    screens = [normalize_screen(item, i) for i, item in enumerate(raw)]
    names = [s["name"] for s in screens]
    if len(set(names)) != len(names):
        raise ServiceValidationError("Every screen needs a different name.")
    return screens


async def _render_templates(hass: HomeAssistant, value: Any) -> Any:
    """Render every string holding a template, anywhere in the data."""
    if isinstance(value, str):
        if "{{" not in value and "{%" not in value:
            return value
        from homeassistant.helpers.template import Template

        return Template(value, hass).async_render(parse_result=False)
    if isinstance(value, dict):
        return {k: await _render_templates(hass, v) for k, v in value.items()}
    if isinstance(value, list):
        return [await _render_templates(hass, v) for v in value]
    return value


async def _condition_true(hass: HomeAssistant, template: str) -> bool:
    from homeassistant.helpers.template import Template, result_as_boolean

    return result_as_boolean(Template(template, hass).async_render(parse_result=False))


class Carousel:
    """The screens and notifications of one panel or group."""

    def __init__(
        self,
        hass: HomeAssistant,
        key: str,
        display_entity_id: Callable[[], str | None],
        *,
        store: Any = None,
        render: Renderer | None = None,
        condition: Condition | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.hass = hass
        self.key = key
        self._display_entity_id = display_entity_id
        self._store = store if store is not None else Store(
            hass, STORAGE_VERSION, f"{DOMAIN}.carousel_{key}"
        )
        self._render = render or (lambda value: _render_templates(hass, value))
        self._condition = condition or (lambda template: _condition_true(hass, template))
        self._clock = clock

        self.enabled = False
        self.screens: list[dict[str, Any]] = []
        self.transition = NO_TRANSITION
        self.theme: dict[str, Any] = dict(DEFAULT_THEME)
        # Text typed into the Display (or set by an automation) changes with
        # the same transition as the screens.
        self.transition_text = True
        self._position = -1
        self._notes: list[tuple[int, int, dict[str, Any]]] = []  # heap: (-priority, order, note)
        self._order = itertools.count()
        self._wake = asyncio.Event()
        self._task: asyncio.Task | None = None
        self._listeners: list[Callable[[], None]] = []
        # Set by the Display entity: shows text as if typed into it.
        self.show_text: Callable[[str], Awaitable[None]] | None = None

        # Shown until unpinned, in front of screens and notifications (only a
        # critical notification still goes first). Used by the wake light.
        self._pinned: dict[str, Any] | None = None
        # Per rotating screen: which of its turns was shown last.
        self._turns: dict[str, int] = {}

        # What is on the panel now: ("screen", screen), ("notification", note)
        # or ("pinned", item).
        self.current: tuple[str, dict[str, Any]] | None = None
        self._current_started = 0.0
        self._current_length = 0.0

    # --- state ---------------------------------------------------------------

    async def async_load(self) -> None:
        stored = await self._store.async_load() or {}
        try:
            self.screens = normalize_screens(stored.get("screens", []))
        except ServiceValidationError as err:
            _LOGGER.warning("Ignoring the stored carousel of %s: %s", self.key, err)
            self.screens = []
        self.enabled = bool(stored.get("enabled", False))
        try:
            self.transition = normalize_transition(stored.get("transition") or NO_TRANSITION)
            self.theme = normalize_theme(stored.get("theme") or DEFAULT_THEME)
            self.transition_text = bool(stored.get("transition_text", True))
        except ServiceValidationError as err:
            _LOGGER.warning("Ignoring the stored carousel style of %s: %s", self.key, err)

    async def _async_save(self) -> None:
        await self._store.async_save({
            "enabled": self.enabled, "screens": self.screens,
            "transition": self.transition, "theme": self.theme,
            "transition_text": self.transition_text,
        })

    def add_listener(self, listener: Callable[[], None]) -> Callable[[], None]:
        self._listeners.append(listener)
        return lambda: self._listeners.remove(listener)

    def _changed(self) -> None:
        for listener in list(self._listeners):
            try:
                listener()
            except Exception:  # noqa: BLE001 - one broken listener must not stop the rest
                _LOGGER.exception("Carousel listener failed")

    @property
    def current_name(self) -> str | None:
        if self.current is None:
            return None
        kind, item = self.current
        if kind == "notification":
            return f"notification: {item['name']}"
        return item["name"]

    @property
    def queued(self) -> int:
        return len(self._notes)

    # --- control -------------------------------------------------------------

    def start(self) -> None:
        if self._task is None or self._task.done():
            self._task = self.hass.async_create_background_task(
                self._run(), name=f"{DOMAIN} carousel {self.key}"
            )

    async def async_stop(self) -> None:
        task, self._task = self._task, None
        if task is not None:
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass

    async def async_set_enabled(self, enabled: bool) -> None:
        self.enabled = enabled
        await self._async_save()
        if self.current and self.current[0] == "screen" and not enabled:
            self.current = None
        self._wake.set()
        self._changed()

    async def async_set_screens(self, screens: list[dict[str, Any]], enabled: bool | None = None) -> None:
        self.screens = normalize_screens(screens)
        self._position = -1
        if enabled is not None:
            self.enabled = enabled
        await self._async_save()
        self._interrupt_screen()
        self._changed()

    async def async_set_style(
        self, transition: str | None = None, theme: Any = None, transition_text: bool | None = None,
    ) -> None:
        """Change the transition, the colour theme and/or whether typed text uses it."""
        if transition is not None:
            self.transition = normalize_transition(transition)
        if transition_text is not None:
            self.transition_text = bool(transition_text)
        if theme is not None:
            self.theme = normalize_theme(theme)
        await self._async_save()
        self._changed()

    async def async_put_screen(self, screen: dict[str, Any], position: int | None = None) -> None:
        """Add a screen, or replace the one with the same name."""
        new = normalize_screen(screen, len(self.screens))
        screens = [s for s in self.screens if s["name"] != new["name"]]
        replaced = len(screens) != len(self.screens)
        if replaced and position is None:
            index = next(i for i, s in enumerate(self.screens) if s["name"] == new["name"])
            screens.insert(index, new)
        elif position is None:
            screens.append(new)
        else:
            screens.insert(max(0, min(len(screens), position - 1)), new)
        if len(screens) > MAX_SCREENS:
            raise ServiceValidationError(f"A carousel holds at most {MAX_SCREENS} screens.")
        self.screens = screens
        await self._async_save()
        self._changed()

    async def async_remove_screen(self, name: str) -> bool:
        screens = [s for s in self.screens if s["name"] != name]
        if len(screens) == len(self.screens):
            return False
        self.screens = screens
        self._position = min(self._position, len(screens) - 1)
        await self._async_save()
        if self.current and self.current[0] == "screen" and self.current[1]["name"] == name:
            self._interrupt_screen()
        self._changed()
        return True

    def next_screen(self) -> None:
        self._interrupt_screen()

    @property
    def pinned(self) -> dict[str, Any] | None:
        return self._pinned

    def pin(self, item: dict[str, Any]) -> None:
        """Show this until unpin(); replaces whatever is on the panel now."""
        self._pinned = normalize_screen({**item, "duration": item.get("duration", MAX_SECONDS)})
        self._wake.set()
        self._changed()

    def unpin(self) -> None:
        if self._pinned is None:
            return
        self._pinned = None
        self._wake.set()
        self._changed()

    def notify(
        self,
        *,
        name: str,
        action: str = "text",
        data: dict[str, Any] | None = None,
        text: str | None = None,
        duration: float | None = None,
        priority: str = "normal",
    ) -> None:
        """Queue a notification; it replaces a queued one of the same name."""
        if priority not in PRIORITIES:
            raise ServiceValidationError(f"priority must be one of {', '.join(PRIORITIES)}.")
        note = normalize_screen(
            {"name": name, "action": action, "data": data or {}, "text": text,
             "duration": duration if duration is not None else DEFAULT_NOTIFICATION_SECONDS},
        )
        note["priority"] = PRIORITIES[priority]
        self._notes = [entry for entry in self._notes if entry[2]["name"] != name]
        if len(self._notes) >= MAX_QUEUED_NOTIFICATIONS:
            raise ServiceValidationError("Too many notifications are waiting already.")
        heapq.heapify(self._notes)
        heapq.heappush(self._notes, (-note["priority"], next(self._order), note))
        if self._outranks(note):
            self._wake.set()
        self._changed()

    def dismiss(self, name: str | None = None) -> int:
        """Drop queued notifications (one by name, or all) and end a shown one."""
        before = len(self._notes)
        self._notes = [e for e in self._notes if name is not None and e[2]["name"] != name]
        heapq.heapify(self._notes)
        removed = before - len(self._notes)
        if self.current and self.current[0] == "notification" and (
            name is None or self.current[1]["name"] == name
        ):
            self.current = (self.current[0], {**self.current[1], "_dismissed": True})
            self._wake.set()
            removed += 1
        self._changed()
        return removed

    def _outranks(self, note: dict[str, Any]) -> bool:
        if self.current is None:
            return True
        kind, item = self.current
        if kind == "pinned":
            return note["priority"] >= PRIORITIES["critical"]
        if kind == "screen":
            return note["priority"] >= PRIORITIES["normal"]
        return note["priority"] > item["priority"]

    def _interrupt_screen(self) -> None:
        if self.current is None or self.current[0] == "screen":
            self._wake.set()

    # --- the loop ------------------------------------------------------------

    async def _next_item(self) -> tuple[str, dict[str, Any]] | None:
        if self._pinned is not None:
            if self._notes and -self._notes[0][0] >= PRIORITIES["critical"]:
                return ("notification", heapq.heappop(self._notes)[2])
            return ("pinned", self._pinned)
        if self._notes:
            return ("notification", heapq.heappop(self._notes)[2])
        if not self.enabled or not self.screens:
            return None
        for _ in range(len(self.screens)):
            self._position = (self._position + 1) % len(self.screens)
            screen = self.screens[self._position]
            if "show_if" not in screen:
                return ("screen", screen)
            try:
                if await self._condition(screen["show_if"]):
                    return ("screen", screen)
            except Exception as err:  # noqa: BLE001 - a bad template skips the screen
                _LOGGER.warning("Carousel screen '%s': show_if failed: %s", screen["name"], err)
        return None

    async def _show(self, item: dict[str, Any], kind: str = "screen") -> None:
        # The wake light changes its picture step by step; a transition per
        # step would only slow it down.
        transition = None if kind == "pinned" else (item.get("transition") or self.transition)
        with use_transition(transition, self.theme["accent"]):
            await self._show_item(item)

    async def _show_item(self, item: dict[str, Any]) -> None:
        entity_id = self._display_entity_id()
        if not entity_id:
            _LOGGER.debug("Carousel %s: the Display entity is not there yet", self.key)
            return
        if item["action"] == "text":
            # Straight to the Display, not through text.set_value: a panel's
            # Auto Update switch must not silence its own carousel. The
            # Display renders the templates itself.
            if self.show_text is None:
                _LOGGER.debug("Carousel %s: the Display entity is not there yet", self.key)
                return
            await self.show_text(item["data"]["value"])
            return
        data = item["data"]
        rotate = item.get("rotate")
        if rotate:
            turn = (self._turns.get(item["name"], -1) + 1) % len(rotate)
            self._turns[item["name"]] = turn
            data = {**data, **rotate[turn]}
        data = await self._render(apply_theme(data, self.theme))
        await self.hass.services.async_call(
            DOMAIN, item["action"], {"entity_id": entity_id, **data}, blocking=True
        )

    async def _run(self) -> None:
        while True:
            self._wake.clear()
            item = await self._next_item()
            if item is None:
                self.current = None
                self._changed()
                await self._wake.wait()
                continue

            kind, entry = item
            self.current = item
            self._changed()
            started = self._clock()
            try:
                await self._show(entry, kind)
            except asyncio.CancelledError:
                raise
            except Exception as err:  # noqa: BLE001 - one failing screen must not stop the loop
                _LOGGER.warning("Carousel %s: '%s' failed: %s", self.key, entry["name"], err)

            if kind == "pinned":
                # Stays until something changes; then the loop decides again.
                await self._wake.wait()
                continue

            # Time spent sending counts towards the screen's time.
            remaining = entry["duration"] - (self._clock() - started)
            interrupted = False
            if remaining > 0:
                try:
                    await asyncio.wait_for(self._wake.wait(), remaining)
                    interrupted = True
                except TimeoutError:
                    pass

            current = self.current
            if (
                interrupted
                and kind == "notification"
                and current is not None
                and not current[1].get("_dismissed")
            ):
                # Cut short by a higher priority: show it again for what was left.
                left = entry["duration"] - (self._clock() - started)
                if left >= MIN_SECONDS:
                    heapq.heappush(
                        self._notes,
                        (-entry["priority"], next(self._order), {**entry, "duration": left}),
                    )
            if not interrupted and kind == "notification" and not self._notes and not (
                self.enabled and self.screens
            ):
                # Nothing follows: leave the notification on the panel.
                self.current = None
                self._changed()


def get_carousel(hass: HomeAssistant, entry_id: str) -> Carousel:
    carousel = hass.data.get(CAROUSELS_KEY, {}).get(entry_id)
    if carousel is None:
        raise ServiceValidationError("This display has no carousel (is it still being set up?).")
    return carousel


async def async_setup_carousel(hass: HomeAssistant, entry: Any, address: str) -> Carousel:
    """Create, load and (once Home Assistant runs) start the carousel of an entry."""
    from homeassistant.helpers.start import async_at_started

    from .common import get_entity_id_by_unique_id

    carousel = Carousel(
        hass, address,
        lambda: get_entity_id_by_unique_id(hass, address, "text_display", "text"),
    )
    await carousel.async_load()
    hass.data.setdefault(CAROUSELS_KEY, {})[entry.entry_id] = carousel

    # A coroutine function, so Home Assistant runs it on the event loop. A
    # plain function without @callback would run in a worker thread, where
    # starting the loop is refused -- and the carousel would never run.
    async def _start(_hass: HomeAssistant) -> None:
        carousel.start()

    entry.async_on_unload(async_at_started(hass, _start))
    return carousel


async def async_unload_carousel(hass: HomeAssistant, entry_id: str) -> None:
    carousel = hass.data.get(CAROUSELS_KEY, {}).pop(entry_id, None)
    if carousel is not None:
        await carousel.async_stop()


class CarouselActions:
    """The carousel and notification actions of a Display entity.

    Mixed into the Display of a panel and of a group. A group handles them
    itself rather than handing them to its members: the group has its own
    carousel, which shows its screens across the whole group.
    """

    hass: HomeAssistant

    @property
    def _carousel_entry_id(self) -> str:
        raise NotImplementedError

    def _carousel(self) -> Carousel:
        return get_carousel(self.hass, self._carousel_entry_id)

    def _attach_carousel(self) -> None:
        carousel = self.hass.data.get(CAROUSELS_KEY, {}).get(self._carousel_entry_id)
        if carousel is not None:
            carousel.show_text = self._carousel_show_text

    async def _carousel_show_text(self, value: str) -> None:
        raise NotImplementedError

    def _typed_transition(self) -> contextlib.AbstractContextManager[None]:
        """The carousel's transition for text sent by hand, when that is on."""
        carousel = self.hass.data.get(CAROUSELS_KEY, {}).get(self._carousel_entry_id)
        if carousel is None or not carousel.transition_text:
            return contextlib.nullcontext()
        return use_transition(carousel.transition, carousel.theme["accent"])

    async def async_set_carousel(
        self,
        screens: list[dict[str, Any]] | None = None,
        enabled: bool | None = None,
        transition: str | None = None,
        theme: dict[str, Any] | None = None,
        transition_text: bool | None = None,
    ) -> None:
        """Replace all screens and/or change the style (service: set_carousel)."""
        carousel = self._carousel()
        if transition is not None or theme is not None or transition_text is not None:
            await carousel.async_set_style(transition, theme, transition_text)
        if screens is not None:
            await carousel.async_set_screens(screens, enabled)
        elif enabled is not None:
            await carousel.async_set_enabled(enabled)

    async def async_carousel_add_screen(self, position: int | None = None, **screen: Any) -> None:
        """Add or replace one screen by name (service: carousel_add_screen)."""
        await self._carousel().async_put_screen(screen, position)

    async def async_carousel_remove_screen(self, name: str) -> None:
        """Remove one screen by name (service: carousel_remove_screen)."""
        if not await self._carousel().async_remove_screen(name):
            raise ServiceValidationError(f"The carousel has no screen called '{name}'.")

    async def async_carousel_next(self) -> None:
        """Skip to the next screen (service: carousel_next)."""
        self._carousel().next_screen()

    async def async_show_notification(self, **kwargs: Any) -> None:
        """Queue a notification (service: show_notification)."""
        self._carousel().notify(**kwargs)

    async def async_dismiss_notification(self, name: str | None = None) -> None:
        """Drop notifications (service: dismiss_notification)."""
        self._carousel().dismiss(name)

    async def async_set_wake_light(self, mode: str | None = None, **settings: Any) -> None:
        """Change the wake light's settings or colour (service: set_wake_light)."""
        from .wakelight import get_wake_light

        await get_wake_light(self.hass, self._carousel_entry_id).async_configure(mode, **settings)

    async def async_set_schedule(
        self, enabled: bool | None = None, blocks: list[dict[str, Any]] | None = None,
    ) -> None:
        """Change the week schedule (service: set_schedule)."""
        from .schedule import get_schedule

        await get_schedule(self.hass, self._carousel_entry_id).async_configure(enabled, blocks)

    async def async_set_walkers(self, **settings: Any) -> None:
        """Change when animals walk across the panel (service: set_walkers)."""
        from .walkers import get_walkers

        await get_walkers(self.hass, self._carousel_entry_id).async_configure(**settings)

    async def async_show_walker(
        self, animal: str | None = None, drawing: str | None = None, figure: str | None = None,
    ) -> None:
        """Let an animal, drawing or own figure walk across now (service: show_walker)."""
        from .walkers import get_walkers

        who = f"figure:{figure}" if figure else f"drawing:{drawing}" if drawing else animal
        walked = await get_walkers(self.hass, self._carousel_entry_id).walk(who, check=False)
        if not walked:
            raise HomeAssistantError(
                "Nothing walked: the panel shows no picture to walk over (plain text), "
                "or the walk could not be sent."
            )
