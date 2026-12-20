"""Wake light: schedule, hand-set colour, and pinning on the carousel."""
from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from tests import ha_stubs

ha_stubs.install()

from custom_components.ble_led_pixel import carousel as carousel_module  # noqa: E402
from custom_components.ble_led_pixel import wake_effects, wakelight  # noqa: E402
from homeassistant.exceptions import ServiceValidationError  # noqa: E402
from tests.test_carousel import FakeStore, make  # noqa: E402

TZ = timezone.utc


def at(day, hh, mm):
    # 2026-12-07 is a Monday.
    return datetime(2026, 12, 7 + day, hh, mm, tzinfo=TZ)


SETTINGS = wakelight.normalize_settings(
    {"enabled": True, "days": [0, 1, 2, 3, 4], "on_time": "06:30", "green_time": "07:00", "off_time": "08:00",
     "red_effect": "instant", "green_effect": "instant"}
)


def shown(carousel):
    """The picture the wake light pinned, as an image."""
    import base64
    import io

    from PIL import Image

    assert carousel.pinned["action"] == "send_image_data"
    return Image.open(io.BytesIO(base64.b64decode(carousel.pinned["data"]["data"]))).convert("RGB")


def lit(img):
    return sum(1 for p in img.getdata() if max(p) > 0)


@pytest.mark.parametrize("moment, phase", [
    (at(0, 6, 29), "off"), (at(0, 6, 30), "red"), (at(0, 6, 59), "red"),
    (at(0, 7, 0), "green"), (at(0, 7, 59), "green"), (at(0, 8, 0), "off"),
    (at(5, 6, 45), "off"),  # Saturday is not one of the days
])
def test_schedule(moment, phase):
    assert wakelight.scheduled_phase(SETTINGS, moment) == phase


def test_times_must_follow_each_other():
    with pytest.raises(Exception, match="follow each other"):
        wakelight.normalize_settings({"on_time": "07:00", "green_time": "06:30", "off_time": "08:00"})


def test_next_change_skips_to_the_next_moment():
    assert wakelight.next_change(SETTINGS, at(0, 6, 40)) == at(0, 7, 0)
    assert wakelight.next_change(SETTINGS, at(0, 21, 0)) == at(1, 6, 30)


class Recorder:
    def __init__(self):
        self.pinned = None
        self.calls = []

    def pin(self, item):
        self.pinned = item

    def unpin(self):
        self.pinned = None


def make_light(clock, sleep=None):
    carousel = Recorder()
    calls = []

    async def call(domain, service, data, blocking=False):
        calls.append((domain, service, data))

    hass = SimpleNamespace(services=SimpleNamespace(async_call=call))
    light = wakelight.WakeLight(
        hass, "k", carousel, lambda suffix, platform: f"{platform}.{suffix}",
        store=FakeStore(), now=lambda: clock[0], **({"sleep": sleep} if sleep else {}),
    )
    light.settings = dict(SETTINGS)
    return light, carousel, calls


def test_morning_runs_red_green_off():
    clock = [at(0, 6, 31)]
    light, carousel, calls = make_light(clock)
    asyncio.run(light.async_update())
    assert light.phase == "red" and shown(carousel).getpixel((0, 0)) == (255, 0, 0)
    assert ("switch", "turn_on", {"entity_id": "switch.power"}) in calls
    assert ("number", "set_value", {"entity_id": "number.brightness", "value": 20}) in calls
    clock[0] = at(0, 7, 1)
    asyncio.run(light.async_update())
    assert light.phase == "green" and shown(carousel).getpixel((63, 15)) == (0, 200, 0)
    clock[0] = at(0, 8, 1)
    asyncio.run(light.async_update())
    assert light.phase == "off" and carousel.pinned is None
    assert calls[-1] == ("switch", "turn_off", {"entity_id": "switch.power"})


