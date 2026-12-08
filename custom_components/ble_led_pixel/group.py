"""Panel groups: several panels driven as one.

A group is a config entry of its own. It owns no Bluetooth link: everything
it does goes through its members, which stay ordinary panels that can still
be used on their own.

The modes:

* mirror -- every member shows the same content. An action aimed at the
  group is handed to each member's own Display entity, so it gets exactly the
  same validation, rendering and preview as when aimed at that panel.
* span_horizontal / span_vertical / span_grid -- the members form one
  canvas: left to right (two 64x16 panels make 128x16), top to bottom
  (64x32), or four of them as 2x2 (128x32). Pictures are rendered for the
  whole canvas and cut into one piece per panel. See group_span.py.
"""
from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable, Iterable
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo

from .const import (
    CONF_ADDRESS,
    CONF_ENTRY_TYPE,
    CONF_GROUP_MODE,
    CONF_MEMBERS,
    CONF_NAME,
    DISPLAYS_KEY,
    DOMAIN,
    ENTRY_TYPE_GROUP,
    GROUP_MODE_MIRROR,
)
from .preview import KIND_PLACEHOLDER, PanelPreview

_LOGGER = logging.getLogger(__name__)


def is_group_entry(entry: ConfigEntry) -> bool:
    """Whether a config entry is a panel group rather than a panel."""
    return entry.data.get(CONF_ENTRY_TYPE) == ENTRY_TYPE_GROUP


def group_settings(entry: ConfigEntry) -> tuple[list[str], str]:
    """Members and mode of a group; the options flow overrides the setup."""
    members = entry.options.get(CONF_MEMBERS, entry.data.get(CONF_MEMBERS, []))
    mode = entry.options.get(CONF_GROUP_MODE, entry.data.get(CONF_GROUP_MODE, GROUP_MODE_MIRROR))
    return list(members), mode


def group_unique_prefix(entry_id: str) -> str:
    """What a group uses where a panel uses its Bluetooth address."""
    return f"group_{entry_id}"


