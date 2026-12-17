"""Entities of a panel group: Display, power, brightness and preview.

A group's power switch and brightness slider do not talk to the panels
directly: they call the members' own switch and number entities through
Home Assistant, so every member's state stays right in the interface.
"""
from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.image import ImageEntity
from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.components.switch import SwitchEntity
from homeassistant.components.text import TextEntity, TextMode
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers.restore_state import RestoreEntity

from .carousel import CarouselActions
from .common import get_entity_id_by_unique_id, resolve_template_variables
from .const import SPAN_MODES
from .group import PanelGroup, group_device_info
from .image import BleLedPixelPreviewImage

_LOGGER = logging.getLogger(__name__)

# Display actions a mirror group hands to each member's Display entity.
# Every entity action of the text platform must be here: Home Assistant
# calls the method on every targeted entity, groups included.
MIRRORED_ACTIONS: tuple[str, ...] = (
    "send_mdi_icon",
    "send_text",
    "send_test_pattern",
    "send_layout",
    "send_image_file",
    "send_photo",
    "send_image_data",
    "show_drawing",
    "show_gallery_image",
    "preload_gallery",
    "show_emoji",
    "show_slot",
    "show_preset",
    "set_scoreboard",
    "set_countdown",
    "set_stopwatch",
    "delete_slot",
    "delete_all_slots",
)

# Actions that only touch what is stored on each panel, so they are handed to
# every member even when the group spans: the members keep matching slots.
SLOT_ACTIONS: tuple[str, ...] = ("show_slot", "delete_slot", "delete_all_slots")


class BleLedPixelGroupDisplay(CarouselActions, TextEntity, RestoreEntity):
    """The Display of a group: text typed here, and every display action."""

    _attr_has_entity_name = True
    _attr_mode = TextMode.TEXT
    _attr_native_max = 500
    _attr_icon = "mdi:view-column"

    def __init__(self, hass: HomeAssistant, group: PanelGroup) -> None:
        self.hass = hass
        self._group = group
        self._attr_name = "Display"
        self._attr_unique_id = f"{group.address}_text_display"
        self._attr_device_info = group_device_info(group)
        self._current_text = ""

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self._attach_carousel()
        last_state = await self.async_get_last_state()
        if last_state is not None and last_state.state not in ("unknown", "unavailable"):
            self._current_text = last_state.state

    @property
    def _carousel_entry_id(self) -> str:
        return self._group.entry_id

    async def _carousel_show_text(self, value: str) -> None:
        # The carousel has set the transition (or none, for the wake light).
        await self._show_value(value)

    @property
    def native_value(self) -> str | None:
        return self._current_text

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"mode": self._group.mode, "members": len(self._group.members)}

    async def async_set_value(self, value: str) -> None:
        """Show text on the whole group.

        Unlike a panel's Display this always sends: a group has no Auto Update
        switch of its own, and writing to the group is a request to show it.
        """
        with self._typed_transition():
            await self._show_value(value)

    async def _show_value(self, value: str) -> None:
        self._current_text = value
        self.async_write_ha_state()
        self._group.remember(lambda: self._show_value(value))
        resolved = await resolve_template_variables(self.hass, value)
        text = resolved.replace("\\n", "\n").replace("\\t", "\t")

        if self._group.mode in SPAN_MODES:
            from .group_span import async_span_text_value

            await async_span_text_value(self.hass, self._group, text)
            return

        async def show(display: Any) -> None:
            # The member keeps its own colours, font and mode for the text,
            # exactly as if it had been typed into that panel's Display.
            display._current_text = value
            display.async_write_ha_state()
            await display._update_display(text)

        displays = self._group.member_displays()
        await self._group.async_each("Showing text", displays, show)
        self._group.copy_preview(displays[0]._api.preview)

    async def _run_action(self, action: str, kwargs: dict[str, Any]) -> None:
        """Hand a display action to the members, or render it across them."""
        if action not in SLOT_ACTIONS or action == "show_slot":
            self._group.remember(lambda: self._run_action(action, dict(kwargs)))
        if self._group.mode in SPAN_MODES and action not in SLOT_ACTIONS:
            from .group_span import SPAN_ACTIONS

            handler = SPAN_ACTIONS.get(action)
            if handler is None:
                raise ServiceValidationError(
                    f"{action} is not available for a group that spans its "
                    "panels. Use send_layout, send_text, send_image_file, "
                    "send_photo, send_image_data, show_drawing, send_mdi_icon or "
                    "show_gallery_image, or switch the group to mirror."
                )
            await handler(self.hass, self._group, **kwargs)
            return

        displays = self._group.member_displays()
        await self._group.async_each(
            action, displays, lambda display: getattr(display, f"async_{action}")(**kwargs)
        )
        if action not in SLOT_ACTIONS or action == "show_slot":
            self._group.copy_preview(displays[0]._api.preview)


