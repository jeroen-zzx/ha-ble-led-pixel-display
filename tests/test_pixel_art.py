"""Photo -> pixel art: conversion, sources and the actions that use it."""
from __future__ import annotations

import asyncio
import base64
import io
from pathlib import Path
from types import SimpleNamespace

import pytest
from PIL import Image, ImageDraw

from tests import ha_stubs

ha_stubs.install()

from custom_components.ble_led_pixel import http_api, image_data, photo, pixelart  # noqa: E402
from custom_components.ble_led_pixel import text as text_module  # noqa: E402
from custom_components.ble_led_pixel.pixelart import PixelArtOptions  # noqa: E402


def run(coro):
    return asyncio.run(coro)


def photo_bytes(width=800, height=600, fmt="JPEG"):
    """A 'photo': blue sky, green ground, a red house left, a yellow sun right."""
    img = Image.new("RGB", (width, height), (100, 160, 230))
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, height * 2 // 3, width, height], fill=(60, 140, 60))
    draw.rectangle([width // 8, height // 2, width // 3, height * 3 // 4], fill=(190, 40, 40))
    draw.ellipse([width * 3 // 4, height // 10, width * 9 // 10, height // 3], fill=(255, 230, 90))
    out = io.BytesIO()
    img.save(out, format=fmt)
    return out.getvalue()


def colors_of(img):
    return {img.getpixel((x, y)) for x in range(img.width) for y in range(img.height)}


@pytest.mark.parametrize("size", [(64, 16), (32, 32), (128, 16), (96, 16)])
def test_result_has_the_panel_size(size):
    img = pixelart.photo_to_pixel_art_image(photo_bytes(), *size)
    assert img.size == size and img.mode == "RGB"


def test_colours_are_reduced():
    img = pixelart.photo_to_pixel_art_image(photo_bytes(), 64, 16, PixelArtOptions(colors=4))
    assert len(colors_of(img)) <= 4


def test_vivid_palette_only_uses_its_colours():
    img = pixelart.photo_to_pixel_art_image(photo_bytes(), 64, 16, PixelArtOptions(palette="vivid"))
    assert colors_of(img) <= set(pixelart.VIVID_PALETTE)


def test_grayscale_has_no_colour():
    img = pixelart.photo_to_pixel_art_image(photo_bytes(), 32, 32, PixelArtOptions(palette="grayscale"))
    assert all(r == g == b for r, g, b in colors_of(img))


def test_fit_keeps_the_whole_photo_between_black_bars():
    img = pixelart.photo_to_pixel_art_image(photo_bytes(), 64, 16, PixelArtOptions(crop="fit"))
    assert img.getpixel((0, 8)) == (0, 0, 0)
    assert img.getpixel((63, 8)) == (0, 0, 0)
    assert img.getpixel((32, 8)) != (0, 0, 0)


def test_focus_picks_the_part_of_the_photo():
    # A tall strip: the top half red, the bottom half blue.
    tall = Image.new("RGB", (100, 400), (220, 30, 30))
    ImageDraw.Draw(tall).rectangle([0, 200, 100, 400], fill=(30, 30, 220))
    out = io.BytesIO()
    tall.save(out, format="PNG")
    top = pixelart.photo_to_pixel_art_image(out.getvalue(), 64, 16, PixelArtOptions(focus_y=0.0))
    bottom = pixelart.photo_to_pixel_art_image(out.getvalue(), 64, 16, PixelArtOptions(focus_y=1.0))
    assert top.getpixel((32, 8))[0] > top.getpixel((32, 8))[2]
    assert bottom.getpixel((32, 8))[2] > bottom.getpixel((32, 8))[0]



def test_zoom_takes_a_smaller_part_around_the_focus():
    # 400x100 (same shape as 64x16): green with a red square right of centre.
    wide = Image.new("RGB", (400, 100), (30, 200, 30))
    ImageDraw.Draw(wide).rectangle([280, 30, 320, 70], fill=(220, 30, 30))
    out = io.BytesIO()
    wide.save(out, format="PNG")
    whole = pixelart.photo_to_pixel_art_image(out.getvalue(), 64, 16, PixelArtOptions(crop="center"))
    close = pixelart.photo_to_pixel_art_image(
        out.getvalue(), 64, 16, PixelArtOptions(crop="center", focus_x=0.75, focus_y=0.5, zoom=4))
    red = lambda img: sum(1 for p in img.getdata() if p[0] > 150 and p[1] < 100)
    assert red(close) > 3 * red(whole)
    assert red(close) > 0.4 * 64 * 16


def test_the_card_may_ask_for_zoom():
    from custom_components.ble_led_pixel.http_api import options_from_request

    assert options_from_request({"zoom": "2.5"}).zoom == 2.5
    assert options_from_request({"zoom": 50}).zoom == 8.0
    assert options_from_request({}).zoom == 1.0

def test_dark_pixels_are_switched_off():
    dim = Image.new("RGB", (64, 16), (10, 10, 10))
    ImageDraw.Draw(dim).rectangle([20, 4, 40, 12], fill=(250, 250, 250))
    out = io.BytesIO()
    dim.save(out, format="PNG")
    img = pixelart.photo_to_pixel_art_image(
        out.getvalue(), 64, 16, PixelArtOptions(contrast=1.0, saturation=1.0, sharpen=False)
    )
    assert img.getpixel((2, 2)) == (0, 0, 0)


def test_transparent_png_lands_on_black():
    clear = Image.new("RGBA", (64, 16), (255, 0, 0, 0))
    out = io.BytesIO()
    clear.save(out, format="PNG")
    img = pixelart.photo_to_pixel_art_image(out.getvalue(), 64, 16)
    assert colors_of(img) == {(0, 0, 0)}


def test_png_bytes_round_trip():
    data = pixelart.photo_to_pixel_art(photo_bytes(fmt="PNG"), 64, 16)
    assert Image.open(io.BytesIO(data)).size == (64, 16)


# --- sources -----------------------------------------------------------------


def media_hass(tmp_path):
    local = tmp_path / "media"
    local.mkdir()
    (local / "holiday.jpg").write_bytes(b"jpeg")
    images = tmp_path / "config" / "image" / "abc123"
    images.mkdir(parents=True)
    (images / "original").write_bytes(b"upload")
    config = SimpleNamespace(
        media_dirs={"local": str(local)},
        path=lambda *parts: str(tmp_path / "config" / Path(*parts)),
    )
    return SimpleNamespace(config=config)


def test_media_source_id_resolves_inside_its_folder(tmp_path):
    hass = media_hass(tmp_path)
    path = photo.resolve_media_path(hass, "media-source://media_source/local/holiday.jpg")
    assert path.read_bytes() == b"jpeg"
    path = photo.resolve_media_path(hass, "media-source://image/abc123")
    assert path.read_bytes() == b"upload"


@pytest.mark.parametrize("media", [
    "media-source://media_source/local/../../etc/passwd",
    "media-source://media_source/local/%2e%2e/%2e%2e/secret",
    "media-source://image/../../secrets.yaml",
    "media-source://media_source/other/x.jpg",
    "/config/www/x.jpg",
])
def test_media_ids_cannot_escape(tmp_path, media):
    with pytest.raises(Exception):
        photo.resolve_media_path(media_hass(tmp_path), media)


def test_exactly_one_source_is_required():
    with pytest.raises(Exception, match="exactly one"):
        run(photo.async_load_picture(SimpleNamespace(), file_path="/a", url="http://b"))
    with pytest.raises(Exception, match="exactly one"):
        run(photo.async_load_picture(SimpleNamespace()))


def test_media_selector_answer_is_accepted(tmp_path):
    hass = media_hass(tmp_path)

    async def executor(job, *args):
        return job(*args)

    hass.async_add_executor_job = executor
    data = run(photo.async_load_picture(
        hass, media={"media_content_id": "media-source://media_source/local/holiday.jpg"}
    ))
    assert data == b"jpeg"


# --- inline image data -------------------------------------------------------


def test_image_data_accepts_png_gif_and_data_urls():
    png = photo_bytes(16, 8, "PNG")
    assert image_data.decode_image_data(base64.b64encode(png).decode()) == (png, ".png")
    url = "data:image/png;base64," + base64.b64encode(png).decode()
    assert image_data.decode_image_data(url)[1] == ".png"
    gif = io.BytesIO()
    Image.new("RGB", (4, 4)).save(gif, format="GIF")
    assert image_data.decode_image_data(base64.b64encode(gif.getvalue()).decode())[1] == ".gif"


@pytest.mark.parametrize("bad", ["not base64!!", base64.b64encode(b"plain text").decode()])
def test_image_data_refuses_other_things(bad):
    with pytest.raises(Exception):
        image_data.decode_image_data(bad)


# --- preview endpoint options ------------------------------------------------


def test_request_options_are_clamped_and_unknown_values_ignored():
    opts = http_api.options_from_request({
        "crop": "fit", "palette": "nonsense", "colors": 500, "contrast": "9",
        "focus_x": -3, "dither": 1, "black_point": "x",
    })
    assert opts.crop == "fit"
    assert opts.palette == "adaptive"
    assert opts.colors == 64
    assert opts.contrast == 3.0
    assert opts.focus_x == 0.0
    assert opts.dither is True
    assert opts.black_point == PixelArtOptions().black_point


# --- the action on a panel ---------------------------------------------------


def test_send_photo_converts_for_the_panel_and_sends(monkeypatch):
    sent = []

    async def load(hass, **kwargs):
        return photo_bytes()

    async def executor(job, *args):
        return job(*args)

    async def device_info():
        return {"width": 64, "height": 16}

    async def send_image_bytes(data, ext, resize_method="crop", save_slot=0, label=""):
        sent.append((data, ext, save_slot))
        return True

    monkeypatch.setattr(photo, "async_load_picture", load)
    entity = text_module.BleLedPixelTextDisplay.__new__(text_module.BleLedPixelTextDisplay)
    entity.hass = SimpleNamespace(async_add_executor_job=executor)
    entity._api = SimpleNamespace(
        get_device_info=device_info,
        _resolved_dimensions=lambda info: (info["width"], info["height"]),
        send_image_bytes=send_image_bytes,
    )
    run(entity.async_send_photo(media="media-source://x", colors=8, save_slot=4))
    (data, ext, slot), = sent
    assert ext == ".png" and slot == 4
    img = Image.open(io.BytesIO(data)).convert("RGB")
    assert img.size == (64, 16) and len(colors_of(img)) <= 8
