"""Animals that now and then walk across the display.

Every so often (a random moment between ``min_minutes`` and
``max_minutes``), but only between ``start_time`` and ``end_time`` on the
chosen days, an animal walks from one side of the panel to the other, over
whatever the panel shows. It is one GIF the panel plays itself: the frames of
the walk, then the picture that was there, held for ten minutes, so the walk
plays once (like the carousel's transitions, see transitions.py).

The animals are drawn here, pixel by pixel, for a panel 16 pixels high. Any
drawing saved with the drawing card can walk along too: its lit pixels are
the figure, black is see-through.

A walk is skipped while the panel is off, while the wake light is still
filling in, and when the panel shows something it draws itself (plain text):
there is no picture then to walk over and to leave behind.
"""
from __future__ import annotations

import asyncio
import io
import logging
import math
import random
from collections.abc import Awaitable, Callable
from datetime import datetime, time, timedelta
from typing import Any

from PIL import Image

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.storage import Store

from .const import DOMAIN
from .gif import save_gif
from .transitions import HOLD_MS

_LOGGER = logging.getLogger(__name__)

WALKERS_KEY = f"{DOMAIN}_walkers"
STORAGE_VERSION = 1

PALETTE: dict[str, tuple[int, int, int]] = {
    "K": (25, 25, 25),      # nearly black: eyes, stripes
    "W": (255, 255, 255),
    "P": (255, 120, 160),   # pink
    "O": (255, 130, 0),     # orange
    "Y": (255, 210, 0),     # yellow
    "B": (150, 80, 30),     # brown
    "D": (70, 35, 10),      # dark brown
    "T": (205, 160, 110),   # tan
    "N": (0, 130, 0),       # green
    "L": (90, 220, 60),     # light green
    "C": (150, 215, 255),   # light blue
    "R": (220, 0, 0),
    "M": (200, 60, 110),    # dark pink: snout, hooves
    "G": (170, 170, 170),   # grey
    "H": (90, 90, 90),      # dark grey
}

