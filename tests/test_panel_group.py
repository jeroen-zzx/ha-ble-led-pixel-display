"""Panel groups: setup flow, fan-out to members, and mirror mode."""
from __future__ import annotations

import asyncio
from types import SimpleNamespace

import pytest

from tests import ha_stubs

ha_stubs.install()

from custom_components.ble_led_pixel import config_flow, group_entities  # noqa: E402
from custom_components.ble_led_pixel import group as group_module  # noqa: E402
from custom_components.ble_led_pixel.const import (  # noqa: E402
    CONF_ENTRY_TYPE,
    CONF_GROUP_MODE,
    CONF_MEMBERS,
    DISPLAYS_KEY,
    DOMAIN,
    ENTRY_TYPE_GROUP,
    GROUP_MODE_MIRROR,
    GROUP_MODE_SPAN,
)
from tests.test_preview import make_preview  # noqa: E402


def run(coro):
    return asyncio.run(coro)


def entry(entry_id, title, data=None, options=None, source="user"):
    return SimpleNamespace(
        entry_id=entry_id, title=title, data=data or {}, options=options or {}, source=source
    )


PANEL_A = entry("a", "Left", {"address": "AA", "name": "Left"})
PANEL_B = entry("b", "Right", {"address": "BB", "name": "Right"})
PANEL_C = entry("c", "Spare", {"address": "CC", "name": "Spare"})


def hass_with(*entries, data=None):
    by_id = {e.entry_id: e for e in entries}
    return SimpleNamespace(
        data=data if data is not None else {},
        config_entries=SimpleNamespace(
            async_entries=lambda domain: list(entries),
            async_get_entry=lambda entry_id: by_id.get(entry_id),
        ),
    )


# --- config flow -------------------------------------------------------------


@pytest.fixture(autouse=True)
def plain_selectors(monkeypatch):
    # The stubbed selector classes take no arguments; the forms themselves
    # are not under test here, only what the steps do with the answers.
    monkeypatch.setattr(config_flow, "_select", lambda options, multiple=False: dict(options))
    monkeypatch.setattr(config_flow, "_mode_selector", lambda: "mode")


class Flow(config_flow.ConfigFlow):
    def __init__(self, hass):
        super().__init__()
        self.hass = hass
        self.created = None

    def _async_current_ids(self, include_ignore=True):
        return set()

    def async_show_menu(self, step_id, menu_options):
        return {"type": "menu", "step_id": step_id, "menu_options": menu_options}

    def async_show_form(self, step_id, data_schema=None, errors=None, description_placeholders=None):
        return {"type": "form", "step_id": step_id, "errors": errors or {}}

    async def async_set_unique_id(self, unique_id):
        self.unique_id = unique_id

    def async_create_entry(self, title, data):
        self.created = (title, data)
        return {"type": "create_entry", "title": title, "data": data}


def test_with_one_panel_the_flow_goes_straight_to_the_panel_list(monkeypatch):
    monkeypatch.setattr(config_flow, "discover_panels", lambda hass, return_all=False: [])
    flow = Flow(hass_with(PANEL_A))
    assert run(flow.async_step_user())["step_id"] == "user"


def test_with_two_panels_the_flow_offers_a_group():
    result = run(Flow(hass_with(PANEL_A, PANEL_B)).async_step_user())
    assert result["type"] == "menu"
    assert result["menu_options"] == ["add_panel", "add_group"]


def test_groups_and_ignored_entries_are_not_panels():
    group = entry("g", "G", {CONF_ENTRY_TYPE: ENTRY_TYPE_GROUP})
    ignored = entry("i", "I", {"address": "II"}, source="ignore")
    assert config_flow._panel_choices(hass_with(PANEL_A, group, ignored)) == {"a": "Left"}


def test_mirror_group_is_created_from_one_form():
    flow = Flow(hass_with(PANEL_A, PANEL_B))
    result = run(flow.async_step_add_group(
        {"name": " Wall ", CONF_MEMBERS: ["a", "b"], CONF_GROUP_MODE: GROUP_MODE_MIRROR}
    ))
    assert result["type"] == "create_entry"
    assert result["title"] == "Wall"
    assert result["data"] == {
        CONF_ENTRY_TYPE: ENTRY_TYPE_GROUP,
        "name": "Wall",
        CONF_MEMBERS: ["a", "b"],
        CONF_GROUP_MODE: GROUP_MODE_MIRROR,
    }
    assert flow.unique_id.startswith("group_")


