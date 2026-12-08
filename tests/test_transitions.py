"""Transitions between carousel screens, built as a GIF the panel plays itself."""
from __future__ import annotations

import io

import pytest
from PIL import Image

from tests import ha_stubs

ha_stubs.install()

from custom_components.ble_led_pixel import transitions  # noqa: E402

W, H = 64, 16
RED, BLUE, ACCENT = (255, 0, 0), (0, 0, 255), (0, 255, 0)


def png(color, size=(W, H)):
    out = io.BytesIO()
    Image.new("RGB", size, color).save(out, format="PNG")
    return out.getvalue()


def frames(gif):
    img = Image.open(io.BytesIO(gif))
    result = []
    for i in range(img.n_frames):
        img.seek(i)
        result.append((img.convert("RGB").copy(), img.info.get("duration")))
    return result


class Px:
    def __init__(self, color):
        self.color = color

    def __getitem__(self, xy):
        return self.color


@pytest.mark.parametrize("effect", transitions.TRANSITIONS)
def test_every_transition_starts_old_and_ends_new(effect):
    old, new = Px(RED), Px(BLUE)
    for y in range(H):
        for x in range(W):
            assert transitions.pixel(effect, W, H, x, y, 0, old, new, ACCENT) == RED
            assert transitions.pixel(effect, W, H, x, y, 1, old, new, ACCENT) == BLUE


@pytest.mark.parametrize("effect", transitions.TRANSITIONS)
def test_gif_plays_the_steps_then_holds_the_new_picture(effect):
    gif = transitions.build_gif(png(RED), png(BLUE), W, H, effect, ACCENT)
    got = frames(gif)
    last, hold = got[-1]
    assert last.getpixel((0, 0)) == BLUE and last.getpixel((W - 1, H - 1)) == BLUE
    assert hold == transitions.HOLD_MS
    assert all(d == transitions.FRAME_MS for _, d in got[:-1])
    # Something in between: neither all old nor all new.
    middle = got[len(got) // 2 - 1][0]
    colors = {middle.getpixel((x, y)) for x in range(W) for y in range(H)}
    assert colors != {RED} and colors != {BLUE}


def test_push_moves_the_old_picture_out_to_the_left():
    class Grid:
        def __init__(self, base):
            self.base = base

        def __getitem__(self, xy):
            return (self.base, xy[0], xy[1])

    old, new = Grid(1), Grid(2)
    # Halfway: the old picture's right half on the left, the new picture's left half on the right.
    assert transitions.pixel("push", W, H, 0, 3, 0.5, old, new, ACCENT) == (1, 32, 3)
    assert transitions.pixel("push", W, H, 40, 3, 0.5, old, new, ACCENT) == (2, 8, 3)


def test_wipe_has_an_accent_edge_and_fills_from_the_left():
    old, new = Px(RED), Px(BLUE)
    row = [transitions.pixel("wipe", W, H, x, 5, 0.5, old, new, ACCENT) for x in range(W)]
    assert row[0] == BLUE and row[-1] == RED and ACCENT in row


def test_flip_shows_the_new_top_first():
    old, new = Px(RED), Px(BLUE)
    early = [transitions.pixel("flip", W, H, 10, y, 0.4, old, new, ACCENT) for y in range(H)]
    assert early[0] == BLUE and early[-1] == RED


def test_animated_new_picture_gets_no_transition():
    out = io.BytesIO()
    a, b = Image.new("RGB", (W, H), RED), Image.new("RGB", (W, H), BLUE)
    a.save(out, format="GIF", save_all=True, append_images=[b], duration=100, loop=0)
    assert transitions.build_gif(png(RED), out.getvalue(), W, H, "fade") is None


def test_only_inside_use_transition():
    assert transitions.current() is None
    with transitions.use_transition("dissolve", ACCENT):
        spec = transitions.current()
        made = transitions.transition_for_send(png(RED), png(BLUE), ".png", W, H, spec=spec)
        assert made is not None and made[1] == ".gif"
        # Not when saving to a slot, and not without an old picture.
        assert transitions.transition_for_send(png(RED), png(BLUE), ".png", W, H, save_slot=2, spec=spec) is None
        assert transitions.transition_for_send(None, png(BLUE), ".png", W, H, spec=spec) is None
    with transitions.use_transition("none"):
        assert transitions.current() is None
    assert transitions.transition_for_send(png(RED), png(BLUE), ".png", W, H, spec=None) is None
    assert transitions.current() is None


def test_random_picks_a_real_transition():
    import random

    assert transitions.pick("random", random.Random(1)) in transitions.TRANSITIONS
    assert transitions.pick("none") is None
    assert transitions.pick("bogus") is None


def test_a_picture_of_another_size_is_fitted():
    gif = transitions.build_gif(png(RED, (32, 32)), png(BLUE, (128, 32)), W, H, "fade")
    assert frames(gif)[-1][0].size == (W, H)


def test_page_draws_the_same_transitions():
    """Fingerprints of every transition; www/ble-led-pixel-panel.js transitionPixel gives the same.

    Checked in the browser with the same loop over __bleLedPixelPanel.transitionPixel.
    """
    class F:
        def __init__(self, fn):
            self.fn = fn

        def __getitem__(self, xy):
            return self.fn(*xy)

    old, new = F(lambda a, b: (a * 3, b * 10, 100)), F(lambda a, b: (200, a, b * 5))
    got = {}
    for effect in transitions.TRANSITIONS:
        s = 0
        for t in (0.2, 0.4, 0.6, 0.8):
            for y in range(16):
                for x in range(64):
                    px = transitions.pixel(effect, 64, 16, x, y, t, old, new, (7, 7, 7))
                    s = (s * 31 + px[0] * 7 + px[1] * 13 + px[2]) % 1000000007
        got[effect] = s
    assert got == {
        "flip": 215103681, "dissolve": 735032115, "rain": 440924923, "push": 732978898,
        "slide_up": 362494056, "wipe": 424439011, "circle": 655527960, "fade": 475588362,
    }
