"""Config flow for BLE LED Pixel Display integration."""
from __future__ import annotations

import logging
from typing import Any
from uuid import uuid4

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_NAME
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResult
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.selector import (
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import BleLedPixelAPI, BleLedPixelConnectionError, BleLedPixelTimeoutError
from .advertisement import PanelIdentity, parse_identity
from .bluetooth.scanner import discover_panels
from .group import is_group_entry
from .const import CONF_NAME as CONF_GROUP_NAME
from .const import (
    DOMAIN,
    CONF_ADDRESS,
    CONF_ENTRY_TYPE,
    CONF_GROUP_MODE,
    CONF_MEMBERS,
    ENTRY_TYPE_GROUP,
    GROUP_MODE_MIRROR,
    GROUP_MODE_SPAN_GRID,
    GROUP_MODES,
    SPAN_MODES,
    OPT_OVERRIDE_DIMENSIONS,
    OPT_PANEL_WIDTH,
    OPT_PANEL_HEIGHT,
    OPT_FORCE_FEATURES,
    OPT_REMOTE_BRANDS,
    OPT_VERTICAL_SCROLL,
    OPT_PASSWORD,
)

_LOGGER = logging.getLogger(__name__)

CHOICE_MANUAL = "manual"
CHOICE_ALL = "all"

# A group needs two panels to be a group, and the setup form names at most
# four positions for a spanning group (two of the usual 64x16 panels make a
# 128x16 canvas; four make 256x16).
GROUP_MIN_MEMBERS = 2
GROUP_MAX_MEMBERS = 4


def _panel_choices(hass: HomeAssistant) -> dict[str, str]:
    """Config entry id -> title of every set-up panel (groups left out)."""
    return {
        entry.entry_id: entry.title
        for entry in hass.config_entries.async_entries(DOMAIN)
        if not is_group_entry(entry) and entry.source != "ignore"  # SOURCE_IGNORE
    }


def _select(options: dict[str, str], multiple: bool = False) -> SelectSelector:
    return SelectSelector(
        SelectSelectorConfig(
            options=[{"value": k, "label": v} for k, v in options.items()],
            multiple=multiple,
            mode=SelectSelectorMode.DROPDOWN,
        )
    )


def _mode_selector() -> SelectSelector:
    return SelectSelector(
        SelectSelectorConfig(
            options=GROUP_MODES,
            mode=SelectSelectorMode.LIST,
            translation_key="group_mode",
        )
    )


def _members_schema(
    panels: dict[str, str], members: list[str], mode: str, name: str | None = None
) -> vol.Schema:
    """The form that picks a group's panels and mode (name only at setup)."""
    fields: dict[Any, Any] = {}
    if name is not None:
        fields[vol.Required(CONF_GROUP_NAME, default=name)] = str
    fields[vol.Required(CONF_MEMBERS, default=[m for m in members if m in panels])] = _select(
        panels, multiple=True
    )
    fields[vol.Required(CONF_GROUP_MODE, default=mode)] = _mode_selector()
    return vol.Schema(fields)


def _members_errors(members: list[str], mode: str | None = None) -> dict[str, str]:
    if len(members) < GROUP_MIN_MEMBERS:
        return {CONF_MEMBERS: "too_few_members"}
    if len(members) > GROUP_MAX_MEMBERS:
        return {CONF_MEMBERS: "too_many_members"}
    if mode == GROUP_MODE_SPAN_GRID and len(members) != 4:
        return {CONF_MEMBERS: "grid_needs_four"}
    return {}


def _order_schema(panels: dict[str, str], members: list[str]) -> vol.Schema:
    """One dropdown per position, preset to the current order.

    Positions run left to right, top to bottom, or for a grid row by row.
    """
    choices = {m: panels.get(m, m) for m in members}
    return vol.Schema(
        {
            vol.Required(f"position_{i + 1}", default=member): _select(choices)
            for i, member in enumerate(members)
        }
    )


def _order_from_input(user_input: dict[str, Any], members: list[str]) -> list[str] | None:
    """The chosen left-to-right order, or None when a panel is picked twice."""
    order = [user_input[f"position_{i + 1}"] for i in range(len(members))]
    return order if sorted(order) == sorted(members) else None


class CannotConnect(HomeAssistantError):
    """Error to indicate we cannot connect."""


class InvalidAddress(HomeAssistantError):
    """Error to indicate there is invalid address."""


async def validate_input(hass: HomeAssistant, data: dict[str, Any]) -> dict[str, Any]:
    """Validate the user input allows us to connect.

    Data has the keys from STEP_USER_DATA_SCHEMA with values provided by the user.
    """
    address = data[CONF_ADDRESS]

    # Create API instance with hass for Bluetooth proxy support
    api = BleLedPixelAPI(hass, address)
    
    try:
        # Test connection
        if not await api.connect():
            raise CannotConnect
        
        # Disconnect after successful test
        await api.disconnect()
        
    except BleLedPixelTimeoutError as err:
        raise CannotConnect from err
    except BleLedPixelConnectionError as err:
        raise CannotConnect from err
    except Exception as err:
        _LOGGER.exception("Unexpected exception")
        raise CannotConnect from err

    # Return info that you want to store in the config entry.
    return {"title": f"LED panel {address[-8:]}", "address": address}


class ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for BLE LED Pixel Display."""

    VERSION = 1

    def __init__(self):
        """Initialize config flow."""
        self._discovered_devices: dict[str, dict[str, Any]] = {}
        self._identity = PanelIdentity(None, None, None, None)
        # The group being set up, between the add_group and group_order steps.
        self._group: dict[str, Any] = {}

    def _identity_data(self) -> dict[str, Any]:
        """Entry data for the identity, empty when nothing could be read."""
        if self._identity.cid is None:
            return {}
        return {
            "cid": self._identity.cid,
            "pid": self._identity.pid,
            "around": self._identity.around,
            "adv_device_type": self._identity.device_type,
        }

    @staticmethod
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> "OptionsFlowHandler":
        """Get the options flow for this handler."""
        if is_group_entry(config_entry):
            return GroupOptionsFlowHandler()
        return OptionsFlowHandler()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle the initial step.

        With two or more panels set up, first ask whether to add a panel or
        a group of panels. Before that a group is pointless, so the flow goes
        straight to the panel list as it always did.
        """
        if user_input is None:
            if len(_panel_choices(self.hass)) >= GROUP_MIN_MEMBERS:
                return await self.async_step_choose()
            return await self._show_discovery_form()

        return await self._handle_device_selection(user_input)

    async def async_step_choose(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """The menu: add a panel or a group.

        A step of its own, not only a menu shown from the user step: Home
        Assistant runs the current step again by its step_id when the
        frontend (re)loads the flow, so that id must name a method.
        """
        return self.async_show_menu(step_id="choose", menu_options=["add_panel", "add_group"])

    async def async_step_add_panel(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Menu choice: add a panel. The list submits to the user step."""
        return await self._show_discovery_form()

    async def async_step_add_group(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Menu choice: combine set-up panels into a group."""
        panels = _panel_choices(self.hass)
        errors: dict[str, str] = {}
        if user_input is not None:
            members = list(user_input[CONF_MEMBERS])
            errors = _members_errors(members, user_input[CONF_GROUP_MODE])
            if not errors:
                self._group = {
                    CONF_GROUP_NAME: user_input[CONF_GROUP_NAME].strip() or "Panel group",
                    CONF_MEMBERS: members,
                    CONF_GROUP_MODE: user_input[CONF_GROUP_MODE],
                }
                if self._group[CONF_GROUP_MODE] in SPAN_MODES:
                    return await self.async_step_group_order()
                return await self._create_group()

        return self.async_show_form(
            step_id="add_group",
            data_schema=_members_schema(
                panels,
                list(user_input[CONF_MEMBERS]) if user_input else list(panels)[:GROUP_MIN_MEMBERS],
                user_input[CONF_GROUP_MODE] if user_input else GROUP_MODE_MIRROR,
                name=user_input[CONF_GROUP_NAME] if user_input else "Panel group",
            ),
            errors=errors,
        )

    async def async_step_group_order(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """For a spanning group: which panel sits where, left to right."""
        members = self._group[CONF_MEMBERS]
        errors: dict[str, str] = {}
        if user_input is not None:
            order = _order_from_input(user_input, members)
            if order is None:
                errors["base"] = "order_not_unique"
            else:
                self._group[CONF_MEMBERS] = order
                return await self._create_group()
        return self.async_show_form(
            step_id="group_order",
            data_schema=_order_schema(_panel_choices(self.hass), members),
            errors=errors,
        )

    async def _create_group(self) -> FlowResult:
        # A group has no hardware identity; a random id lets the same panels
        # take part in several groups (say one mirroring, one spanning).
        await self.async_set_unique_id(f"group_{uuid4().hex}")
        return self.async_create_entry(
            title=self._group[CONF_GROUP_NAME],
            data={CONF_ENTRY_TYPE: ENTRY_TYPE_GROUP, **self._group},
        )

    def _scan(self) -> dict[str, str]:
        """Refresh the discovered devices; return form errors."""
        try:
            discovered = discover_panels(self.hass, return_all=True)
        except Exception:  # noqa: BLE001 - discovery must never break the flow
            _LOGGER.exception("CONFIG_FLOW: Discovery failed")
            self._discovered_devices = {}
            return {"base": "discovery_failed"}
        configured = self._async_current_ids(include_ignore=False)
        self._discovered_devices = {
            device["address"]: device
            for device in discovered
            if device["address"] not in configured
        }
        _LOGGER.debug(
            "CONFIG_FLOW: %d unconfigured devices (%d panels)",
            len(self._discovered_devices),
            sum(1 for d in self._discovered_devices.values() if d.get("is_compatible")),
        )
        return {}

    def _device_options(self, panels_only: bool) -> dict[str, str]:
        """Selector options: panels first, then (optionally) everything else."""
        devices = sorted(
            self._discovered_devices.items(),
            key=lambda item: (not item[1].get("is_compatible", False), item[1]["name"]),
        )
        options: dict[str, str] = {}
        for address, device in devices:
            compatible = device.get("is_compatible", False)
            if panels_only and not compatible:
                continue
            label = f"{device['name']} ({address})"
            options[address] = f"⭐ {label}" if compatible and not panels_only else label
        if panels_only:
            others = sum(
                1 for d in self._discovered_devices.values() if not d.get("is_compatible")
            )
            if others:
                options[CHOICE_ALL] = f"Show all Bluetooth devices ({others} more)"
        options[CHOICE_MANUAL] = "Manual entry"
        return options

    async def _show_discovery_form(
        self, connect_errors: dict[str, str] | None = None
    ) -> FlowResult:
        """List the panels found nearby that are not set up yet."""
        errors = self._scan() or dict(connect_errors or {})
        if not errors and not any(
            d.get("is_compatible") for d in self._discovered_devices.values()
        ):
            errors["base"] = "no_devices_found"

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {vol.Required("device"): vol.In(self._device_options(panels_only=True))}
            ),
            errors=errors,
            description_placeholders={
                "device_count": str(len(self._discovered_devices))
            },
        )

    async def async_step_pick_any(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Pick from every connectable Bluetooth device, panels starred.

        For a panel that advertises under another name and without the
        vendor's manufacturer data, so it does not show up as a panel.
        """
        if user_input is not None:
            return await self._handle_device_selection(user_input, step_id="pick_any")
        return self._pick_any_form({})

    def _pick_any_form(self, errors: dict[str, str]) -> FlowResult:
        return self.async_show_form(
            step_id="pick_any",
            data_schema=vol.Schema(
                {vol.Required("device"): vol.In(self._device_options(panels_only=False))}
            ),
            errors=errors,
        )

    async def _handle_device_selection(
        self, user_input: dict[str, Any], step_id: str = "user"
    ) -> FlowResult:
        """Handle device selection from discovery."""
        selected = user_input["device"]

        if selected == CHOICE_MANUAL:
            return await self.async_step_manual()
        if selected == CHOICE_ALL:
            return await self.async_step_pick_any()
        
        # Use discovered device
        device_info = self._discovered_devices.get(selected)
        if not device_info:
            return self.async_abort(reason="device_not_found")
        
        # Validate connection
        errors = {}
        try:
            info = await validate_input(
                self.hass, 
                {
                    CONF_ADDRESS: device_info["address"],
                    CONF_NAME: device_info["name"]
                }
            )
        except CannotConnect:
            errors["base"] = "cannot_connect"
        except InvalidAddress:
            errors["base"] = "invalid_address"
        except Exception:
            _LOGGER.exception("Unexpected exception")
            errors["base"] = "unknown"
        
        if errors:
            if step_id == "pick_any":
                return self._pick_any_form(errors)
            return await self._show_discovery_form(errors)

        # Check if already configured
        await self.async_set_unique_id(device_info["address"])
        self._abort_if_unique_id_configured()

        return self.async_create_entry(
            title=info["title"],
            data={
                CONF_ADDRESS: device_info["address"],
                CONF_NAME: device_info["name"],
            },
        )

    async def async_step_manual(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle manual device entry."""
        if user_input is None:
            return self.async_show_form(
                step_id="manual",
                data_schema=vol.Schema({
                    vol.Required(CONF_ADDRESS): str,
                    vol.Optional(CONF_NAME, default="LED panel Display"): str,
                }),
            )

        errors = {}

        try:
            info = await validate_input(self.hass, user_input)
        except CannotConnect:
            errors["base"] = "cannot_connect"
        except InvalidAddress:
            errors["base"] = "invalid_address"
        except Exception:
            _LOGGER.exception("Unexpected exception")
            errors["base"] = "unknown"
        else:
            # Check if already configured
            await self.async_set_unique_id(user_input[CONF_ADDRESS])
            self._abort_if_unique_id_configured()
            
            return self.async_create_entry(
                title=info["title"], 
                data=user_input
            )

        return self.async_show_form(
            step_id="manual",
            data_schema=vol.Schema({
                vol.Required(CONF_ADDRESS, default=user_input.get(CONF_ADDRESS, "")): str,
                vol.Optional(CONF_NAME, default=user_input.get(CONF_NAME, "LED panel Display")): str,
            }),
            errors=errors,
        )

    async def async_step_bluetooth(self, discovery_info) -> FlowResult:
        """Handle Bluetooth discovery."""
        address = discovery_info.address
        name = discovery_info.name or f"LED panel {address[-8:]}"

        # The discovery advertisement is the most reliable place to read the
        # product identity: the panel is by definition disconnected here, so
        # it is still broadcasting. Once it is connected it goes quiet.
        self._identity = parse_identity(
            getattr(discovery_info, "manufacturer_data", None)
        )
        
        # Check if already configured
        await self.async_set_unique_id(address)
        self._abort_if_unique_id_configured()
        
        # Set context for confirm step
        self.context["title_placeholders"] = {
            "name": name,
            "address": address,
        }
        
        return await self.async_step_bluetooth_confirm()

    async def async_step_bluetooth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Confirm Bluetooth discovery."""
        placeholders = self.context["title_placeholders"]
        
        if user_input is not None:
            try:
                # Test connection
                await validate_input(
                    self.hass,
                    {
                        CONF_ADDRESS: placeholders["address"],
                        CONF_NAME: placeholders["name"]
                    }
                )
            except CannotConnect:
                return self.async_abort(reason="cannot_connect")
            except Exception:
                _LOGGER.exception("Unexpected exception during Bluetooth confirm")
                return self.async_abort(reason="unknown")
            
            return self.async_create_entry(
                title=placeholders["name"],
                data={
                    CONF_ADDRESS: placeholders["address"],
                    CONF_NAME: placeholders["name"],
                    **self._identity_data(),
                },
            )

        return self.async_show_form(
            step_id="bluetooth_confirm",
            description_placeholders=placeholders,
        )


class OptionsFlowHandler(config_entries.OptionsFlow):
    """Handle an options flow for BLE LED Pixel Display.

    NOTE: do NOT define __init__(self, config_entry) and assign to
    self.config_entry — on modern HA (2024.12+), `config_entry` is a
    read-only property automatically populated by the framework, so
    overriding it raises ``AttributeError: ... has no setter``.
    """

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Manage the options."""
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        current = self.config_entry.options
        schema = vol.Schema(
            {
                vol.Optional(
                    OPT_OVERRIDE_DIMENSIONS,
                    default=current.get(OPT_OVERRIDE_DIMENSIONS, False),
                ): bool,
                vol.Optional(
                    OPT_PANEL_WIDTH,
                    default=current.get(OPT_PANEL_WIDTH, 0),
                ): vol.All(int, vol.Range(min=0, max=512)),
                vol.Optional(
                    OPT_PANEL_HEIGHT,
                    default=current.get(OPT_PANEL_HEIGHT, 0),
                ): vol.All(int, vol.Range(min=0, max=512)),
                vol.Optional(
                    OPT_FORCE_FEATURES,
                    default=current.get(OPT_FORCE_FEATURES, False),
                ): bool,
                vol.Optional(
                    OPT_VERTICAL_SCROLL,
                    default=current.get(OPT_VERTICAL_SCROLL, False),
                ): bool,
                vol.Optional(
                    OPT_REMOTE_BRANDS,
                    default=current.get(OPT_REMOTE_BRANDS, True),
                ): bool,
                # Only needed for a panel that was locked from the vendor app.
                # Masked, because it is a secret even if a short one.
                vol.Optional(
                    OPT_PASSWORD,
                    default=current.get(OPT_PASSWORD, ""),
                ): TextSelector(
                    TextSelectorConfig(type=TextSelectorType.PASSWORD)
                ),
            }
        )

        return self.async_show_form(
            step_id="init",
            data_schema=schema,
        )

class GroupOptionsFlowHandler(config_entries.OptionsFlow):
    """Change a group's panels, mode and (when spanning) their order."""

    def __init__(self) -> None:
        self._pending: dict[str, Any] = {}

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        # The panel options use the step id "init"; a group has its own
        # steps so their texts do not collide in the translations.
        return await self.async_step_group_members()

    async def async_step_group_members(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        panels = _panel_choices(self.hass)
        errors: dict[str, str] = {}
        if user_input is not None:
            members = list(user_input[CONF_MEMBERS])
            errors = _members_errors(members, user_input[CONF_GROUP_MODE])
            if not errors:
                self._pending = {
                    CONF_MEMBERS: members,
                    CONF_GROUP_MODE: user_input[CONF_GROUP_MODE],
                }
                if self._pending[CONF_GROUP_MODE] in SPAN_MODES:
                    return await self.async_step_group_order()
                return self.async_create_entry(title="", data=self._pending)

        entry = self.config_entry
        members = entry.options.get(CONF_MEMBERS, entry.data.get(CONF_MEMBERS, []))
        mode = entry.options.get(CONF_GROUP_MODE, entry.data.get(CONF_GROUP_MODE, GROUP_MODE_MIRROR))
        return self.async_show_form(
            step_id="group_members",
            data_schema=_members_schema(panels, members, mode),
            errors=errors,
        )

    async def async_step_group_order(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        members = self._pending[CONF_MEMBERS]
        errors: dict[str, str] = {}
        if user_input is not None:
            order = _order_from_input(user_input, members)
            if order is None:
                errors["base"] = "order_not_unique"
            else:
                return self.async_create_entry(
                    title="", data={**self._pending, CONF_MEMBERS: order}
                )
        return self.async_show_form(
            step_id="group_order",
            data_schema=_order_schema(_panel_choices(self.hass), members),
            errors=errors,
        )