def test_a_group_needs_two_to_four_panels():
    flow = Flow(hass_with(PANEL_A, PANEL_B))
    result = run(flow.async_step_add_group(
        {"name": "x", CONF_MEMBERS: ["a"], CONF_GROUP_MODE: GROUP_MODE_MIRROR}
    ))
    assert result["errors"] == {CONF_MEMBERS: "too_few_members"}
    result = run(flow.async_step_add_group(
        {"name": "x", CONF_MEMBERS: list("abcde"), CONF_GROUP_MODE: GROUP_MODE_MIRROR}
    ))
    assert result["errors"] == {CONF_MEMBERS: "too_many_members"}


def test_span_group_asks_for_the_order():
    flow = Flow(hass_with(PANEL_A, PANEL_B))
    result = run(flow.async_step_add_group(
        {"name": "Wide", CONF_MEMBERS: ["a", "b"], CONF_GROUP_MODE: GROUP_MODE_SPAN}
    ))
    assert result["step_id"] == "group_order"
    result = run(flow.async_step_group_order({"position_1": "a", "position_2": "a"}))
    assert result["errors"] == {"base": "order_not_unique"}
    result = run(flow.async_step_group_order({"position_1": "b", "position_2": "a"}))
    assert result["data"][CONF_MEMBERS] == ["b", "a"]


def test_options_flow_of_a_group_is_its_own():
    group_entry = entry("g", "G", {CONF_ENTRY_TYPE: ENTRY_TYPE_GROUP})
    assert isinstance(
        config_flow.ConfigFlow.async_get_options_flow(group_entry),
        config_flow.GroupOptionsFlowHandler,
    )
    assert isinstance(
        config_flow.ConfigFlow.async_get_options_flow(PANEL_A), config_flow.OptionsFlowHandler
    )


# --- runtime -----------------------------------------------------------------


def make_group(hass, members=("a", "b"), mode=GROUP_MODE_MIRROR):
    grp = group_module.PanelGroup.__new__(group_module.PanelGroup)
    grp._hass = hass
    grp.entry_id = "g"
    grp.name = "Wall"
    grp.members = list(members)
    grp.mode = mode
    grp.address = "group_g"
    grp.preview = make_preview()
    grp._device_info = None
    grp._size_listeners = []
    grp._member_watches = {}
    grp._last_shown = None
    return grp


def test_settings_prefer_the_options():
    e = entry("g", "G", {CONF_MEMBERS: ["a", "b"], CONF_GROUP_MODE: GROUP_MODE_MIRROR},
              {CONF_MEMBERS: ["b", "a"], CONF_GROUP_MODE: GROUP_MODE_SPAN})
    assert group_module.group_settings(e) == (["b", "a"], GROUP_MODE_SPAN)


def test_members_are_resolved_in_order_and_missing_ones_skipped():
    api_a, api_b = SimpleNamespace(is_connected=False), SimpleNamespace(is_connected=True)
    hass = hass_with(PANEL_A, PANEL_B, data={DOMAIN: {"a": api_a, "b": api_b}})
    grp = make_group(hass, members=("b", "missing", "a"))
    assert grp.member_apis() == [api_b, api_a]
    assert grp.member_addresses() == ["BB", "AA"]
    assert grp.is_connected


def test_each_tolerates_one_failing_member():
    grp = make_group(hass_with())

    async def call(n):
        if n == 2:
            raise RuntimeError("out of range")
        return n

    assert run(grp.async_each("Test", [1, 2, 3], call))[0] == 1


def test_each_fails_when_every_member_fails_or_none_exists():
    grp = make_group(hass_with())

    async def call(_):
        raise RuntimeError("gone")

    with pytest.raises(Exception, match="every panel"):
        run(grp.async_each("Test", [1, 2], call))
    with pytest.raises(Exception, match="no member panel"):
        run(grp.async_each("Test", [], call))


class FakeDisplay:
    def __init__(self, name):
        self.calls = []
        self._current_text = ""
        self._api = SimpleNamespace(preview=make_preview())
        self._api.preview.set_image(b"png-" + name.encode(), "image/png", kind="image")
        self.name = name

    async def async_send_text(self, **kwargs):
        self.calls.append(("send_text", kwargs))

    async def async_delete_slot(self, **kwargs):
        self.calls.append(("delete_slot", kwargs))

    async def _update_display(self, text):
        self.calls.append(("update", text))

    def async_write_ha_state(self):
        pass