def test_green_by_hand_lasts_until_the_schedule_changes():
    clock = [at(0, 6, 35)]
    light, carousel, _ = make_light(clock)
    asyncio.run(light.async_configure("green"))
    assert light.phase == "green" and light.as_dict()["mode"] == "green"
    clock[0] = at(0, 6, 59)
    asyncio.run(light.async_update())
    assert light.phase == "green"
    clock[0] = at(0, 7, 0)
    asyncio.run(light.async_update())
    assert light.as_dict()["mode"] == "auto" and light.phase == "green"


def test_pinned_item_stays_and_only_critical_cuts_in(monkeypatch):
    monkeypatch.setattr(carousel_module, "MIN_SECONDS", 0.01)

    async def go():
        c, shown = make()
        await c.async_set_screens([{"name": "a", "text": "A", "duration": 0.05}], enabled=True)
        c.start()
        await asyncio.sleep(0.02)
        c.pin({"name": "red", "action": "send_mdi_icon", "data": {"icon": "mdi:x", "name": "RED"}})
        await asyncio.sleep(0.15)
        c.notify(name="n", text="NORMAL", duration=0.05)
        await asyncio.sleep(0.1)
        c.notify(name="alarm", text="ALARM", duration=0.05, priority="critical")
        await asyncio.sleep(0.1)
        c.unpin()
        await asyncio.sleep(0.03)
        await c.async_stop()
        return [v for _, v in shown]

    shown = asyncio.run(go())
    assert shown[:4] == ["A", "RED", "ALARM", "RED"]
    assert "NORMAL" in shown[4:]  # waited until the pin was gone


def test_start_functions_run_on_the_event_loop(monkeypatch):
    """Home Assistant runs a plain function given to async_at_started in a
    worker thread (unless marked @callback), where starting the carousel loop
    and the wake light's timer is refused. Both must be coroutine functions."""
    import inspect
    import sys
    import types

    started = []
    fake_start = types.ModuleType("homeassistant.helpers.start")
    fake_start.async_at_started = lambda hass, job: started.append(job) or (lambda: None)
    fake_event = types.ModuleType("homeassistant.helpers.event")
    fake_event.async_track_time_interval = lambda *a, **k: (lambda: None)
    monkeypatch.setitem(sys.modules, "homeassistant.helpers.start", fake_start)
    monkeypatch.setitem(sys.modules, "homeassistant.helpers.event", fake_event)
    monkeypatch.setattr(carousel_module, "Store", lambda *a, **k: FakeStore())
    monkeypatch.setattr(wakelight, "Store", lambda *a, **k: FakeStore())

    hass = SimpleNamespace(data={})
    entry = SimpleNamespace(entry_id="e1", async_on_unload=lambda unsub: None)

    async def go():
        c = await carousel_module.async_setup_carousel(hass, entry, "aa")
        await wakelight.async_setup_wake_light(hass, entry, "aa", c)

    asyncio.run(go())
    assert len(started) == 2
    for job in started:
        assert inspect.iscoroutinefunction(job), job


def test_pressing_a_colour_again_shows_it_and_switches_on():
    clock = [at(0, 6, 31)]
    light, carousel, calls = make_light(clock)
    asyncio.run(light.async_configure("red"))
    calls.clear()
    carousel.pinned = None  # something else took the panel meanwhile
    asyncio.run(light.async_configure("red"))
    assert shown(carousel).getpixel((10, 5)) == (255, 0, 0)
    assert ("switch", "turn_on", {"entity_id": "switch.power"}) in calls
    calls.clear()
    asyncio.run(light.async_update())  # the 20-second tick does not force anything
    assert calls == []



@pytest.mark.parametrize("effect", wake_effects.EFFECTS)
def test_every_effect_starts_dark_and_ends_full(effect):
    start = wake_effects.render(effect, 64, 16, 0.0, (200, 0, 0))
    half = wake_effects.render(effect, 64, 16, 0.5, (200, 0, 0))
    end = wake_effects.render(effect, 64, 16, 1.0, (200, 0, 0))
    assert set(end.getdata()) == {(200, 0, 0)}
    if effect != "instant":
        assert lit(start) == 0
        assert 0 < sum(sum(p) for p in half.getdata()) < sum(sum(p) for p in end.getdata())