class PanelGroup:
    """The runtime side of a group entry, stored where a panel keeps its API."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self._hass = hass
        self.entry_id = entry.entry_id
        self.name: str = entry.data[CONF_NAME]
        self.members, self.mode = group_settings(entry)
        self.address = group_unique_prefix(entry.entry_id)
        self.preview = PanelPreview(hass, self.address, lambda: self.is_connected)
        # Width and height of the whole group, once known (see group_span.py).
        self._device_info: dict[str, Any] | None = None
        # Told when a member reports its size, so the group's size follows.
        self._size_listeners: list[Callable[[], None]] = []
        self._member_watches: dict[str, tuple[Any, Callable[[], None]]] = {}
        # Sends the last thing shown on the group again (see async_resync).
        self._last_shown: Callable[[], Awaitable[Any]] | None = None

    # --- resync ------------------------------------------------------------

    def remember(self, replay: Callable[[], Awaitable[Any]]) -> None:
        """Keep how to send what the group shows now, for async_resync."""
        self._last_shown = replay

    async def async_resync(self) -> None:
        """Send the last text, picture or action to every member again.

        The members run their own animations and scrolling, so after a while
        (or after one missed a message) they drift apart. Sending the same
        thing to all of them at once starts them together again.
        """
        if self._last_shown is None:
            raise HomeAssistantError(
                f"Nothing has been shown on group '{self.name}' since it was set up."
            )
        await self._last_shown()

    # --- members -----------------------------------------------------------

    def member_apis(self) -> list[Any]:
        """The members' APIs in group order, skipping panels not set up."""
        store = self._hass.data.get(DOMAIN, {})
        apis = []
        for entry_id in self.members:
            api = store.get(entry_id)
            # A group can never be a member, but be safe against hand-edited data.
            if api is None or isinstance(api, PanelGroup):
                continue
            apis.append(api)
        return apis

    def member_displays(self) -> list[Any]:
        """The members' Display text entities in group order."""
        displays = self._hass.data.get(DISPLAYS_KEY, {})
        return [displays[eid] for eid in self.members if eid in displays]

    def member_addresses(self) -> list[str]:
        """Bluetooth addresses of the members, for looking up their entities."""
        addresses = []
        for entry_id in self.members:
            entry = self._hass.config_entries.async_get_entry(entry_id)
            if entry is not None and CONF_ADDRESS in entry.data:
                addresses.append(entry.data[CONF_ADDRESS])
        return addresses

    @property
    def is_connected(self) -> bool:
        """A group counts as connected while any member is."""
        return any(getattr(api, "is_connected", False) for api in self.member_apis())

    # The preview image entity reads these two, as it does on a panel API.
    @property
    def device_info(self) -> dict[str, Any] | None:
        """Width and height of the whole group, from what the members know.

        Worked out from the members' sizes as soon as they have reported
        them, so the card and the pixel editor get the full canvas (64x32 for
        two stacked 64x16 panels) before anything was sent to the group.
        """
        size = self.known_size()
        if size is not None:
            return {"width": size[0], "height": size[1]}
        return self._device_info

    def known_size(self) -> tuple[int, int] | None:
        """The group's canvas size, or None while a member's size is unknown."""
        sizes = []
        for api in self.member_apis():
            try:
                width, height = api._known_dimensions()
            except Exception:  # noqa: BLE001 - a member without a size yet
                return None
            if not width or not height:
                return None
            sizes.append((int(width), int(height)))
        if not sizes or len(sizes) != len(self.members):
            return None
        if self.mode == GROUP_MODE_MIRROR:
            return sizes[0]
        from .group_span import layout_boxes

        try:
            _boxes, width, height = layout_boxes(self.mode, sizes)
        except ValueError:
            return None
        return width, height

    def add_size_listener(self, listener: Callable[[], None]) -> Callable[[], None]:
        """Call listener when the group's size may have changed; returns a remover."""
        self._size_listeners.append(listener)
        self.watch_members()

        def remove() -> None:
            if listener in self._size_listeners:
                self._size_listeners.remove(listener)

        return remove

    def watch_members(self) -> None:
        """Follow the size reports of every member that is set up now.

        Called again when a member panel is (re)loaded, because members can
        be set up after the group.
        """
        store = self._hass.data.get(DOMAIN, {})
        changed = False
        for entry_id in self.members:
            api = store.get(entry_id)
            if api is None or isinstance(api, PanelGroup):
                continue
            watched = self._member_watches.get(entry_id)
            if watched is not None and watched[0] is api:
                continue
            if watched is not None:
                watched[1]()
            self._member_watches[entry_id] = (api, api.add_device_info_listener(self._size_changed))
            changed = True
        if changed:
            self._size_changed()

    def _size_changed(self) -> None:
        for listener in list(self._size_listeners):
            try:
                listener()
            except Exception:  # noqa: BLE001
                _LOGGER.exception("Group size listener failed")

    def _resolved_dimensions(self, info: dict[str, Any]) -> tuple[int, int]:
        return info["width"], info["height"]

    # --- fan-out -----------------------------------------------------------

    async def async_each(
        self,
        what: str,
        targets: Iterable[Any],
        call: Callable[[Any], Awaitable[Any]],
    ) -> list[Any]:
        """Run `call` for every target at once; fail only when all of them fail.

        The members are sent to in parallel, so they change as close together
        as Bluetooth allows. A member that is switched off or out of range
        must not stop the others, so a partial failure is only logged.
        """
        targets = list(targets)
        if not targets:
            raise HomeAssistantError(
                f"Group '{self.name}' has no member panel that is set up right now."
            )
        results = await asyncio.gather(*(call(t) for t in targets), return_exceptions=True)
        errors = [r for r in results if isinstance(r, BaseException)]
        if errors and len(errors) == len(results):
            first = errors[0]
            if isinstance(first, HomeAssistantError):
                raise first
            raise HomeAssistantError(f"{what} failed on every panel of '{self.name}': {first}") from first
        for err in errors:
            _LOGGER.warning("%s failed on one panel of group '%s': %s", what, self.name, err)
        return results

    def copy_preview(self, source: PanelPreview) -> None:
        """Show on the group's card what a mirrored member now shows."""
        try:
            if source.kind == KIND_PLACEHOLDER:
                meta = dict(source.meta)
                label = meta.pop("label", "")
                self.preview.set_placeholder(label, **meta)
            elif source.image is not None:
                self.preview.set_image(
                    source.image, source.content_type, kind=source.kind, **source.meta
                )
        except Exception as err:  # noqa: BLE001 - the preview is cosmetic
            _LOGGER.debug("Could not copy the preview to group '%s': %s", self.name, err)


def group_device_info(group: PanelGroup) -> DeviceInfo:
    """The device registry entry of a group."""
    return DeviceInfo(
        identifiers={(DOMAIN, group.address)},
        name=group.name,
        manufacturer="BLE LED Pixel Display",
        model="Panel group",
    )


@callback
def async_describe_on_off_states(hass: HomeAssistant, registry: Any) -> None:
    """Nothing to describe.

    Home Assistant's group integration reads the ``group.py`` of every
    integration as its group platform. This file is about panel groups, not
    entity groups, so it adds no on/off states; without this function Home
    Assistant logs an error at every start.
    """
