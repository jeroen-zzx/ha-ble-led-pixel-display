"""The week schedule: blocks, overlaps, priorities, and acting only on changes."""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from tests import ha_stubs

ha_stubs.install()

from custom_components.ble_led_pixel import schedule as sched  # noqa: E402
from tests.test_carousel import FakeStore  # noqa: E402

ALL = [0, 1, 2, 3, 4, 5, 6]
WEEKDAYS = [0, 1, 2, 3, 4]


def at(day, hh, mm=0):
    """2026-12-07 is a Monday (weekday 0)."""
    return datetime(2026, 12, 7 + day, hh, mm, tzinfo=timezone.utc)


def block(layer, start, end, days=ALL, **extra):
    return {"layer": layer, "days": days, "start": start, "end": end, **extra}


NIGHT = block("dnd", "19:00", "06:00")
NAP = block("dnd", "12:00", "15:00")
ANIMALS = block("animals", "07:00", "12:00", min_minutes=1, max_minutes=2, count=10)
CAROUSEL = block("carousel", "15:00", "19:00", days=WEEKDAYS)
BRIGHT = block("brightness", "06:00", "12:00", value=30)


def test_a_block_past_midnight_belongs_to_the_day_it_starts():
    night = block("dnd", "22:00", "02:00", days=[6])  # Sunday night
    assert sched.spans(night) == [(6 * 1440 + 1320, 7 * 1440), (0, 120)]
    blocks = sched.check_blocks([night])
    assert sched.active(blocks, at(0, 1))["dnd"] is not None     # Monday 01:00
    assert sched.active(blocks, at(1, 1))["dnd"] is None         # Tuesday 01:00
    assert sched.active(blocks, at(6, 23))["dnd"] is not None


def test_nothing_may_overlap_do_not_disturb_either_way():
    with pytest.raises(Exception, match="Do not disturb is already set"):
        sched.check_blocks([NIGHT, block("animals", "18:00", "20:00")])
    with pytest.raises(Exception, match="Do not disturb is already set"):
        sched.check_blocks([block("carousel", "13:00", "14:00"), NAP])
    # On other days it may.
    sched.check_blocks([block("dnd", "12:00", "15:00", days=[5, 6]), block("animals", "12:00", "15:00", days=WEEKDAYS)])


def test_one_layer_may_not_overlap_itself_but_layers_may_overlap_each_other():
    with pytest.raises(Exception, match="Two animals blocks overlap"):
        sched.check_blocks([ANIMALS, block("animals", "11:00", "13:00")])
    blocks = sched.check_blocks([ANIMALS, BRIGHT, block("carousel", "08:00", "10:00")])
    now = sched.outcome(blocks, at(0, 9))
    assert now["state"] == "on" and now["carousel"] and now["animals"]["count"] == 10
    assert now["brightness"] == 30


def test_blocks_are_checked():
    with pytest.raises(Exception, match="Unknown schedule layer"):
        sched.check_blocks([block("party", "1:00", "2:00")])
    with pytest.raises(Exception, match="days"):
        sched.check_blocks([block("dnd", "1:00", "2:00", days=[])])
    with pytest.raises(Exception, match="time like"):
        sched.check_blocks([block("dnd", "soon", "2:00")])
    b = sched.check_blocks([block("animals", "7:00", "8:00", min_minutes=9, max_minutes=3, count=500)])[0]
    assert (b["min_minutes"], b["max_minutes"], b["count"]) == (3, 9, 60) and b["id"]


def test_outcome_priorities():
    blocks = sched.check_blocks([NIGHT, NAP, ANIMALS, CAROUSEL, BRIGHT])
    assert sched.outcome(blocks, at(0, 20))["state"] == "dnd"
    assert sched.outcome(blocks, at(0, 13))["state"] == "dnd"
    assert sched.outcome(blocks, at(0, 16))["state"] == "on"           # carousel
    assert sched.outcome(blocks, at(5, 16))["state"] == "off"          # Saturday: nothing
    assert sched.outcome(blocks, at(0, 6, 30), wake=True)["state"] == "wake"
    # The wake light is an alarm: it goes first, even in do not disturb,
    # but nothing else of the schedule comes along.
    early = sched.outcome(blocks, at(0, 5), wake=True)
    assert early["state"] == "wake" and not early["carousel"] and early["animals"] is None


