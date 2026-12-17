"""Carousel and notifications: order, priorities, storage and validation."""
from __future__ import annotations

import asyncio
from types import SimpleNamespace

import pytest

from tests import ha_stubs

ha_stubs.install()

from custom_components.ble_led_pixel import carousel as carousel_module  # noqa: E402
from custom_components.ble_led_pixel.carousel import Carousel  # noqa: E402

TICK = 0.05


@pytest.fixture(autouse=True)
def short_times(monkeypatch):
    monkeypatch.setattr(carousel_module, "MIN_SECONDS", 0.01)


class FakeStore:
    def __init__(self, data=None):
        self.data = data

    async def async_load(self):
        return self.data

    async def async_save(self, data):
        self.data = data


def make(store=None, conditions=None):
    shown = []

    async def call(domain, service, data, blocking=False):
        shown.append((service, data.get("text") or data.get("name")))

    hass = SimpleNamespace(
        services=SimpleNamespace(async_call=call),
        async_create_background_task=lambda coro, name: asyncio.get_running_loop().create_task(coro),
    )

    async def render(value):
        return value

    async def condition(template):
        return (conditions or {}).get(template, True)

    c = Carousel(hass, "abc", lambda: "text.panel_display", store=store or FakeStore(),
                 render=render, condition=condition)

    async def show_text(value):
        shown.append(("text", value))

    c.show_text = show_text
    return c, shown


def screens(*names, duration=TICK):
    return [{"name": n, "text": n.upper(), "duration": duration} for n in names]


def test_screens_take_turns_and_wrap_around():
    async def go():
        c, shown = make()
        await c.async_set_screens(screens("a", "b"), enabled=True)
        c.start()
        await asyncio.sleep(TICK * 4.5)
        await c.async_stop()
        return shown

    shown = asyncio.run(go())
    assert [v for _, v in shown[:4]] == ["A", "B", "A", "B"]


def test_actions_go_to_the_display_entity():
    async def go():
        c, shown = make()
        await c.async_set_screens([{"name": "icon", "action": "send_layout",
                                    "data": {"text": "hi"}, "duration": TICK}], enabled=True)
        c.start()
        await asyncio.sleep(TICK / 2)
        await c.async_stop()
        return shown

    assert asyncio.run(go())[0] == ("send_layout", "hi")


def test_show_if_skips_a_screen():
    async def go():
        c, shown = make(conditions={"no": False})
        s = screens("a", "b")
        s[0]["show_if"] = "no"
        await c.async_set_screens(s, enabled=True)
        c.start()
        await asyncio.sleep(TICK * 2.5)
        await c.async_stop()
        return shown

    assert {v for _, v in asyncio.run(go())} == {"B"}


def test_normal_notification_interrupts_and_carousel_continues():
    async def go():
        c, shown = make()
        await c.async_set_screens(screens("a", duration=10), enabled=True)
        c.start()
        await asyncio.sleep(TICK / 2)
        c.notify(name="door", text="DOOR", duration=TICK)
        await asyncio.sleep(TICK * 2)
        await c.async_stop()
        return shown

    assert [v for _, v in asyncio.run(go())][:3] == ["A", "DOOR", "A"]


def test_low_notification_waits_for_the_screen():
    async def go():
        c, shown = make()
        await c.async_set_screens(screens("a", "b", duration=TICK * 2), enabled=True)
        c.start()
        await asyncio.sleep(TICK / 2)
        c.notify(name="mail", text="MAIL", duration=TICK, priority="low")
        await asyncio.sleep(TICK)
        early = [v for _, v in shown]
        await asyncio.sleep(TICK * 2)
        await c.async_stop()
        return early, [v for _, v in shown]

    early, later = asyncio.run(go())
    assert early == ["A"]
    assert later[:3] == ["A", "MAIL", "B"]


def test_higher_priority_cuts_in_and_the_lower_one_returns():
    async def go():
        c, shown = make()
        c.start()
        c.notify(name="washer", text="WASHER", duration=TICK * 4)
        await asyncio.sleep(TICK / 2)
        c.notify(name="alarm", text="ALARM", duration=TICK, priority="critical")
        await asyncio.sleep(TICK * 2)
        await c.async_stop()
        return [v for _, v in shown]

    assert asyncio.run(go())[:3] == ["WASHER", "ALARM", "WASHER"]


def test_dismiss_ends_a_notification():
    async def go():
        c, shown = make()
        await c.async_set_screens(screens("a", duration=10), enabled=True)
        c.start()
        await asyncio.sleep(TICK / 2)
        c.notify(name="door", text="DOOR", duration=10)
        await asyncio.sleep(TICK / 2)
        c.dismiss("door")
        await asyncio.sleep(TICK / 2)
        await c.async_stop()
        return [v for _, v in shown]

    assert asyncio.run(go())[:3] == ["A", "DOOR", "A"]


def test_off_shows_only_notifications():
    async def go():
        c, shown = make()
        await c.async_set_screens(screens("a"), enabled=False)
        c.start()
        await asyncio.sleep(TICK)
        c.notify(name="n", text="N", duration=TICK)
        await asyncio.sleep(TICK * 2)
        await c.async_stop()
        return [v for _, v in shown], c.current

    shown, current = asyncio.run(go())
    assert shown == ["N"] and current is None


def test_screens_and_state_are_stored_and_loaded():
    async def go():
        store = FakeStore()
        c, _ = make(store)
        await c.async_set_screens(screens("a", "b"), enabled=True)
        await c.async_put_screen({"name": "c", "text": "C"}, position=1)
        await c.async_remove_screen("a")
        again, _ = make(FakeStore(store.data))
        await again.async_load()
        return again

    again = asyncio.run(go())
    assert again.enabled is True
    assert [s["name"] for s in again.screens] == ["c", "b"]