# Each animal faces right. "frames" alternate while it moves; "lift" raises
# a frame by that many pixels (a hop); "fly" keeps it in the air, bobbing.
ANIMALS: dict[str, dict[str, Any]] = {
    "rabbit": {
        "frames": [
            [
                "..........TT..",
                ".........TPT..",
                "........TPT...",
                "........TTTT..",
                ".......TTTKTT.",
                "..TTTTTTTTTTTP",
                ".TTTTTTTTTTTT.",
                "WTTTTTTTTTTT..",
                ".TTTTTTTTTT...",
                "..TT.....TT...",
                ".TT.......TT..",
            ],
            [
                "..........TT..",
                ".........TPT..",
                "........TPT...",
                "........TTTT..",
                ".......TTTKTT.",
                "..TTTTTTTTTTTP",
                ".TTTTTTTTTTTT.",
                "WTTTTTTTTTTT..",
                ".TTTTTTTTTT...",
                "...TT...TT....",
                "...T.....T....",
            ],
        ],
        "lift": [0, 2],
    },
    "frog": {
        "frames": [
            [
                "........WW..",
                ".......LKWL.",
                "...NNNLLLLLL",
                "..NLLLLLLLLL",
                ".NLLLLLLLRRL",
                ".NLLLLLLLLL.",
                "NNLLNNLLLL..",
                "NN..NN.LL...",
            ],
            [
                "........WW..",
                ".......LKWL.",
                "....NNLLLLLL",
                "..NNLLLLLLLL",
                "NNLLLLLLLRRL",
                "N..LLLLLLLL.",
                "......LL....",
                "............",
            ],
        ],
        "lift": [0, 4],
    },
    "bee": {
        "frames": [
            [
                "...CC.CC...",
                "...CCCCC...",
                "..YKYKYKYY.",
                ".YYKYKYKYKY",
                "KYYKYKYKYYY",
                "..YKYKYKYY.",
            ],
            [
                "...........",
                "...........",
                "..YKYKYKYY.",
                ".YYKYKYKYKY",
                "KYYKYCCCYYY",
                "..YKCCCCYY.",
            ],
        ],
        "fly": True,
    },
    "duck": {
        "frames": [
            [
                "......YYY....",
                ".....YYYYY...",
                ".....YYKYYOO.",
                ".....YYYYYOO.",
                "......YYY....",
                ".Y...YYYYY...",
                ".YYYYYYYYYY..",
                ".YYYYYWWYYYY.",
                "..YYYYYYYYY..",
                "...YYYYYYY...",
                "....O..O.....",
                "...OO..OO....",
            ],
            [
                "......YYY....",
                ".....YYYYY...",
                ".....YYKYYOO.",
                ".....YYYYYOO.",
                "......YYY....",
                ".Y...YYYYY...",
                ".YYYYYYYYYY..",
                ".YYYYYWWYYYY.",
                "..YYYYYYYYY..",
                "...YYYYYYY...",
                ".....OO.O....",
                ".....O.OO....",
            ],
        ],
    },
    "horse": {
        "frames": [
            [
                "...............DD...",
                "..............DBB...",
                ".............DBBBB..",
                ".............DBKBBB.",
                "............DBBBBBBB",
                "............DBBB.BBB",
                "...........DBBB.....",
                "..DDBBBBBBBBBBB.....",
                ".DDBBBBBBBBBBBB.....",
                "DD.BBBBBBBBBBBB.....",
                "D..BBBBBBBBBBB......",
                "...BB.BB...BB.BB....",
                "...BB.BB...BB.BB....",
                "...BB.BB...BB.BB....",
                "...DD.DD...DD.DD....",
            ],
            [
                "...............DD...",
                "..............DBB...",
                ".............DBBBB..",
                ".............DBKBBB.",
                "............DBBBBBBB",
                "............DBBB.BBB",
                "...........DBBB.....",
                "..DDBBBBBBBBBBB.....",
                ".DDBBBBBBBBBBBB.....",
                "DD.BBBBBBBBBBBB.....",
                "D..BBBBBBBBBBB......",
                "...BB..BB.BB...BB...",
                "..BB...BB.BB....BB..",
                ".BB....BB..BB....B..",
                ".DD....DD..DD....DD.",
            ],
        ],
    },
    "pig": {
        "frames": [
            [
                "...........P...",
                "..........PPP..",
                "M.PPPPPPPPPPKP.",
                ".MPPPPPPPPPPPMM",
                "..PPPPPPPPPPPMM",
                "..PPPPPPPPPPPP.",
                "...PPPPPPPPPP..",
                "...PP.PP.PP.PP.",
                "...MM.MM.MM.MM.",
            ],
            [
                "...........P...",
                "..........PPP..",
                "M.PPPPPPPPPPKP.",
                ".MPPPPPPPPPPPMM",
                "..PPPPPPPPPPPMM",
                "..PPPPPPPPPPPP.",
                "...PPPPPPPPPP..",
                "....PPP...PPP..",
                "....MMM...MMM..",
            ],
        ],
    },
    "dog": {
        "frames": [
            [
                "...........DBB..",
                "..........DBBBB.",
                "..........DBKBBK",
                "B.........BBBBB.",
                ".B........BBB...",
                "..BBBBBBBBBBB...",
                "..BBBBBBBBBBB...",
                "..BTTTTTTTTB....",
                "..BB.BB..BB.BB..",
                "..BB.BB..BB.BB..",
                "..DD.DD..DD.DD..",
            ],
            [
                "...........DBB..",
                "..........DBBBB.",
                "..........DBKBBK",
                "..........BBBBB.",
                "BB........BBB...",
                "..BBBBBBBBBBB...",
                "..BBBBBBBBBBB...",
                "..BTTTTTTTTB....",
                "...BB.BBBB.BB...",
                "..BB...BB...BB..",
                "..DD...DD...DD..",
            ],
        ],
    },
    "cat": {
        "frames": [
            [
                "G..........G..G.",
                "G..........GGGG.",
                "G..........GGKGG",
                ".G.........GGGGP",
                ".G..........GGG.",
                "..GGHGGHGGHGG...",
                "..GGGGGGGGGGGG..",
                "..GGGGGGGGGGG...",
                "..GG.GG..GG.GG..",
                "..HH.HH..HH.HH..",
            ],
            [
                "...........G..G.",
                "G..........GGGG.",
                "G..........GGKGG",
                "G..........GGGGP",
                ".G..........GGG.",
                "..GGHGGHGGHGG...",
                "..GGGGGGGGGGGG..",
                "..GGGGGGGGGGG...",
                "..GG..GGGG..GG..",
                ".HH...HH.HH...HH",
            ],
        ],
    },
    "monkey": {
        "frames": [
            [
                "..........BBB.",
                ".........BTTTB",
                "........BBTKTT",
                "........BBTTTT",
                ".........BTTT.",
                "...BBBBBBBBB..",
                "..BBBBBBBBBBB.",
                "B.BBBBBBBBBBTT",
                "B..BBBBBBBB...",
                ".B.BB....BB...",
                "...BB....BB...",
                "...TT....TT...",
            ],
            [
                "..........BBB.",
                ".........BTTTB",
                "........BBTKTT",
                "........BBTTTT",
                "............TT",
                "...BBBBBBBBBB.",
                "..BBBBBBBBBBB.",
                "BBBBBBBBBBBB..",
                "...BBBBBBBB...",
                "..BB......BB..",
                ".TT........TT.",
                "..............",
            ],
        ],
        "lift": [0, 3],
    },
}
DEFAULTS: dict[str, Any] = {
    "enabled": False,
    "days": [0, 1, 2, 3, 4, 5, 6],  # Monday is 0
    "start_time": "07:30",
    "end_time": "19:30",
    "min_minutes": 10,
    "max_minutes": 20,
    # How many walks in each stretch of min_minutes to max_minutes, spread
    # evenly: 10 in 1 to 2 minutes is one every 6 to 12 seconds.
    "count": 1,
    "animals": list(ANIMALS),
    # False: the other LEDs go dark while an animal walks; True: it walks
    # over the picture. Either way the picture comes back afterwards.
    "keep_background": False,
    # Drawings from the drawing card that walk along too.
    "drawings": [],
    # Your own figures (figures.py) that walk along too.
    "figures": [],
}