def group_display(mode=GROUP_MODE_MIRROR):
    displays = {"a": FakeDisplay("a"), "b": FakeDisplay("b")}
    hass = hass_with(PANEL_A, PANEL_B, data={DISPLAYS_KEY: displays})
    grp = make_group(hass, mode=mode)
    ent = group_entities.BleLedPixelGroupDisplay.__new__(group_entities.BleLedPixelGroupDisplay)
    ent.hass = hass
    ent._group = grp
    ent._current_text = ""
    ent.async_write_ha_state = lambda: None
    return ent, displays, grp


def test_every_text_platform_action_exists_on_the_group_display():
    from custom_components.ble_led_pixel import services

    source = open(services.__file__, encoding="utf-8").read()
    for action in group_entities.MIRRORED_ACTIONS:
        assert hasattr(group_entities.BleLedPixelGroupDisplay, f"async_{action}")
        assert f'"async_{action}"' in source or f"'async_{action}'" in source or action in source


def test_mirror_hands_an_action_to_every_member_and_copies_the_preview():
    ent, displays, grp = group_display()
    run(ent.async_send_text(text="Hi", speed=50))
    for display in displays.values():
        assert display.calls == [("send_text", {"text": "Hi", "speed": 50})]
    assert grp.preview.image == b"png-a"


def test_mirror_text_value_goes_to_every_member(monkeypatch):
    async def resolve(hass, text):
        return text.replace("pv", "PV")

    monkeypatch.setattr(group_entities, "resolve_template_variables", resolve)
    ent, displays, _ = group_display()
    run(ent.async_set_value("pv\\n2400"))
    for display in displays.values():
        assert display._current_text == "pv\\n2400"
        assert display.calls == [("update", "PV\n2400")]


def test_span_group_refuses_an_action_it_cannot_spread():
    ent, displays, _ = group_display(mode=GROUP_MODE_SPAN)
    with pytest.raises(Exception, match="not available"):
        run(ent.async_set_scoreboard(home=1, away=2))


def test_span_group_still_hands_slot_actions_to_each_member():
    ent, displays, _ = group_display(mode=GROUP_MODE_SPAN)
    run(ent.async_delete_slot(slot=3))
    assert all(d.calls == [("delete_slot", {"slot": 3})] for d in displays.values())


# --- spanning ----------------------------------------------------------------

import io  # noqa: E402

from PIL import Image  # noqa: E402

from custom_components.ble_led_pixel import api as api_module  # noqa: E402
from custom_components.ble_led_pixel import group_span  # noqa: E402


def gradient(width, height):
    img = Image.new("RGB", (width, height))
    for x in range(width):
        for y in range(height):
            img.putpixel((x, y), (x * 2 % 256, 0, 0))
    out = io.BytesIO()
    img.save(out, format="PNG")
    return out.getvalue()


def test_split_still_picture_into_left_and_right():
    slices = group_span.split_media(gradient(128, 16), [(0, 0, 64, 16), (64, 0, 128, 16)])
    assert [ext for _, ext in slices] == [".png", ".png"]
    left = Image.open(io.BytesIO(slices[0][0]))
    right = Image.open(io.BytesIO(slices[1][0]))
    assert left.size == right.size == (64, 16)
    assert left.getpixel((0, 0))[0] == 0
    assert right.getpixel((0, 0))[0] == 128


def test_split_animation_keeps_frames_and_durations():
    frames = [Image.new("RGB", (128, 16), c) for c in [(255, 0, 0), (0, 255, 0), (0, 0, 255)]]
    out = io.BytesIO()
    frames[0].save(out, format="GIF", save_all=True, append_images=frames[1:], duration=[100, 200, 300], loop=0)
    slices = group_span.split_media(out.getvalue(), [(0, 0, 64, 16), (64, 0, 128, 16)])
    for data, ext in slices:
        assert ext == ".gif"
        gif = Image.open(io.BytesIO(data))
        assert gif.n_frames == 3
        assert gif.size == (64, 16)


class SpanHass:
    async def async_add_executor_job(self, job, *args):
        return job(*args)


