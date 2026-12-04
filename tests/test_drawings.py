"""Saved drawings: names, storage and the show_drawing action."""
from __future__ import annotations

import asyncio
import io
from pathlib import Path
from types import SimpleNamespace

import pytest
from PIL import Image

from tests import ha_stubs

ha_stubs.install()

from custom_components.ble_led_pixel import drawings  # noqa: E402
from custom_components.ble_led_pixel import text as text_module  # noqa: E402


def png(width=64, height=16):
    out = io.BytesIO()
    Image.new("RGB", (width, height), (255, 0, 0)).save(out, format="PNG")
    return out.getvalue()


def hass_at(tmp_path):
    return SimpleNamespace(config=SimpleNamespace(
        path=lambda *parts: str(tmp_path / Path(*parts))
    ))


@pytest.mark.parametrize("name, slug", [
    ("heart", "heart"), ("My Heart!", "my-heart"), ("  a_b-c ", "a_b-c"),
])
def test_names_become_safe_file_names(name, slug):
    assert drawings.normalize_name(name) == slug


@pytest.mark.parametrize("name", ["", "!!!", "../", "..", "/etc/passwd/"])
def test_unusable_names_are_refused(name):
    if name == "/etc/passwd/":
        # Slashes are replaced, so it can only ever name a file in the folder.
        assert "/" not in drawings.normalize_name(name)
        return
    with pytest.raises(Exception):
        drawings.normalize_name(name)


def test_save_list_read_delete(tmp_path):
    hass = hass_at(tmp_path)
    path = drawings.save_drawing(hass, "Heart", png())
    assert path == tmp_path / "ble_led_pixel" / "drawings" / "heart.png"
    listed = drawings.list_drawings(hass)
    assert [d["name"] for d in listed] == ["heart"]
    assert drawings.read_drawing(hass, "heart") == png()
    assert drawings.delete_drawing(hass, "heart") is True
    assert drawings.delete_drawing(hass, "heart") is False
    assert drawings.list_drawings(hass) == []


def test_only_png_is_saved(tmp_path):
    with pytest.raises(Exception, match="PNG"):
        drawings.save_drawing(hass_at(tmp_path), "x", b"GIF89a....")


def test_missing_drawing_is_a_clear_error(tmp_path):
    with pytest.raises(Exception, match="no saved drawing"):
        drawings.read_drawing(hass_at(tmp_path), "nothing")


def test_show_drawing_sends_the_file(tmp_path):
    hass = hass_at(tmp_path)
    drawings.save_drawing(hass, "heart", png())
    sent = []

    async def executor(job, *args):
        return job(*args)

    async def send_image_bytes(data, ext, resize_method="crop", save_slot=0, label=""):
        sent.append((data, ext, resize_method, save_slot))
        return True

    hass.async_add_executor_job = executor
    entity = text_module.BleLedPixelTextDisplay.__new__(text_module.BleLedPixelTextDisplay)
    entity.hass = hass
    entity._api = SimpleNamespace(send_image_bytes=send_image_bytes)
    asyncio.run(entity.async_show_drawing(name="heart", save_slot=2))
    assert sent == [(png(), ".png", "fit", 2)]
