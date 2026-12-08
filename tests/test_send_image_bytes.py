"""send_image_bytes: a picture held in memory goes the same way as a file."""
from __future__ import annotations

import asyncio
import io

from PIL import Image

from tests import ha_stubs

ha_stubs.install()

from tests.test_preview import make_real_api, png  # noqa: E402


def capture_plans(api):
    plans = []

    async def plan(**kwargs):
        plans.append(kwargs)
        return object()

    api._make_image_plan = plan
    return plans


def test_bytes_are_sent_with_their_type_and_recorded():
    api = make_real_api()
    plans = capture_plans(api)
    assert asyncio.run(api.send_image_bytes(png(64, 16), ".png", resize_method="fit"))
    assert plans[0]["file_extension"] == ".png"
    assert plans[0]["resize_method"] == "fit"
    assert plans[0]["save_slot"] == 0
    assert api.preview.kind == "image"
    assert Image.open(io.BytesIO(api.preview.image)).size == (64, 16)


def test_extension_without_a_dot_is_accepted():
    api = make_real_api()
    plans = capture_plans(api)
    assert asyncio.run(api.send_image_bytes(png(8, 8), "gif"))
    assert plans[0]["file_extension"] == ".gif"


def test_failed_send_records_nothing():
    api = make_real_api(ok=False)
    assert not asyncio.run(api.send_image_bytes(png(64, 16)))
    assert api.preview.image is None


def test_a_newer_request_drops_the_preview_of_an_older_one():
    api = make_real_api()

    async def scenario():
        async def slow_plan(**kwargs):
            # Something newer is requested while this picture is prepared.
            api._claim_content()
            return object()

        api._make_image_plan = slow_plan
        return await api.send_image_bytes(png(64, 16))

    # The send itself reports success (the transport drops it silently),
    # but the preview must not claim the panel shows the overtaken picture.
    asyncio.run(scenario())
    assert api.preview.image is None


def test_slot_save_survives_newer_content():
    api = make_real_api()

    async def scenario():
        async def slow_plan(**kwargs):
            api._claim_content()
            return object()

        api._make_image_plan = slow_plan
        return await api.send_image_bytes(png(64, 16), save_slot=3)

    assert asyncio.run(scenario())
    assert api.preview.image is not None


def test_send_image_file_reads_the_file_and_uses_its_suffix(tmp_path):
    api = make_real_api()
    plans = capture_plans(api)
    path = tmp_path / "pic.gif"
    buf = io.BytesIO()
    Image.new("RGB", (64, 16), (0, 0, 255)).save(buf, format="GIF")
    path.write_bytes(buf.getvalue())
    assert asyncio.run(api.send_image_file(str(path)))
    assert plans[0]["file_extension"] == ".gif"
    assert plans[0]["image_bytes"] == buf.getvalue()


def test_send_image_file_missing_file_fails_cleanly(tmp_path):
    api = make_real_api()
    assert not asyncio.run(api.send_image_file(str(tmp_path / "nope.png")))


def test_inside_a_carousel_transition_a_still_picture_becomes_a_transition_gif(monkeypatch):
    from custom_components.ble_led_pixel import api as api_module
    from custom_components.ble_led_pixel.transitions import use_transition

    sent = []
    monkeypatch.setattr(api_module, "make_image_command", lambda **kw: sent.append(kw) or object())
    api = make_real_api()
    # The real plan builder, which is where the transition is made.
    api._make_image_plan = api_module.BleLedPixelAPI._make_image_plan.__get__(api)

    # Like Home Assistant: executor jobs run in a worker thread, which does
    # not see the carousel's context variable.
    async def in_thread(job, *args):
        return await asyncio.get_running_loop().run_in_executor(None, job, *args)

    api._hass.async_add_executor_job = in_thread

    async def scenario():
        await api.send_image_bytes(png(64, 16))          # what the panel shows now
        with use_transition("wipe", (0, 255, 0)):
            await api.send_image_bytes(png(64, 16, (0, 0, 255)))  # the next screen
        await api.send_image_bytes(png(64, 16))          # outside the carousel

    asyncio.run(scenario())
    assert [kw["file_extension"] for kw in sent] == [".png", ".gif", ".png"]
    gif = Image.open(io.BytesIO(sent[1]["image_bytes"]))
    assert gif.n_frames > 1
    # The preview keeps the still picture, not the animation.
    assert Image.open(io.BytesIO(api.preview.image)).format == "PNG"