MAX_COUNT = 60
# Between two walks at least this long after the first has crossed: the
# panel needs a moment to take the next GIF over Bluetooth.
MIN_PAUSE = 1.0
# Choose another animal or drawing for every walk.
RANDOM = "random"

# A walk: this many pixels per frame, this long per frame.
STEP = 2
FRAME_MS = 70


# --- the pictures ------------------------------------------------------------


def _from_rows(rows: list[str]) -> Image.Image:
    img = Image.new("RGBA", (len(rows[0]), len(rows)), (0, 0, 0, 0))
    px = img.load()
    for y, row in enumerate(rows):
        for x, char in enumerate(row):
            if char in PALETTE:
                px[x, y] = (*PALETTE[char], 255)
    return img


def animal_frames(name: str) -> list[Image.Image]:
    return [_from_rows(rows) for rows in ANIMALS[name]["frames"]]


def drawing_figure(png: bytes, max_height: int) -> Image.Image | None:
    """The lit part of a drawing as a figure (black is see-through), or None."""
    img = Image.open(io.BytesIO(png)).convert("RGB")
    mask = img.convert("L").point(lambda v: 255 if v > 12 else 0)
    box = mask.getbbox()
    if box is None:
        return None
    figure = img.crop(box).convert("RGBA")
    figure.putalpha(mask.crop(box))
    if figure.height > max_height:
        scale = max_height / figure.height
        figure = figure.resize(
            (max(1, round(figure.width * scale)), max_height), Image.NEAREST
        )
    return figure


