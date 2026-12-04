"""Carousel entities of a panel or group: on/off, what is shown, next."""
from __future__ import annotations

from typing import Any

from homeassistant.components.button import ButtonEntity
from homeassistant.components.sensor import SensorEntity
from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo

from .carousel import Carousel, get_carousel


class _CarouselEntity:
    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, carousel: Carousel, address: str, device_info: DeviceInfo, key: str) -> None:
        self._carousel_obj = carousel
        self._attr_unique_id = f"{address}_{key}"
        self._attr_device_info = device_info

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()  # type: ignore[misc]
        self.async_on_remove(self._carousel_obj.add_listener(self.async_write_ha_state))  # type: ignore[attr-defined]


class CarouselSwitch(_CarouselEntity, SwitchEntity):
    """Run the carousel of screens, or stop it."""

    _attr_icon = "mdi:view-carousel"
    _attr_name = "Carousel"

    def __init__(self, carousel: Carousel, address: str, device_info: DeviceInfo) -> None:
        super().__init__(carousel, address, device_info, "carousel")

    @property
    def is_on(self) -> bool:
        return self._carousel_obj.enabled

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"screens": [s["name"] for s in self._carousel_obj.screens]}

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._carousel_obj.async_set_enabled(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._carousel_obj.async_set_enabled(False)


class CarouselScreenSensor(_CarouselEntity, SensorEntity):
    """What the carousel shows now: a screen's name, or a notification."""

    _attr_icon = "mdi:television-guide"
    _attr_name = "Carousel screen"

    def __init__(self, carousel: Carousel, address: str, device_info: DeviceInfo) -> None:
        super().__init__(carousel, address, device_info, "carousel_screen")

    @property
    def native_value(self) -> str | None:
        return self._carousel_obj.current_name

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"queued_notifications": self._carousel_obj.queued}


class CarouselNextButton(_CarouselEntity, ButtonEntity):
    """Skip to the next screen."""

    _attr_icon = "mdi:skip-next"
    _attr_name = "Next screen"

    def __init__(self, carousel: Carousel, address: str, device_info: DeviceInfo) -> None:
        super().__init__(carousel, address, device_info, "carousel_next")

    async def async_press(self) -> None:
        self._carousel_obj.next_screen()


def carousel_entities(
    hass: HomeAssistant, entry_id: str, address: str, device_info: DeviceInfo, kind: str
) -> list[Any]:
    """The carousel entity of one platform ('switch', 'sensor' or 'button')."""
    carousel = get_carousel(hass, entry_id)
    cls = {"switch": CarouselSwitch, "sensor": CarouselScreenSensor, "button": CarouselNextButton}[kind]
    return [cls(carousel, address, device_info)]