class Carousel:
    def __init__(self):
        self.enabled = False

    async def async_set_enabled(self, enabled):
        self.enabled = enabled


def make(clock, wake=None, power=None):
    calls = []
    power = power if power is not None else ["off"]

    async def call(domain, service, data, blocking=False):
        calls.append((service, data.get("value")))

    states = SimpleNamespace(get=lambda entity_id: SimpleNamespace(state=power[0]) if entity_id == "switch.power" else None)
    carousel = Carousel()
    s = sched.Schedule(
        SimpleNamespace(services=SimpleNamespace(async_call=call), states=states), "k",
        entity_id=lambda suffix, platform: f"{platform}.{suffix}",
        carousel=lambda: carousel, wake_busy=lambda: bool(wake and wake[0]),
        store=FakeStore(), now=lambda: clock[0],
    )
    return s, carousel, calls


def test_it_acts_only_when_something_changes():
    clock = [at(0, 8)]
    s, carousel, calls = make(clock)
    asyncio.run(s.async_configure(True, [NIGHT, NAP, ANIMALS, CAROUSEL, BRIGHT]))
    assert calls == [("turn_on", None), ("set_value", 30)]
    calls.clear()
    asyncio.run(s.async_update())
    assert calls == []  # nothing changed: a hand-made change would stay
    clock[0] = at(0, 12, 0)
    asyncio.run(s.async_update())
    assert calls == [("turn_off", None)]
    clock[0] = at(0, 15, 0)
    calls.clear()
    asyncio.run(s.async_update())
    assert carousel.enabled and calls == [("turn_on", None)]
    clock[0] = at(0, 19, 0)
    asyncio.run(s.async_update())
    assert not carousel.enabled and calls[-1] == ("turn_off", None)


def test_the_wake_light_goes_first_and_the_schedule_comes_back_after():
    clock = [at(0, 8)]
    wake = [True]
    s, carousel, calls = make(clock, wake)
    asyncio.run(s.async_configure(True, [ANIMALS, BRIGHT]))
    assert calls == []
    wake[0] = False
    asyncio.run(s.async_update())
    assert calls == [("turn_on", None), ("set_value", 30)]


def test_off_does_nothing_and_animals_follow_their_block():
    clock = [at(0, 8)]
    s, carousel, calls = make(clock)
    asyncio.run(s.async_configure(False, [ANIMALS]))
    assert calls == [] and s.animal_timing() is None
    asyncio.run(s.async_configure(True))
    assert s.animal_timing() == {"active": True, "min_minutes": 1, "max_minutes": 2, "count": 10}
    clock[0] = at(0, 13)
    assert s.animal_timing()["active"] is False
    d = s.as_dict()
    assert d["enabled"] and d["now"]["state"] == "off" and len(d["blocks"]) == 1


def test_during_do_not_disturb_nothing_comes_on_but_elsewhere_a_hand_switch_holds():
    clock = [at(0, 20)]
    power = ["off"]
    s, carousel, calls = make(clock, power=power)
    asyncio.run(s.async_configure(True, [NIGHT, CAROUSEL]))
    assert calls == [("turn_off", None)]
    calls.clear()
    power[0] = "on"            # switched on by hand, or by something else
    carousel.enabled = True
    asyncio.run(s.async_update())
    assert calls == [("turn_off", None)] and not carousel.enabled
    # Outside any block (Saturday afternoon) a hand switch holds.
    clock[0] = at(5, 16)
    asyncio.run(s.async_update())
    calls.clear()
    power[0] = "on"
    carousel.enabled = True
    asyncio.run(s.async_update())
    assert calls == [] and carousel.enabled
    # The wake light may light it up even then.
    s2, carousel2, calls2 = make([at(0, 5)], wake=[True], power=["on"])
    asyncio.run(s2.async_configure(True, [NIGHT]))
    assert calls2 == []