def test_effects_fill_from_the_right_place():
    bar = wake_effects.render("left_to_right", 64, 16, 0.25, (255, 0, 0))
    assert bar.getpixel((2, 8))[0] == 255 and bar.getpixel((60, 8))[0] == 0
    back = wake_effects.render("right_to_left", 64, 16, 0.25, (255, 0, 0))
    assert back.getpixel((61, 8))[0] == 255 and back.getpixel((3, 8))[0] == 0
    circle = wake_effects.render("center_out", 64, 16, 0.2, (255, 0, 0))
    assert circle.getpixel((32, 8))[0] == 255 and circle.getpixel((0, 0))[0] == 0
    edges = wake_effects.render("outside_in", 64, 16, 0.2, (255, 0, 0))
    assert edges.getpixel((0, 0))[0] == 255 and edges.getpixel((32, 8))[0] == 0
    sun = wake_effects.render("sunrise", 64, 16, 0.3, (255, 0, 0))
    assert sun.getpixel((32, 15))[0] == 255 and sun.getpixel((32, 0))[0] == 0


def test_strength_dims_the_colour():
    img = wake_effects.render("instant", 8, 8, 1.0, (200, 100, 0), strength=10)
    assert img.getpixel((0, 0)) == (20, 10, 0)


def test_red_fills_over_the_chosen_minutes():
    clock = [at(0, 6, 30)]
    slept = []

    async def sleep(seconds):
        slept.append(seconds)
        clock[0] = clock[0] + timedelta(seconds=seconds)

    light, carousel, _calls = make_light(clock, sleep=sleep)
    light.settings.update(red_effect="left_to_right", red_minutes=2)

    async def go():
        await light.async_update()
        first = lit(shown(carousel))
        await light._animation
        return first

    first = asyncio.run(go())
    assert first == 0  # 06:30:00 exactly: nothing yet
    assert lit(shown(carousel)) == 64 * 16 and light.progress == 1.0
    assert len(slept) == 40 and min(slept) >= wakelight.MIN_FRAME_SECONDS - 0.01


def test_after_a_restart_the_effect_continues_where_it_was():
    clock = [at(0, 6, 35)]  # 5 of 10 minutes into red
    light, carousel, _calls = make_light(clock)
    light.settings.update(red_effect="left_to_right", red_minutes=10)

    async def go():
        await light.async_update()
        light.stop()

    asyncio.run(go())
    assert 0.45 <= light.progress <= 0.55
    assert 0.4 * 64 * 16 < lit(shown(carousel)) < 0.6 * 64 * 16


def test_effect_settings_are_checked():
    with pytest.raises(ServiceValidationError):
        wakelight.normalize_settings({"red_effect": "explode"})
    s = wakelight.normalize_settings({"red_minutes": 500, "strength": 0})
    assert s["red_minutes"] == 120 and s["strength"] == 1


# --- brightness ramp ----------------------------------------------------------

RAMP = wakelight.normalize_settings({
    "days": [0, 1, 2, 3, 4], "ramp_enabled": True, "ramp_start": "07:00",
    "ramp_minutes": 30, "ramp_from": 1, "ramp_to": 41,
})


@pytest.mark.parametrize("moment, level", [
    (at(0, 6, 59), None), (at(0, 7, 0), 1), (at(0, 7, 15), 21), (at(0, 7, 29), 40),
    (at(0, 7, 30), None), (at(5, 7, 15), None),  # Saturday is not one of the days
])
def test_ramp_level_builds_up(moment, level):
    got = wakelight.ramp_level(RAMP, moment)
    assert (got and got[0]) == level


