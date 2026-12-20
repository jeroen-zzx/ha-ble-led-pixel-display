"""The LED Panels sidebar page: registration and the overview it reads."""
from __future__ import annotations

import asyncio
import sys
import types
from types import SimpleNamespace

from tests import ha_stubs

ha_stubs.install()

from custom_components.ble_led_pixel import panel  # noqa: E402
from custom_components.ble_led_pixel.const import DOMAIN  # noqa: E402


def test_page_file_exists():
    assert panel.PANEL_FILE.is_file()


def test_page_is_registered_once_for_every_user(monkeypatch):
    calls = []

    async def register(hass, **kwargs):
        calls.append(kwargs)

    fake = types.ModuleType("homeassistant.components.panel_custom")
    fake.async_register_panel = register
    monkeypatch.setitem(sys.modules, "homeassistant.components.panel_custom", fake)
    import homeassistant.components as components
    monkeypatch.setattr(components, "panel_custom", fake, raising=False)

    import homeassistant.components.http as http_module
    monkeypatch.setattr(http_module, "StaticPathConfig", lambda *args: args, raising=False)
    statics = []

    class Http:
        async def async_register_static_paths(self, paths):
            statics.extend(paths)

    async def executor(job, *args):
        return job(*args)

    hass = SimpleNamespace(data={}, http=Http(), async_add_executor_job=executor)
    asyncio.run(panel.async_ensure_panel(hass))
    asyncio.run(panel.async_ensure_panel(hass))
    assert len(calls) == 1 and len(statics) == 1
    assert calls[0]["require_admin"] is False
    assert calls[0]["frontend_url_path"] == "ble-led-pixel"
    assert calls[0]["module_url"].startswith("/ble_led_pixel/ble-led-pixel-panel.js?v=")


def test_page_is_registered_once_when_entries_start_together(monkeypatch):
    """Panels and groups set up at the same moment: the path is registered once."""
    calls = []

    async def register(hass, **kwargs):
        calls.append(kwargs)

    fake = types.ModuleType("homeassistant.components.panel_custom")
    fake.async_register_panel = register
    monkeypatch.setitem(sys.modules, "homeassistant.components.panel_custom", fake)
    import homeassistant.components as components
    monkeypatch.setattr(components, "panel_custom", fake, raising=False)
    import homeassistant.components.http as http_module
    monkeypatch.setattr(http_module, "StaticPathConfig", lambda *args: args, raising=False)

    class Http:
        registered = 0

        async def async_register_static_paths(self, paths):
            await asyncio.sleep(0)
            Http.registered += 1
            if Http.registered > 1:
                raise RuntimeError("Added route will never be executed, method GET is already registered")

    async def executor(job, *args):
        await asyncio.sleep(0)
        return job(*args)

    hass = SimpleNamespace(data={}, http=Http(), async_add_executor_job=executor)

    async def go():
        await asyncio.gather(*(panel.async_ensure_panel(hass) for _ in range(3)))

    asyncio.run(go())
    assert Http.registered == 1 and len(calls) == 1


def test_group_module_is_a_quiet_group_platform():
    """Home Assistant's group integration calls this on our group.py."""
    from custom_components.ble_led_pixel import group

    assert group.async_describe_on_off_states(None, None) is None


def test_page_stays_while_another_entry_is_loaded(monkeypatch):
    removed = []
    import homeassistant.components as components
    fake = types.ModuleType("homeassistant.components.frontend")
    fake.async_remove_panel = lambda hass, path: removed.append(path)
    monkeypatch.setitem(sys.modules, "homeassistant.components.frontend", fake)
    monkeypatch.setattr(components, "frontend", fake, raising=False)

    hass = SimpleNamespace(data={panel._REGISTERED: True, DOMAIN: {"a": 1, "b": 2}})
    panel.async_remove_panel_if_unused(hass, "a")
    assert removed == []
    hass.data[DOMAIN].pop("a")
    hass.data[DOMAIN].pop("b")
    panel.async_remove_panel_if_unused(hass, "b")
    assert removed == ["ble-led-pixel"]


def test_overview_lists_panels_then_groups(monkeypatch):
    from custom_components.ble_led_pixel import common
    from custom_components.ble_led_pixel.carousel import CAROUSELS_KEY

    monkeypatch.setattr(
        common, "get_entity_id_by_unique_id",
        lambda hass, address, suffix, platform: f"{platform}.{address}_{suffix}",
    )
    entries = [
        SimpleNamespace(entry_id="g", title="Wall", source="user",
                        data={"entry_type": "group", "name": "Wall", "members": ["p1", "p2"], "mode": "span_vertical"},
                        options={}),
        SimpleNamespace(entry_id="p2", title="test2", source="user", data={"address": "bb", "name": "test2"}, options={}),
        SimpleNamespace(entry_id="p1", title="test1", source="user", data={"address": "aa", "name": "test1"}, options={}),
        SimpleNamespace(entry_id="x", title="ignored", source="ignore", data={"address": "cc"}, options={}),
    ]
    group = SimpleNamespace(members=["p1", "p2"], mode="span_vertical")
    carousel = SimpleNamespace(enabled=True, current_name="clock", queued=0, pinned=None, transition="flip", theme={"name": "classic"},
                               screens=[{"name": "clock", "action": "text", "data": {"value": "x"}, "duration": 10}])
    hass = SimpleNamespace(
        config_entries=SimpleNamespace(async_entries=lambda domain: entries),
        data={DOMAIN: {"g": group, "p1": object(), "p2": object()}, CAROUSELS_KEY: {"p1": carousel}},
    )
    result = panel.build_overview(hass)["displays"]
    assert [d["title"] for d in result] == ["test1", "test2", "Wall"]
    assert result[0]["entities"]["display"] == "text.aa_text_display"
    assert result[0]["carousel"]["current"] == "clock"
    assert result[1]["carousel"] is None
    wall = result[2]
    assert wall["kind"] == "group" and wall["mode"] == "span_vertical"
    assert wall["members"] == ["p1", "p2"]
    assert wall["entities"]["preview"].startswith("image.group_")