def build_walk_gif(
    base: Image.Image,
    frames: list[Image.Image],
    *,
    lift: list[int] | None = None,
    fly: bool = False,
    bob: bool = False,
    leftward: bool = False,
    end: Image.Image | None = None,
    step: int = STEP,
) -> bytes:
    """The walk over `base` as a GIF that ends on `end` (or `base`) and stays there."""
    width, height = base.size
    if leftward:
        frames = [f.transpose(Image.FLIP_LEFT_RIGHT) for f in frames]
    lift = lift or [0] * len(frames)
    sprite_w = max(f.width for f in frames)
    out_frames = []
    plain = base.convert("RGB").tobytes()
    # From just peeking in to just gone: no frame equals the picture alone,
    # or the GIF writer would merge it into the held last frame.
    positions = range(-sprite_w + step, width, step)
    for i, pos in enumerate(positions):
        k = (i // 2) % len(frames)
        sprite = frames[k]
        x = width - sprite.width - pos if leftward else pos
        if fly:
            y = round((height - sprite.height) / 2 + math.sin(i / 2.5) * 2)
        else:
            y = height - sprite.height - lift[k] - (1 if bob and k % 2 else 0)
        frame = base.copy()
        frame.paste(sprite, (x, max(0, y)), sprite)
        frame = frame.convert("RGB")
        # A frame of only the picture (the figure's see-through edge) would
        # be merged by the GIF writer into its neighbour, held last frame
        # included: leave it out.
        if frame.tobytes() != plain:
            out_frames.append(frame)
    last = (end or base).convert("RGB")
    if out_frames and out_frames[-1].tobytes() == last.tobytes():
        out_frames.pop()
    out_frames.append(last)
    return save_gif(out_frames, [FRAME_MS] * (len(out_frames) - 1) + [HOLD_MS])


def still_of(data: bytes | None, width: int, height: int) -> Image.Image:
    """The first frame of a picture at the panel's size (black when there is none)."""
    if not data:
        return Image.new("RGB", (width, height))
    img = Image.open(io.BytesIO(data))
    img.seek(0)
    img = img.convert("RGB")
    if img.size != (width, height):
        img = img.resize((width, height))
    return img


# --- settings and schedule ----------------------------------------------------


def _parse_time(value: Any, name: str) -> time:
    try:
        hours, minutes = str(value).split(":")[:2]
        return time(int(hours), int(minutes))
    except (TypeError, ValueError) as err:
        raise ServiceValidationError(f"{name} must be a time like 07:30.") from err


def normalize_settings(raw: dict[str, Any]) -> dict[str, Any]:
    """Check the settings and fill in defaults; raises ServiceValidationError."""
    settings = {**DEFAULTS, **{k: v for k, v in raw.items() if k in DEFAULTS and v is not None}}
    settings["enabled"] = bool(settings["enabled"])
    settings["keep_background"] = bool(settings["keep_background"])
    settings["days"] = sorted({int(d) for d in settings["days"] if 0 <= int(d) <= 6})
    for key in ("start_time", "end_time"):
        settings[key] = _parse_time(settings[key], key).strftime("%H:%M")
    low = max(1.0, min(240.0, float(settings["min_minutes"])))
    high = max(1.0, min(240.0, float(settings["max_minutes"])))
    settings["min_minutes"], settings["max_minutes"] = min(low, high), max(low, high)
    settings["count"] = max(1, min(MAX_COUNT, int(settings["count"])))
    unknown = [a for a in settings["animals"] if a not in ANIMALS]
    if unknown:
        raise ServiceValidationError(
            f"Unknown animal {', '.join(unknown)}. Use: {', '.join(ANIMALS)}."
        )
    settings["animals"] = [a for a in ANIMALS if a in settings["animals"]]
    settings["drawings"] = [str(d) for d in settings["drawings"] if str(d)]
    settings["figures"] = [str(d) for d in settings["figures"] if str(d)]
    return settings


def in_window(settings: dict[str, Any], now: datetime) -> bool:
    """Whether walks may happen now: a chosen day, between start and end.

    An end before the start means the window runs past midnight; the part
    after midnight belongs to the day it started on.
    """
    start = _parse_time(settings["start_time"], "start_time")
    end = _parse_time(settings["end_time"], "end_time")
    current = now.time()
    if start <= end:
        return now.weekday() in settings["days"] and start <= current < end
    if current >= start:
        return now.weekday() in settings["days"]
    if current < end:
        return (now - timedelta(days=1)).weekday() in settings["days"]
    return False


class Walkers:
    """The walking animals of one panel."""

    def __init__(
        self,
        hass: HomeAssistant,
        key: str,
        *,
        send: Callable[[bytes, bytes], Awaitable[bool]],
        current_picture: Callable[[], bytes | None],
        size: Callable[[], tuple[int, int]],
        may_walk: Callable[[], bool],
        read_drawing: Callable[[str], Awaitable[bytes]],
        store: Any = None,
        now: Callable[[], datetime] | None = None,
        sleep: Callable[[float], Awaitable[Any]] = asyncio.sleep,
        rng: random.Random | None = None,
        read_figure: Callable[[str], Awaitable[dict[str, Any]]] | None = None,
    ) -> None:
        self.hass = hass
        self._read_figure = read_figure
        self.key = key
        self._send = send
        self._current_picture = current_picture
        self._size = size
        self._may_walk = may_walk
        self._read_drawing = read_drawing
        self._store = store if store is not None else Store(
            hass, STORAGE_VERSION, f"{DOMAIN}.walkers_{key}"
        )
        if now is None:
            from homeassistant.util import dt as dt_util

            now = dt_util.now
        self._now = now
        self._sleep = sleep
        self._rng = rng or random.Random()
        self.settings: dict[str, Any] = dict(DEFAULTS)
        self.last_walk: str | None = None
        self.next_walk: datetime | None = None
        self._task: asyncio.Task | None = None
        # Set by the schedule (schedule.py) when it decides when animals
        # walk: returns None while the schedule is off, else whether they
        # may walk now and how often (min_minutes, max_minutes, count).
        self.timing: Callable[[], dict[str, Any] | None] | None = None
        # Until when the last walk is still on the panel.
        self._busy_until: datetime | None = None

    async def async_load(self) -> None:
        stored = await self._store.async_load() or {}
        try:
            self.settings = normalize_settings(stored.get("settings", {}))
        except ServiceValidationError as err:
            _LOGGER.warning("Ignoring the stored animals of %s: %s", self.key, err)

    def as_dict(self) -> dict[str, Any]:
        return {
            **self.settings,
            "last_walk": self.last_walk,
            "next_walk": self.next_walk.isoformat() if self.next_walk else None,
        }

    async def async_configure(self, **settings: Any) -> None:
        self.settings = normalize_settings({**self.settings, **settings})
        await self._store.async_save({"settings": self.settings})
        self.start()

    # --- the loop -------------------------------------------------------------

    def start(self) -> None:
        """(Re)start waiting for the next walk."""
        self.stop()
        scheduled = self.timing is not None and self.timing() is not None
        if not self.settings["enabled"] and not scheduled:
            self.next_walk = None
            return
        create = getattr(self.hass, "async_create_background_task", None)
        coro = self._run()
        self._task = (
            create(coro, f"{DOMAIN} walkers {self.key}") if create
            else asyncio.get_running_loop().create_task(coro)
        )

    def stop(self) -> None:
        task, self._task = self._task, None
        if task is not None and not task.done():
            task.cancel()

    def _plan(self) -> dict[str, Any]:
        """Whether animals may walk now, and how often."""
        planned = self.timing() if self.timing is not None else None
        if planned is not None:
            return planned
        return {
            "active": in_window(self.settings, self._now()),
            "min_minutes": self.settings["min_minutes"],
            "max_minutes": self.settings["max_minutes"],
            "count": self.settings["count"],
        }

    def _gap(self, plan: dict[str, Any]) -> float:
        """Seconds until the next walk: one stretch shared by `count` walks."""
        minutes = self._rng.uniform(plan["min_minutes"], plan["max_minutes"])
        gap = minutes * 60 / max(1, int(plan.get("count") or 1))
        if not plan["active"]:
            # Not now: look again soon, so the start of a window is not missed.
            gap = min(gap, 60.0)
        if self._busy_until is not None:
            gap = max(gap, (self._busy_until - self._now()).total_seconds() + MIN_PAUSE)
        return max(1.0, gap)

    async def _run(self) -> None:
        while True:
            seconds = self._gap(self._plan())
            self.next_walk = self._now() + timedelta(seconds=seconds)
            await self._sleep(seconds)
            if not self._plan()["active"]:
                continue
            try:
                await self.walk()
            except asyncio.CancelledError:
                raise
            except Exception:  # noqa: BLE001 - try again next time
                _LOGGER.exception("Animals %s: the walk failed", self.key)

    # --- one walk -------------------------------------------------------------

    def choices(self) -> list[str]:
        return [
            *self.settings["animals"],
            *(f"drawing:{d}" for d in self.settings["drawings"]),
            *(f"figure:{d}" for d in self.settings["figures"]),
        ]

    async def walk(self, who: str | None = None, *, check: bool = True) -> bool:
        """Let `who` (an animal, or "drawing:<name>"; random if None) walk across.

        False when it was skipped: nothing to choose from, the panel off or
        busy, or no picture to walk over.
        """
        if check and not self._may_walk():
            return False
        options = self.choices()
        if who == RANDOM:
            who = None
        if who is None:
            if not options:
                return False
            who = self._rng.choice(options)
        base_bytes = self._current_picture()
        if base_bytes is None:
            _LOGGER.debug("Animals %s: no picture to walk over", self.key)
            return False
        width, height = self._size()
        leftward = self._rng.random() < 0.5
        keep = self.settings["keep_background"]
        if who.startswith("drawing:"):
            png = await self._read_drawing(who.split(":", 1)[1])
            gif = await self.hass.async_add_executor_job(
                _drawing_walk, png, base_bytes, width, height, leftward, keep
            )
        elif who.startswith("figure:"):
            figure = await self._read_figure(who.split(":", 1)[1])
            gif = await self.hass.async_add_executor_job(
                _figure_walk, figure, base_bytes, width, height, leftward, keep
            )
        else:
            if who not in ANIMALS:
                raise ServiceValidationError(f"Unknown animal {who}. Use: {', '.join(ANIMALS)}.")
            gif = await self.hass.async_add_executor_job(
                _animal_walk, who, base_bytes, width, height, leftward, keep
            )
        if gif is None:
            return False
        sent = await self._send(gif, base_bytes)
        if sent:
            self.last_walk = who
            # The panel plays it from now: wait for it before the next one.
            crossing = (width + 32) / STEP * FRAME_MS / 1000
            self._busy_until = self._now() + timedelta(seconds=crossing)
        return sent


def _backdrop(base: bytes, width: int, height: int, keep: bool) -> tuple[Image.Image, Image.Image]:
    """(what the animal walks over, what stays afterwards)."""
    picture = still_of(base, width, height)
    return (picture if keep else Image.new("RGB", (width, height))), picture


def _animal_walk(
    name: str, base: bytes, width: int, height: int, leftward: bool, keep: bool = False,
) -> bytes:
    spec = ANIMALS[name]
    walk_over, end = _backdrop(base, width, height, keep)
    return build_walk_gif(
        walk_over, animal_frames(name),
        lift=spec.get("lift"), fly=bool(spec.get("fly")), leftward=leftward, end=end,
    )


def _drawing_walk(
    png: bytes, base: bytes, width: int, height: int, leftward: bool, keep: bool = False,
) -> bytes | None:
    figure = drawing_figure(png, height)
    if figure is None:
        return None
    walk_over, end = _backdrop(base, width, height, keep)
    return build_walk_gif(walk_over, [figure, figure], bob=True, leftward=leftward, end=end)


def figure_frames(pngs: list[bytes], max_height: int) -> list[Image.Image] | None:
    """The shapes of a figure, cut to one box so they line up (black is see-through)."""
    images = [Image.open(io.BytesIO(p)).convert("RGB") for p in pngs]
    width = max(i.width for i in images)
    height = max(i.height for i in images)
    images = [_padded(i, width, height) for i in images]
    masks = [i.convert("L").point(lambda v: 255 if v > 12 else 0) for i in images]
    boxes = [m.getbbox() for m in masks if m.getbbox() is not None]
    if not boxes:
        return None
    box = (min(b[0] for b in boxes), min(b[1] for b in boxes),
           max(b[2] for b in boxes), max(b[3] for b in boxes))
    frames = []
    for img, mask in zip(images, masks):
        frame = img.crop(box).convert("RGBA")
        frame.putalpha(mask.crop(box))
        if frame.height > max_height:
            scale = max_height / frame.height
            frame = frame.resize((max(1, round(frame.width * scale)), max_height), Image.NEAREST)
        frames.append(frame)
    return frames


def _padded(img: Image.Image, width: int, height: int) -> Image.Image:
    if img.size == (width, height):
        return img
    out = Image.new("RGB", (width, height))
    out.paste(img, (0, 0))
    return out


def _figure_walk(
    figure: dict[str, Any], base: bytes, width: int, height: int, leftward: bool, keep: bool = False,
) -> bytes | None:
    import base64

    motion = figure.get("motion", "walk")
    hop = int(figure.get("height", 0))
    frames = figure_frames(
        [base64.b64decode(f) for f in figure["frames"]],
        height - (hop if motion == "hop" else 0),
    )
    if frames is None:
        return None
    walk_over, end = _backdrop(base, width, height, keep)
    return build_walk_gif(
        walk_over, frames,
        lift=[0, hop] if motion == "hop" else None,
        fly=motion == "fly",
        step=STEP * 2 if motion == "run" else STEP,
        leftward=leftward, end=end,
    )


# --- set-up -------------------------------------------------------------------


async def async_setup_walkers(
    hass: HomeAssistant, entry: Any, address: str, api: Any
) -> Walkers:
    """Create the walking animals of a panel."""
    from homeassistant.helpers.start import async_at_started

    from .common import get_entity_id_by_unique_id
    from .drawings import read_drawing
    from .preview import KIND_IMAGE
    from .wakelight import WAKE_LIGHTS_KEY

    def current_picture() -> bytes | None:
        preview = api.preview
        return preview.image if preview.kind == KIND_IMAGE and preview.image else None

    def size() -> tuple[int, int]:
        info = getattr(api, "_device_info", None) or {}
        try:
            return int(info.get("width") or 64), int(info.get("height") or 16)
        except (TypeError, ValueError):
            return 64, 16

    def may_walk() -> bool:
        power = get_entity_id_by_unique_id(hass, address, "power", "switch")
        state = hass.states.get(power) if power else None
        if state is not None and state.state == "off":
            return False
        if not getattr(api, "is_connected", True):
            return False
        wake = hass.data.get(WAKE_LIGHTS_KEY, {}).get(entry.entry_id)
        if wake is not None and wake.phase != "off" and wake.progress < 1:
            return False  # the colour is still filling in
        return True

    async def send(gif: bytes, still: bytes) -> bool:
        return await api.send_image_bytes(
            gif, ".gif", label="walking animal", shown_as=still, as_is=True
        )

    async def drawing(name: str) -> bytes:
        return await hass.async_add_executor_job(read_drawing, hass, name)

    async def figure(name: str) -> dict[str, Any]:
        from .figures import read_figure

        return await hass.async_add_executor_job(read_figure, hass, name)

    walkers = Walkers(
        hass, address, send=send, current_picture=current_picture, size=size,
        may_walk=may_walk, read_drawing=drawing, read_figure=figure,
    )
    await walkers.async_load()
    entry.async_on_unload(walkers.stop)
    hass.data.setdefault(WALKERS_KEY, {})[entry.entry_id] = walkers

    async def _start(_hass: HomeAssistant) -> None:
        walkers.start()

    entry.async_on_unload(async_at_started(hass, _start))
    return walkers


def get_walkers(hass: HomeAssistant, entry_id: str) -> Walkers:
    walkers = hass.data.get(WALKERS_KEY, {}).get(entry_id)
    if walkers is None:
        raise ServiceValidationError(
            "Walking animals are for a single panel, not a group (or it is still being set up)."
        )
    return walkers