class SpanApi:
    def __init__(self, width=64, height=16, ok=True):
        self.size = (width, height)
        self.sent = []
        self.ok = ok
        self._hass = SpanHass()

    async def get_device_info(self):
        return {"width": self.size[0], "height": self.size[1]}

    def _resolved_dimensions(self, info):
        return info["width"], info["height"]

    async def send_image_bytes(self, data, ext, resize_method="crop", save_slot=0, label="", as_is=False):
        self.sent.append((data, ext, save_slot))
        return self.ok

    async def render_layout(self, width, height, **layout):
        # The real composer, as send_layout uses it.
        return await api_module.BleLedPixelAPI.render_layout(self, width, height, **layout)


def span_group(*apis, mode=GROUP_MODE_SPAN):
    data = {DOMAIN: {f"p{i}": api for i, api in enumerate(apis)}}
    hass = hass_with(data=data)
    return make_group(hass, members=[f"p{i}" for i in range(len(apis))], mode=mode)


def test_canvas_is_the_members_side_by_side():
    grp = span_group(SpanApi(), SpanApi())
    apis, boxes, width, height = run(group_span.async_canvas(grp))
    assert boxes == [(0, 0, 64, 16), (64, 0, 128, 16)] and (width, height) == (128, 16)
    assert grp.device_info == {"width": 128, "height": 16}


def test_canvas_refuses_missing_members_and_mixed_heights():
    grp = span_group(SpanApi(), SpanApi())
    grp.members.append("not-set-up")
    with pytest.raises(Exception, match="only 2 are set up"):
        run(group_span.async_canvas(grp))
    with pytest.raises(Exception, match="same height"):
        run(group_span.async_canvas(span_group(SpanApi(64, 16), SpanApi(32, 32))))


def test_picture_is_scaled_to_the_group_and_each_panel_gets_its_slice():
    left, right = SpanApi(), SpanApi()
    grp = span_group(left, right)
    run(group_span.async_span_picture(SpanHass(), grp, gradient(256, 32), save_slot=2))
    for api in (left, right):
        (data, ext, slot), = api.sent
        assert ext == ".png" and slot == 2
        assert Image.open(io.BytesIO(data)).size == (64, 16)
    assert Image.open(io.BytesIO(grp.preview.image)).size == (128, 16)


def test_long_text_scrolls_across_both_panels(monkeypatch):
    # No icons, so the composer never needs the HTTP session.
    monkeypatch.setattr(api_module, "async_get_clientsession", lambda hass: None)
    left, right = SpanApi(), SpanApi()
    grp = span_group(left, right)
    run(group_span.span_send_text(SpanHass(), grp, "hallo Jennifer, ik ben claude", animation=1))
    for api in (left, right):
        (data, ext, _), = api.sent
        assert ext == ".gif"
        gif = Image.open(io.BytesIO(data))
        assert gif.size == (64, 16) and gif.n_frames > 10
    whole = Image.open(io.BytesIO(grp.preview.image))
    assert whole.size == (128, 16)


# --- stacked and 2x2 -----------------------------------------------------------


def test_layout_boxes_for_every_span_mode():
    from custom_components.ble_led_pixel.const import (
        GROUP_MODE_SPAN_GRID, GROUP_MODE_SPAN_VERTICAL,
    )

    boxes, w, h = group_span.layout_boxes(GROUP_MODE_SPAN_VERTICAL, [(64, 16), (64, 16)])
    assert boxes == [(0, 0, 64, 16), (0, 16, 64, 32)] and (w, h) == (64, 32)
    boxes, w, h = group_span.layout_boxes(GROUP_MODE_SPAN_GRID, [(64, 16)] * 4)
    assert boxes == [(0, 0, 64, 16), (64, 0, 128, 16), (0, 16, 64, 32), (64, 16, 128, 32)]
    assert (w, h) == (128, 32)
    with pytest.raises(ValueError, match="same width"):
        group_span.layout_boxes(GROUP_MODE_SPAN_VERTICAL, [(64, 16), (32, 16)])
    with pytest.raises(ValueError, match="four panels"):
        group_span.layout_boxes(GROUP_MODE_SPAN_GRID, [(64, 16)] * 3)


