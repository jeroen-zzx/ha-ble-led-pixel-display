"""Wake light: schedule, hand-set colour, and pinning on the carousel."""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from tests import ha_stubs

ha_stubs.install()

from custom_components.ble_led_pixel import carousel as carousel_module  # noqa: E402
from custom_components.ble_led_pixel import wakelight  # noqa: E402
from tests.test_carousel import FakeStore, make  # noqa: E402

TZ = timezone.utc


def at(day, hh, mm):
    # 2026-12-07 is a Monday.
    return datetime(2026, 12, 7 + day, hh, mm, tzinfo=TZ)


SETTINGS = wakelight.normalize_settings(
    {"enabled": True, "days": [0, 1, 2, 3, 4], "on_time": "06:30", "green_time": "07:00", "off_time": "08:00"}
)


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


def make_light(clock):
    carousel = Recorder()
    calls = []

    async def call(domain, service, data, blocking=False):
        calls.append((domain, service, data))

    hass = SimpleNamespace(services=SimpleNamespace(async_call=call))
    light = wakelight.WakeLight(
        hass, "k", carousel, lambda suffix, platform: f"{platform}.{suffix}",
        store=FakeStore(), now=lambda: clock[0],
    )
    light.settings = dict(SETTINGS)
    return light, carousel, calls


def test_morning_runs_red_green_off():
    clock = [at(0, 6, 31)]
    light, carousel, calls = make_light(clock)
    asyncio.run(light.async_update())
    assert light.phase == "red" and carousel.pinned["data"]["bg_color"] == [255, 0, 0]
    assert ("switch", "turn_on", {"entity_id": "switch.power"}) in calls
    assert ("number", "set_value", {"entity_id": "number.brightness", "value": 20}) in calls
    clock[0] = at(0, 7, 1)
    asyncio.run(light.async_update())
    assert light.phase == "green" and carousel.pinned["data"]["bg_color"] == [0, 200, 0]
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
