"""Walking animals: the pictures, the GIF, the schedule and one walk."""
from __future__ import annotations

import asyncio
import io
import random
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest
from PIL import Image

from tests import ha_stubs

ha_stubs.install()

from custom_components.ble_led_pixel import walkers  # noqa: E402
from custom_components.ble_led_pixel.transitions import HOLD_MS  # noqa: E402
from tests.test_carousel import FakeStore  # noqa: E402
from tests.test_preview import make_real_api, png  # noqa: E402

TZ = timezone.utc


def at(day, hh, mm):
    # 2026-12-07 is a Monday.
    return datetime(2026, 12, 7 + day, hh, mm, tzinfo=TZ)


def frames_of(gif):
    img = Image.open(io.BytesIO(gif))
    out = []
    for i in range(img.n_frames):
        img.seek(i)
        out.append((img.convert("RGB").copy(), img.info.get("duration")))
    return out


@pytest.mark.parametrize("name", list(walkers.ANIMALS))
def test_every_animal_fits_a_16_pixel_panel(name):
    frames = walkers.animal_frames(name)
    assert len(frames) >= 2
    rows = walkers.ANIMALS[name]["frames"]
    for frame_rows in rows:
        assert len({len(r) for r in frame_rows}) == 1, "ragged rows"
        assert set("".join(frame_rows)) <= set(walkers.PALETTE) | {"."}
    for f in frames:
        lift = max(walkers.ANIMALS[name].get("lift") or [0])
        assert f.height + lift <= 16


