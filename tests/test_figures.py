"""Own walking figures: two shapes, a motion, saved next to the drawings."""
from __future__ import annotations

import base64
import io
from pathlib import Path
from types import SimpleNamespace

import pytest
from PIL import Image

from tests import ha_stubs

ha_stubs.install()

from custom_components.ble_led_pixel import figures, walkers  # noqa: E402


def hass_at(tmp_path):
    return SimpleNamespace(config=SimpleNamespace(path=lambda *parts: str(tmp_path / Path(*parts))))


def shape(colour, y=0, size=(8, 8)):
    img = Image.new("RGB", size)
    for x in range(2, 6):
        img.putpixel((x, 2 + y), colour)
        img.putpixel((x, 3 + y), colour)
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return base64.b64encode(buf.getvalue()).decode()


def figure(**extra):
    return {"name": "My Bird", "motion": "walk", "height": 3,
            "frames": [shape((255, 0, 0)), "data:image/png;base64," + shape((255, 0, 0), 1)], **extra}


def test_save_list_read_delete(tmp_path):
    hass = hass_at(tmp_path)
    saved = figures.save_figure(hass, figure(motion="hop", height=99))
    assert saved["name"] == "my-bird" and saved["height"] == figures.MAX_HOP
    assert not saved["frames"][1].startswith("data:")
    assert [f["name"] for f in figures.list_figures(hass)] == ["my-bird"]
    assert figures.read_figure(hass, "my-bird")["motion"] == "hop"
    assert figures.delete_figure(hass, "my-bird") and not figures.delete_figure(hass, "my-bird")
    assert figures.list_figures(hass) == []


@pytest.mark.parametrize("bad, match", [
    ({"frames": [shape((1, 1, 1))]}, "two shapes"),
    ({"motion": "swim"}, "Unknown motion"),
    ({"frames": ["bm90IGEgcG5n", shape((1, 1, 1))]}, "PNG"),
    ({"frames": [shape((1, 1, 1), size=(40, 8)), shape((1, 1, 1))]}, "at most"),
    ({"name": "../../etc"}, None),
])
def test_bad_figures_are_refused(tmp_path, bad, match):
    raw = figure(**bad)
    if match is None:  # a path becomes a plain name, never a path
        assert figures.normalize_figure(raw)["name"] == "etc"
        return
    with pytest.raises(Exception, match=match):
        figures.normalize_figure(raw)


@pytest.mark.parametrize("motion", figures.MOTIONS)
def test_every_motion_walks_across(motion):
    fig = figures.normalize_figure(figure(motion=motion))
    base = io.BytesIO()
    Image.new("RGB", (64, 16)).save(base, "PNG")
    gif = walkers._figure_walk(fig, base.getvalue(), 64, 16, leftward=False)
    img = Image.open(io.BytesIO(gif))
    assert img.size == (64, 16) and img.n_frames > 4
    walk = walkers._figure_walk(figures.normalize_figure(figure()), base.getvalue(), 64, 16, False)
    if motion == "run":  # twice the step: about half the frames
        assert img.n_frames < Image.open(io.BytesIO(walk)).n_frames * 0.7


def test_the_two_shapes_line_up():
    frames = walkers.figure_frames(
        [base64.b64decode(shape((255, 0, 0))), base64.b64decode(shape((255, 0, 0), 1))], 16
    )
    assert frames[0].size == frames[1].size == (4, 3)