def test_put_screen_replaces_in_place():
    async def go():
        c, _ = make()
        await c.async_set_screens(screens("a", "b", "c"))
        await c.async_put_screen({"name": "b", "text": "new"})
        return c.screens

    result = asyncio.run(go())
    assert [s["name"] for s in result] == ["a", "b", "c"]
    assert result[1]["data"] == {"value": "new"}


@pytest.mark.parametrize("bad", [
    [{"name": "x", "action": "delete_all_slots"}],
    [{"name": "x", "action": "text"}],
    [{"name": "x", "text": "a"}, {"name": "x", "text": "b"}],
    [{"name": "x", "action": "send_text", "data": "nope"}],
    [{"name": "x", "action": "show_drawing", "rotate": "nope"}],
    [{"name": "x", "action": "show_drawing", "rotate": ["nope"]}],
    [{"name": "x", "text": "a", "rotate": [{"value": "b"}]}],
    "not a list",
])
def test_bad_screens_are_refused(bad):
    with pytest.raises(Exception):
        carousel_module.normalize_screens(bad)


def test_unknown_priority_is_refused():
    c, _ = make()
    with pytest.raises(Exception, match="priority"):
        c.notify(name="x", text="x", priority="urgent")


def test_album_screen_shows_the_next_photo_each_round():
    """A photo album alternates with an info screen: photo 1, info, photo 2, info, photo 1..."""
    async def go():
        c, shown = make()
        await c.async_set_screens([
            {"name": "album", "action": "show_drawing", "data": {},
             "rotate": [{"name": "beach"}, {"name": "cat"}], "duration": TICK},
            {"name": "info", "text": "21 C", "duration": TICK},
        ], enabled=True)
        c.start()
        await asyncio.sleep(TICK * 4.5)
        await c.async_stop()
        return shown

    assert [v for _, v in asyncio.run(go())[:5]] == ["beach", "21 C", "cat", "21 C", "beach"]


def test_rotate_is_kept_when_stored():
    screen = carousel_module.normalize_screen(
        {"name": "album", "action": "show_drawing", "rotate": [{"name": "a"}]})
    assert screen["rotate"] == [{"name": "a"}]


def test_theme_colours_and_transition_reach_the_action():
    from custom_components.ble_led_pixel import transitions

    async def go():
        c, _ = make()
        seen = []

        async def call(domain, service, data, blocking=False):
            seen.append((data.get("text_color"), data.get("bg_color"), transitions.current()))

        c.hass.services.async_call = call
        await c.async_set_style("wipe", {"text": "#102030", "background": [1, 2, 3]})
        await c.async_set_screens([{"name": "s", "action": "send_layout", "duration": TICK,
                                    "data": {"text": "hi", "text_color": "@text", "bg_color": "@background"}}],
                                  enabled=True)
        c.start()
        await asyncio.sleep(TICK / 2)
        await c.async_stop()
        return seen

    text_color, bg, spec = asyncio.run(go())[0]
    assert text_color == [16, 32, 48] and bg == [1, 2, 3]
    assert spec["effect"] == "wipe"


def test_a_screen_can_have_its_own_transition_and_pinned_has_none():
    from custom_components.ble_led_pixel import transitions

    async def go():
        c, _ = make()
        seen = []

        async def call(domain, service, data, blocking=False):
            spec = transitions.current()
            seen.append((data.get("name"), spec and spec["effect"]))

        c.hass.services.async_call = call
        await c.async_set_style("fade")
        await c.async_set_screens([{"name": "a", "action": "show_drawing", "data": {"name": "a"},
                                    "transition": "flip", "duration": TICK}], enabled=True)
        c.start()
        await asyncio.sleep(TICK / 2)
        c.pin({"name": "wake", "action": "show_drawing", "data": {"name": "wake"}})
        await asyncio.sleep(TICK / 2)
        await c.async_stop()
        return seen

    seen = asyncio.run(go())
    assert seen[0] == ("a", "flip")
    assert ("wake", None) in seen


def test_style_is_stored_and_checked():
    async def go():
        store = FakeStore()
        c, _ = make(store)
        await c.async_set_style("rain", {"name": "ocean", "icon": "#00a0ff"})
        again, _ = make(store)
        await again.async_load()
        return again

    c = asyncio.run(go())
    assert c.transition == "rain"
    assert c.theme["name"] == "ocean" and c.theme["icon"] == [0, 160, 255]
    assert c.theme["text"] == carousel_module.DEFAULT_THEME["text"]
    with pytest.raises(Exception):
        carousel_module.normalize_transition("spin")
    with pytest.raises(Exception):
        carousel_module.normalize_theme({"text": "#12"})


def test_typed_text_uses_the_carousel_transition_unless_switched_off():
    from custom_components.ble_led_pixel import transitions
    from custom_components.ble_led_pixel.carousel import CAROUSELS_KEY, CarouselActions

    class Display(CarouselActions):
        _carousel_entry_id = "e1"

    class Carousel:
        transition = "flip"
        theme = {"accent": [1, 2, 3]}
        transition_text = True

    display = Display()
    display.hass = type("H", (), {"data": {CAROUSELS_KEY: {"e1": Carousel()}}})()
    with display._typed_transition():
        assert transitions.current()["effect"] == "flip"
    Carousel.transition_text = False
    with display._typed_transition():
        assert transitions.current() is None
    display.hass.data[CAROUSELS_KEY] = {}
    with display._typed_transition():
        assert transitions.current() is None