def test_a_walk_crosses_the_panel_and_ends_on_the_picture_it_started_on():
    base = Image.new("RGB", (64, 16), (0, 0, 120))
    gif = walkers.build_walk_gif(base, walkers.animal_frames("duck"))
    frames = frames_of(gif)
    # It peeks in at the start; at the end only the picture is left.
    assert sum(1 for p in frames[0][0].getdata() if p != (0, 0, 120)) <= 2 * 16
    last, held = frames[-1]
    assert last.getcolors() == [(64 * 16, (0, 0, 120))]
    assert held == HOLD_MS
    assert all(d == walkers.FRAME_MS for _, d in frames[:-1])
    # Somewhere in the middle the duck is on the panel.
    middle = frames[len(frames) // 2][0]
    assert any(p != (0, 0, 120) for p in middle.getdata())


def test_a_walk_can_go_the_other_way():
    base = Image.new("RGB", (64, 16))
    right = frames_of(walkers.build_walk_gif(base, walkers.animal_frames("horse")))
    left = frames_of(walkers.build_walk_gif(base, walkers.animal_frames("horse"), leftward=True))

    def first_lit_x(img):
        return min(x for x in range(64) for y in range(16) if img.getpixel((x, y)) != (0, 0, 0))

    assert first_lit_x(right[5][0]) < 10 < first_lit_x(left[5][0])


def test_a_drawing_walks_as_its_lit_pixels():
    drawing = Image.new("RGB", (64, 16))
    for x in range(30, 36):
        for y in range(2, 14):
            drawing.putpixel((x, y), (255, 255, 255))
    buf = io.BytesIO()
    drawing.save(buf, "PNG")
    figure = walkers.drawing_figure(buf.getvalue(), 16)
    assert figure.size == (6, 12)
    assert walkers.drawing_figure(png(64, 16, (0, 0, 0)), 16) is None


SETTINGS = walkers.normalize_settings({
    "enabled": True, "days": [0, 1, 2, 3, 4], "start_time": "07:30", "end_time": "19:30",
})


@pytest.mark.parametrize("moment, ok", [
    (at(0, 7, 29), False), (at(0, 7, 30), True), (at(0, 19, 29), True), (at(0, 19, 30), False),
    (at(5, 12, 0), False),  # Saturday
])
def test_window(moment, ok):
    assert walkers.in_window(SETTINGS, moment) is ok


def test_a_window_past_midnight_belongs_to_the_day_it_started():
    night = {**SETTINGS, "start_time": "22:00", "end_time": "02:00"}
    assert walkers.in_window(night, at(0, 23, 0))
    assert walkers.in_window(night, at(1, 1, 0))       # Monday night
    assert not walkers.in_window(night, at(0, 1, 0))   # Sunday night: no
    assert not walkers.in_window(night, at(0, 12, 0))


def test_settings_are_checked():
    s = walkers.normalize_settings({"min_minutes": 30, "max_minutes": 5, "animals": ["horse", "bee"]})
    assert (s["min_minutes"], s["max_minutes"]) == (5, 30)
    assert s["animals"] == ["bee", "horse"]
    with pytest.raises(Exception, match="Unknown animal"):
        walkers.normalize_settings({"animals": ["dragon"]})


def make(picture=b"x", may=True, now=None, sleep=None):
    sent = []

    async def send(gif, still):
        sent.append((gif, still))
        return True

    async def run(job, *args):
        return job(*args)

    async def read_drawing(name):
        img = Image.new("RGB", (64, 16))
        img.paste((255, 255, 255), (10, 4, 18, 16))
        buf = io.BytesIO()
        img.save(buf, "PNG")
        return buf.getvalue()

    hass = SimpleNamespace(async_add_executor_job=run)
    w = walkers.Walkers(
        hass, "k", send=send,
        current_picture=lambda: png(64, 16, (0, 90, 0)) if picture else None,
        size=lambda: (64, 16), may_walk=lambda: may, read_drawing=read_drawing,
        store=FakeStore(), now=now or (lambda: at(0, 12, 0)),
        **({"sleep": sleep} if sleep else {}), rng=random.Random(1),
    )
    return w, sent


def test_one_walk_sends_a_gif_and_keeps_the_still_picture():
    w, sent = make()
    assert asyncio.run(w.walk("bee"))
    gif, still = sent[0]
    assert Image.open(io.BytesIO(gif)).n_frames > 10
    assert Image.open(io.BytesIO(still)).format == "PNG"
    assert w.last_walk == "bee"


def test_a_drawing_can_walk_too():
    w, sent = make()
    assert asyncio.run(w.walk("drawing:mine"))
    assert Image.open(io.BytesIO(sent[0][0])).n_frames > 10


def test_no_walk_without_a_picture_or_when_the_panel_is_busy():
    w, sent = make(picture=False)
    assert not asyncio.run(w.walk("frog"))
    w, sent = make(may=False)
    assert not asyncio.run(w.walk("frog"))
    # Asked for by hand, a busy panel does not stop it.
    assert asyncio.run(w.walk("frog", check=False))


def test_the_loop_walks_only_inside_the_window():
    clock = [at(0, 6, 0)]
    slept = []

    async def sleep(seconds):
        slept.append(seconds)
        clock[0] = {1: at(0, 7, 0), 2: at(0, 12, 0), 3: at(0, 20, 0)}.get(len(slept), clock[0])
        if len(slept) > 3:
            raise asyncio.CancelledError

    w, sent = make(now=lambda: clock[0], sleep=sleep)

    async def scenario():
        await w.async_configure(**SETTINGS)
        w.stop()
        with pytest.raises(asyncio.CancelledError):
            await w._run()

    asyncio.run(scenario())
    assert len(sent) == 1  # only the walk at 12:00
    # Outside the window (06:00) it looks again within a minute; inside, it
    # waits between min_minutes and max_minutes.
    assert slept[0] <= 60
    assert all(s <= SETTINGS["max_minutes"] * 60 for s in slept)


def test_the_panel_remembers_the_still_picture_not_the_walk(monkeypatch):
    from custom_components.ble_led_pixel import api as api_module

    monkeypatch.setattr(api_module, "make_image_command", lambda **kw: object())
    api = make_real_api()
    still = png(64, 16, (0, 0, 200))
    gif = walkers.build_walk_gif(Image.open(io.BytesIO(still)).convert("RGB"), walkers.animal_frames("frog"))
    assert asyncio.run(api.send_image_bytes(gif, ".gif", shown_as=still))
    shown = Image.open(io.BytesIO(api.preview.image))
    assert getattr(shown, "n_frames", 1) == 1
    assert shown.convert("RGB").getpixel((0, 0)) == (0, 0, 200)


def _frame_boxes(gif):
    img = Image.open(io.BytesIO(gif))
    boxes = []
    for i in range(img.n_frames):
        img.seek(i)
        boxes.append(img.tile[0][1] if img.tile else None)
    return boxes


def test_every_frame_is_whole_because_the_panel_cannot_draw_partial_frames():
    from custom_components.ble_led_pixel import transitions

    base = Image.new("RGB", (64, 16), (0, 120, 0))
    walk = walkers.build_walk_gif(base, walkers.animal_frames("duck"))
    assert set(_frame_boxes(walk)) == {(0, 0, 64, 16)}
    old, new = io.BytesIO(), io.BytesIO()
    Image.new("RGB", (64, 16), (200, 0, 0)).save(old, "PNG")
    base.save(new, "PNG")
    tr = transitions.build_gif(old.getvalue(), new.getvalue(), 64, 16, "wipe")
    assert set(_frame_boxes(tr)) == {(0, 0, 64, 16)}


def test_one_colour_table_for_all_frames_because_the_panel_uses_only_the_first():
    from custom_components.ble_led_pixel import transitions
    from tests.gif_tables import local_tables

    base = Image.new("RGB", (64, 16), (0, 200, 0))
    walk = walkers.build_walk_gif(base, walkers.animal_frames("duck"), leftward=True)
    assert not any(local_tables(walk))
    old, new = io.BytesIO(), io.BytesIO()
    Image.new("RGB", (64, 16), (200, 0, 0)).save(old, "PNG")
    base.save(new, "PNG")
    tr = transitions.build_gif(old.getvalue(), new.getvalue(), 64, 16, "flip")
    assert not any(local_tables(tr))
    # The colours survive the shared palette.
    frames = frames_of(walk)
    assert (255, 210, 0) in {p for img, _ in frames for p in img.getdata()}


def test_by_default_the_rest_goes_dark_while_an_animal_walks():
    green = png(64, 16, (0, 200, 0))
    dark = frames_of(walkers._animal_walk("duck", green, 64, 16, False))
    assert (0, 200, 0) not in set(dark[len(dark) // 2][0].getdata())
    assert set(dark[-1][0].getdata()) == {(0, 200, 0)}  # the picture comes back
    kept = frames_of(walkers._animal_walk("duck", green, 64, 16, False, keep=True))
    assert (0, 200, 0) in set(kept[len(kept) // 2][0].getdata())


def _payload(plan):
    """The picture bytes a SendPlan carries (the header of each window cut off)."""
    data = b""
    for window in plan.windows:
        frame = window.data
        start = frame.index(b"GIF89a") if not data else None
        data += frame[start:] if start is not None else frame[frame.index(bytes([0x03, 0x00, 0x02])) + 13:]
    return data


def test_our_gif_reaches_the_panel_byte_for_byte():
    from custom_components.ble_led_pixel.device.image import make_image_command
    from tests.gif_tables import local_tables

    base = Image.new("RGB", (64, 16), (0, 200, 0))
    gif = walkers.build_walk_gif(base, walkers.animal_frames("duck"))
    info = {"width": 64, "height": 16}
    plan = make_image_command(image_bytes=gif, file_extension=".gif", device_info_dict=info, as_is=True)
    assert gif in b"".join(w.data for w in plan.windows) or _payload(plan) == gif
    # Without as_is pypixelcolor re-encodes it, a colour table per frame:
    # the reason the panel showed the walk wrongly.
    other = make_image_command(image_bytes=gif, file_extension=".gif", device_info_dict=info)
    raw = b"".join(w.data for w in other.windows)
    assert any(local_tables(raw[raw.index(b"GIF89a"):]))


def test_walks_and_transitions_ask_for_as_is(monkeypatch):
    from custom_components.ble_led_pixel import api as api_module

    seen = []
    monkeypatch.setattr(api_module, "make_image_command", lambda **kw: seen.append(kw) or object())
    api = make_real_api()
    # The real plan builder, which hands as_is on.
    api._make_image_plan = api_module.BleLedPixelAPI._make_image_plan.__get__(api)

    async def run(job, *args):
        return job(*args)

    api._hass.async_add_executor_job = run
    gif = walkers.build_walk_gif(Image.new("RGB", (64, 16)), walkers.animal_frames("bee"))
    assert asyncio.run(api.send_image_bytes(gif, ".gif", as_is=True))
    assert seen[-1].get("as_is") is True
    assert asyncio.run(api.send_image_bytes(png(64, 16), ".png"))
    assert "as_is" not in seen[-1]


def test_scrolling_layouts_and_group_pieces_share_one_colour_table():
    from custom_components.ble_led_pixel import group_span
    from custom_components.ble_led_pixel.gif import save_gif, size_of
    from tests.gif_tables import local_tables

    frames = [Image.new("RGB", (128, 16), c) for c in [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 210, 0)]]
    whole = save_gif(frames, [80] * 4)
    assert size_of(whole) == (128, 16) and not any(local_tables(whole))
    for piece, ext in group_span.split_media(whole, [(0, 0, 64, 16), (64, 0, 128, 16)]):
        assert ext == ".gif" and size_of(piece) == (64, 16)
        assert not any(local_tables(piece))
    # Only the colours it uses go in the table: a two-colour GIF stays small.
    two = save_gif([Image.new("RGB", (64, 16)), Image.new("RGB", (64, 16), (255, 255, 255))], [80, 80])
    assert len(two) < 200


def test_as_is_only_for_a_gif_at_the_panels_size():
    from custom_components.ble_led_pixel.device.image import make_image_command
    from custom_components.ble_led_pixel.gif import save_gif

    wide = save_gif([Image.new("RGB", (128, 16)), Image.new("RGB", (128, 16), (9, 9, 9))], [80, 80])
    plan = make_image_command(image_bytes=wide, file_extension=".gif",
                              device_info_dict={"width": 64, "height": 16}, as_is=True)
    raw = b"".join(w.data for w in plan.windows)
    assert wide not in raw  # resized by pypixelcolor instead


def test_every_animal_is_drawn_square_and_in_known_colours():
    assert {"pig", "dog", "cat", "monkey"} <= set(walkers.ANIMALS)
    for name, spec in walkers.ANIMALS.items():
        for frame in spec["frames"]:
            assert len({len(row) for row in frame}) == 1, name
            assert len(frame) + max(spec.get("lift") or [0]) <= 16, name
            assert {c for row in frame for c in row} <= set(walkers.PALETTE) | {"."}, name


def test_count_spreads_walks_over_the_stretch_and_never_overlaps():
    import datetime as dt

    w, _ = make()
    plan = {"active": True, "min_minutes": 1, "max_minutes": 2, "count": 10}
    gaps = [w._gap(plan) for _ in range(50)]
    assert 6 <= min(gaps) and max(gaps) <= 12
    w._busy_until = w._now() + dt.timedelta(seconds=20)
    assert w._gap(plan) >= 20
    w._busy_until = None
    assert w._gap({**plan, "active": False, "min_minutes": 30, "max_minutes": 40, "count": 1}) <= 60


def test_random_picks_again_for_every_walk():
    w, sent = make()
    for _ in range(12):
        assert asyncio.run(w.walk(walkers.RANDOM))
    assert w.last_walk in w.choices()
    picked = set()
    for _ in range(30):
        asyncio.run(w.walk("random"))
        picked.add(w.last_walk)
    assert len(picked) > 3