def test_stacked_panels_each_get_their_half():
    from custom_components.ble_led_pixel.const import GROUP_MODE_SPAN_VERTICAL

    top, bottom = SpanApi(), SpanApi()
    grp = span_group(top, bottom, mode=GROUP_MODE_SPAN_VERTICAL)
    # Red on top, blue below, already at the canvas size.
    img = Image.new("RGB", (64, 32), (255, 0, 0))
    img.paste((0, 0, 255), (0, 16, 64, 32))
    out = io.BytesIO()
    img.save(out, format="PNG")
    run(group_span.async_span_picture(SpanHass(), grp, out.getvalue()))
    first = Image.open(io.BytesIO(top.sent[0][0])).convert("RGB")
    second = Image.open(io.BytesIO(bottom.sent[0][0])).convert("RGB")
    assert first.size == second.size == (64, 16)
    assert first.getpixel((10, 8)) == (255, 0, 0)
    assert second.getpixel((10, 8)) == (0, 0, 255)
    assert grp.device_info == {"width": 64, "height": 32}


def test_grid_needs_four_panels_in_the_flow():
    from custom_components.ble_led_pixel import config_flow
    from custom_components.ble_led_pixel.const import GROUP_MODE_SPAN_GRID

    assert config_flow._members_errors(["a", "b", "c"], GROUP_MODE_SPAN_GRID) == {
        CONF_MEMBERS: "grid_needs_four"
    }
    assert config_flow._members_errors(["a", "b", "c", "d"], GROUP_MODE_SPAN_GRID) == {}


# --- the group knows its size before anything was sent ------------------------


class SizedApi:
    def __init__(self, size=None):
        self.size = size
        self.listeners = []

    def _known_dimensions(self):
        return self.size if self.size else (None, None)

    def add_device_info_listener(self, listener):
        self.listeners.append(listener)
        return lambda: self.listeners.remove(listener)


@pytest.mark.parametrize("mode, expected", [
    (GROUP_MODE_MIRROR, (64, 16)),
    (GROUP_MODE_SPAN, (128, 16)),
    ("span_vertical", (64, 32)),
])
def test_group_size_comes_from_the_members(mode, expected):
    a, b = SizedApi((64, 16)), SizedApi((64, 16))
    grp = make_group(hass_with(data={DOMAIN: {"a": a, "b": b}}), mode=mode)
    assert grp.device_info == {"width": expected[0], "height": expected[1]}


def test_group_size_follows_a_member_that_reports_later():
    a, b = SizedApi((64, 16)), SizedApi(None)
    grp = make_group(hass_with(data={DOMAIN: {"a": a, "b": b}}), mode="span_vertical")
    assert grp.device_info is None
    told = []
    grp.add_size_listener(lambda: told.append(grp.device_info))
    b.size = (64, 16)
    for listener in b.listeners:
        listener()
    assert told[-1] == {"width": 64, "height": 32}


def test_every_step_id_in_the_flows_names_a_method():
    """Home Assistant re-runs the current step by its step_id when the flow is
    (re)loaded, and a menu choice runs the step of that name. A step_id or
    menu option without an async_step_ method fails with "doesn't support step"."""
    import re
    from pathlib import Path

    source = Path(config_flow.__file__).read_text(encoding="utf-8")
    names = set(re.findall(r'step_id="([a-z_]+)"', source))
    for options in re.findall(r"menu_options=\[([^\]]*)\]", source):
        names |= set(re.findall(r'"([a-z_]+)"', options))
    flows = [
        obj for obj in vars(config_flow).values()
        if isinstance(obj, type) and any(n.startswith("async_step_") for n in vars(obj))
    ]
    # Only methods written in config_flow.py count: the test stubs of Home
    # Assistant's base classes answer to any attribute name.
    defined = {
        attr for flow in flows for klass in flow.__mro__
        if klass.__module__ == config_flow.__name__ for attr in vars(klass)
    }
    missing = sorted(name for name in names if f"async_step_{name}" not in defined)
    assert not missing


def test_resync_sends_the_last_shown_thing_again():
    ent, displays, grp = group_display()
    from homeassistant.exceptions import HomeAssistantError

    with pytest.raises(HomeAssistantError):
        asyncio.run(grp.async_resync())
    asyncio.run(ent.async_set_value("hello"))
    asyncio.run(ent.async_delete_slot(slot=3))  # managing slots is not "showing"
    for d in displays.values():
        d.calls.clear()
    asyncio.run(grp.async_resync())
    assert [d.calls for d in displays.values()] == [[("update", "hello")], [("update", "hello")]]