def test_ramp_down_runs_from_bright_to_dark_and_past_midnight():
    night = {**RAMP, "ramp_down": True, "ramp_start": "23:50", "ramp_minutes": 20}
    assert wakelight.ramp_level(night, at(0, 23, 50))[0] == 41
    # Ten minutes in, the next day already: still Monday's ramp.
    assert wakelight.ramp_level(night, at(1, 0, 0))[0] == 21
    assert wakelight.ramp_level(night, at(1, 0, 10)) is None


def test_the_ramp_is_off_unless_enabled():
    assert wakelight.ramp_level({**RAMP, "ramp_enabled": False}, at(0, 7, 15)) is None


def test_the_ramp_sets_the_panel_brightness_step_by_step():
    clock = [at(0, 7, 0)]
    light, carousel, calls = make_light(clock)
    asyncio.run(light.async_configure(**{k: v for k, v in RAMP.items() if k.startswith("ramp") or k == "days"}))
    calls.clear()

    def tick(hh, mm):
        clock[0] = at(0, hh, mm)
        asyncio.run(light.async_update())

    tick(7, 0)   # nothing new: the configure above already sent 1
    tick(7, 15)
    tick(7, 15)  # the same value is not sent twice
    tick(7, 31)  # the end: stays at the bright end
    values = [d["value"] for (dom, svc, d) in calls if svc == "set_value"]
    assert values == [21, 41]
    assert light.ramp_brightness is None
    assert ("switch", "turn_off", {"entity_id": "switch.power"}) not in calls


def test_a_ramp_down_turns_the_panel_off_at_the_end():
    clock = [at(0, 20, 0)]
    light, carousel, calls = make_light(clock)
    asyncio.run(light.async_configure(
        days=[0], ramp_enabled=True, ramp_start="20:00", ramp_minutes=10, ramp_from=1, ramp_to=50, ramp_down=True,
    ))
    assert ("switch", "turn_on", {"entity_id": "switch.power"}) in calls
    assert ("number", "set_value", {"entity_id": "number.brightness", "value": 50}) in calls
    calls.clear()
    clock[0] = at(0, 20, 10)
    asyncio.run(light.async_update())
    assert calls == [
        ("number", "set_value", {"entity_id": "number.brightness", "value": 1}),
        ("switch", "turn_off", {"entity_id": "switch.power"}),
    ]


def test_the_wake_light_turns_on_at_the_ramp_brightness():
    clock = [at(0, 7, 15)]
    light, carousel, calls = make_light(clock)
    asyncio.run(light.async_configure(
        **{**{k: v for k, v in SETTINGS.items()}, "on_time": "07:10", "green_time": "07:40", "off_time": "08:00",
           "ramp_enabled": True, "ramp_start": "07:00", "ramp_minutes": 30, "ramp_from": 1, "ramp_to": 41},
    ))
    values = [d["value"] for (dom, svc, d) in calls if svc == "set_value"]
    assert values and set(values) == {21}


def test_when_the_colour_ends_the_panel_is_left_empty_unless_the_carousel_takes_over():
    import base64
    import io

    from PIL import Image

    clock = [at(0, 7, 1)]
    light, carousel, calls = make_light(clock)
    asyncio.run(light.async_update())
    clock[0] = at(0, 8, 1)
    asyncio.run(light.async_update())
    sent = [c for c in calls if c[1] == "send_image_data"]
    assert sent and sent[-1][2]["entity_id"] == "text.text_display"
    img = Image.open(io.BytesIO(base64.b64decode(sent[-1][2]["data"])))
    assert img.size == (64, 16) and img.convert("RGB").getextrema() == ((0, 0),) * 3
    # Black first, then the switch: nothing else in between.
    assert calls.index(sent[-1]) < calls.index(("switch", "turn_off", {"entity_id": "switch.power"}))

    clock[0] = at(1, 7, 1)
    light, carousel, calls = make_light(clock)
    carousel.enabled, carousel.screens = True, [{"name": "clock"}]
    asyncio.run(light.async_update())
    clock[0] = at(1, 8, 1)
    asyncio.run(light.async_update())
    assert not [c for c in calls if c[1] == "send_image_data"]