def _make_action(action: str):
    async def method(self: BleLedPixelGroupDisplay, **kwargs: Any) -> None:
        await self._run_action(action, kwargs)

    method.__name__ = f"async_{action}"
    method.__doc__ = f"Run {action} on the group (service: {action})."
    return method


for _action in MIRRORED_ACTIONS:
    setattr(BleLedPixelGroupDisplay, f"async_{_action}", _make_action(_action))


async def _call_members(
    hass: HomeAssistant,
    group: PanelGroup,
    platform: str,
    suffix: str,
    service: str,
    data: dict[str, Any] | None = None,
) -> None:
    """Call a service on one entity of every member, e.g. each power switch."""
    entity_ids = [
        entity_id
        for address in group.member_addresses()
        if (entity_id := get_entity_id_by_unique_id(hass, address, suffix, platform))
    ]
    if not entity_ids:
        raise HomeAssistantError(f"Group '{group.name}' has no member panel set up right now.")
    await hass.services.async_call(
        platform, service, {"entity_id": entity_ids, **(data or {})}, blocking=True
    )


class BleLedPixelGroupPower(SwitchEntity, RestoreEntity):
    """Switch every member on or off."""

    _attr_has_entity_name = True
    _attr_name = None  # the group's main switch takes the device name

    def __init__(self, hass: HomeAssistant, group: PanelGroup) -> None:
        self.hass = hass
        self._group = group
        self._attr_unique_id = f"{group.address}_power"
        self._attr_device_info = group_device_info(group)
        self._attr_is_on = True

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last_state = await self.async_get_last_state()
        if last_state is not None and last_state.state in ("on", "off"):
            self._attr_is_on = last_state.state == "on"

    async def async_turn_on(self, **kwargs: Any) -> None:
        await _call_members(self.hass, self._group, "switch", "power", "turn_on")
        self._attr_is_on = True
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        await _call_members(self.hass, self._group, "switch", "power", "turn_off")
        self._attr_is_on = False
        self.async_write_ha_state()


class BleLedPixelGroupBrightness(NumberEntity, RestoreEntity):
    """Set every member's brightness at once."""

    _attr_has_entity_name = True
    _attr_mode = NumberMode.SLIDER
    _attr_native_min_value = 1
    _attr_native_max_value = 100
    _attr_native_step = 1
    _attr_icon = "mdi:brightness-6"

    def __init__(self, hass: HomeAssistant, group: PanelGroup) -> None:
        self.hass = hass
        self._group = group
        self._attr_name = "Brightness"
        self._attr_unique_id = f"{group.address}_brightness"
        self._attr_device_info = group_device_info(group)
        self._attr_native_value = 50

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last_state = await self.async_get_last_state()
        if last_state is not None:
            try:
                value = int(float(last_state.state))
            except (TypeError, ValueError):
                return
            if 1 <= value <= 100:
                self._attr_native_value = value

    async def async_set_native_value(self, value: float) -> None:
        await _call_members(
            self.hass, self._group, "number", "brightness", "set_value", {"value": int(value)}
        )
        self._attr_native_value = int(value)
        self.async_write_ha_state()


class BleLedPixelGroupPreview(BleLedPixelPreviewImage):
    """What the group shows, for the dashboard card (the whole canvas)."""

    def __init__(self, hass: HomeAssistant, group: PanelGroup) -> None:
        super().__init__(hass, group, group.address, group.name)
        self._attr_device_info = group_device_info(group)

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        # The width and height attributes follow the members' sizes; the
        # pixel editor reads them to size its canvas.
        self.async_on_remove(self._group_obj.add_size_listener(self.async_write_ha_state))

    @property
    def _group_obj(self) -> PanelGroup:
        return self._api
