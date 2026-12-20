<div align="center">
  <img src="assets/banner.svg" alt="BLE LED Pixel Display banner: a Home Assistant integration for Bluetooth LE LED pixel matrix panels, beside two 64 by 16 pixel panels rendering PV 2400W in green and H100M 57 in red" width="100%">

  # BLE LED Pixel Display — Bluetooth LE Pixel Matrix Panels for Home Assistant

  **Put live Home Assistant data on a cheap Bluetooth LED panel — text, images, animated GIFs, Material Design Icons and composed layouts.**
  A custom integration for LED pixel matrix displays that speak the iPIXEL Color protocol, sold as **BGLight** and as the **B.K. Light LED Pixel Board** at Action. Fully local over Bluetooth LE — no cloud, no vendor app, no account.

  [![Fork version](https://img.shields.io/github/v/tag/jeroen-zzx/ha-ble-led-pixel-display?style=for-the-badge&color=7C7CF5&label=fork)](https://github.com/jeroen-zzx/ha-ble-led-pixel-display/tags)
  [![Upstream](https://img.shields.io/github/v/release/sphings79/ha-ble-led-pixel-display?style=for-the-badge&color=555555&label=upstream)](https://github.com/sphings79/ha-ble-led-pixel-display)
  [![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2024.1%2B-41BDF5?style=for-the-badge)](https://www.home-assistant.io)
  [![License](https://img.shields.io/badge/License-GPL--3.0-3ddc97?style=for-the-badge)](LICENSE)

  **English** · [Deutsch](README.de.md) <sub>(the German page describes the original, without this fork's additions)</sub>
</div>

> [!NOTE]
> **This is a fork** of [sphings79/ha-ble-led-pixel-display](https://github.com/sphings79/ha-ble-led-pixel-display).
> It adds panel groups, photos as pixel art, a drawing card, a carousel with notifications,
> transitions and colour themes, a photo album, a wake light and an **LED Panels** page in the
> sidebar to manage it all — see [What this fork adds](#what-this-fork-adds). Everything of the
> original still works the same; the additions are offered back as pull requests.
> To install this fork, see [Installing this fork](#installing-this-fork).

<div align="center">
  <img src="assets/panels.gif" alt="Animation: a 64x16 BLE LED pixel panel cycling through H 99M 62, PV 2400W, SoC 78% and B 1557W, beside a 32x32 panel showing a heart, a sun, a battery and a lightning bolt" width="100%">

  <sub>Left: live text on a 64×16 panel. Right: images on a 32×32 panel — both driven from Home Assistant.</sub>
</div>

## Table of contents

- [What this fork adds](#what-this-fork-adds)
- [What this integration does](#what-this-integration-does)
- [Supported devices](#supported-devices)
- [The bundled picture gallery](#the-bundled-picture-gallery)
- [Actions](#actions)
- [Installation](#installation)
  - [Installing this fork](#installing-this-fork)
- [Entities you get](#entities-you-get)
- [Display modes](#display-modes)
- [Panel groups: mirror, side by side or stacked](#panel-groups-mirror-side-by-side-or-stacked)
- [Photos as pixel art](#photos-as-pixel-art)
- [The LED Panels page](#the-led-panels-page)
  - [Wake light: red until it is time to get up](#wake-light-red-until-it-is-time-to-get-up)
- [Pixel editor card: draw and send](#pixel-editor-card-draw-and-send)
- [Carousel and notifications](#carousel-and-notifications)
- [Avoiding flicker: how updates actually work](#avoiding-flicker-how-updates-actually-work)
- [Examples](#examples)
- [Fonts](#fonts)
- [History: why this integration is a fork](#history-why-this-integration-is-a-fork)
- [Troubleshooting](#troubleshooting)
- [FAQ](#faq)
- [Further documentation](#further-documentation)
- [More Home Assistant projects](#more-home-assistant-projects)
- [Contributing](#contributing)
- [Disclaimer](#disclaimer)
- [License](#license)

## What this fork adds

Built for two 64×16 panels (Action / B.K. Light) driven as one, and tested in a real Home
Assistant. In short:

| | What | Where to read more |
|---|---|---|
| 🧩 | **Panel groups**: several panels as one display — mirrored, side by side (128×16), stacked (64×32) or as a 2×2 grid; resync button when they drift apart | [Panel groups](#panel-groups-mirror-side-by-side-or-stacked) |
| 🖼️ | **Photos as pixel art**: a photo converted to the panel's size, with a frame to drag and zoom to the part you want | [Photos as pixel art](#photos-as-pixel-art) |
| ✏️ | **Pixel editor card**: draw pixel by pixel on your phone, save drawings, send them | [Pixel editor card](#pixel-editor-card-draw-and-send) |
| 🎠 | **Carousel and notifications**: screens that take turns (sensor values, energy, weather, calendar, clock, text, drawings, photos), each optionally *only when* a condition holds; notifications with a priority that interrupt | [Carousel and notifications](#carousel-and-notifications) |
| ✨ | **Transitions and colour themes**: flip clock, pixel by pixel, raining in, push aside, slide up, loading bar, circle or fade between screens, played by the panel itself; seven colour themes or your own four colours | [Transitions and colour themes](#carousel-and-notifications) |
| 📷 | **Photo album**: pick photos on your phone, frame and save them, and the album shows the next one each time — between your other screens | [The LED Panels page](#the-led-panels-page) |
| ⏰ | **Wake light** for a child's room: red until it is time to get up, then green, coming on slowly in a chosen way (loading bar, circle, sunrise, sparkle...) and dimmer than the panel's lowest brightness | [Wake light](#wake-light-red-until-it-is-time-to-get-up) |
| 🌅 | **Brightness that builds up**: from a start time over a number of minutes, or the other way round as a night light that slowly goes out | [Wake light](#wake-light-red-until-it-is-time-to-get-up) |
| 🐸 | **Animals walking across**: now and then a rabbit, frog, bee, duck, horse, pig, dog, cat, monkey, your own drawing or your own two-shape figure (walking, running, jumping or flying) walks across the panel, as often as you like | [Animals walking across](#animals-walking-across) |
| 🗓️ | **Week schedule**: per day when the panel stays dark (do not disturb), when the carousel runs, when animals walk and how often, and how bright it is; the wake light goes first | [Week schedule](#week-schedule) |
| 🗂️ | **LED Panels page** in the sidebar: every panel and group as a card, with a page per display for power, brightness, text, layout and rotation, carousel, style, wake light and notifications | [The LED Panels page](#the-led-panels-page) |

New actions: `send_image_data`, `send_photo`, `show_drawing`,
`set_carousel`, `carousel_add_screen`, `carousel_remove_screen`, `carousel_next`,
`show_notification`, `dismiss_notification`, `set_wake_light`, `set_walkers`,
`show_walker` and `set_schedule`. The full list of changes
is in the [changelog](CHANGELOG.md) under *Unreleased*.

## What this integration does

These panels are sold as toys — you set a message with a phone app over Bluetooth and that is it. This integration makes them a proper Home Assistant output device: a `text` entity you can write to from any automation, plus actions for images, GIFs, icons and multi-element layouts.

Typical uses:

- **Energy dashboard on the wall** — current PV production, battery state of charge, house consumption, time until the battery is full
- **Status ticker** — who is home, next calendar entry, whether the garage door is open
- **Alerts** — a red panel when a window is open while the heating runs, or when the washing machine finishes
- **Ambient info** — weather icon plus temperature, composed as a single layout

Everything runs locally over Bluetooth LE. Home Assistant's Bluetooth proxies are supported, so the panel does not have to be near the Home Assistant host.

## Supported devices

Any panel that advertises as `LED_BLE_*` with service UUID `0000fa01-0000-1000-8000-00805f9b34fb` and speaks the iPIXEL Color protocol. Known brands:

| Brand | Notes |
| --- | --- |
| **B.K. Light** | Sold at Action. Packaging reads "LED pixel board" (article **ACT1026**, 13×13 cm, 32×32) and "LED fun screen" (article **ACT1025**, 37×9 cm, 64×16); shop listings are localised, e.g. "Led-pixelbord" (article **3217439**) and "Led-pixel scherm" (article **3217438**) in the Netherlands. Product id `000702`. |
| **HYPERLITE** | Product ids `002501`–`002509`, `002513`, `002514`. Sold on Amazon as programmable scrolling signs. |
| **EZYEVY** | Product ids `002510`–`002512`. Sold on Amazon, including a 76×11 inch shop sign. |
| **VAETTLO** | Product id `003401`. Sold on Amazon (US) as a 32×32 LED pixel art display, driven by the iPixel Color app (device type 129). Reported in issue #14. |
| **BGLight** | Same protocol |
| Generic "iPixel Color" panels | Whatever the vendor app is called iPixel Color |

Brands whose listings state the panel is driven by the iPixel Color app, but
whose product id nobody has reported yet:

| Brand | Seen as |
| --- | --- |
| **Fockety** | 32×32, 5×5 inch, "for iPixel Color APP" (Amazon `B0DQJWBCPV`) |
| **CHICIRIS** | Model `CHICIRISy9830bntme`, flexible IP65 panel, 1280 RGB LEDs at 20×64, 34.8 × 10.16 cm (Amazon `B0DNFPDCKP`) |
| **LUXONIC** | 32×32 car and shop sign (Amazon `B0BCYBRP84`) |
| **Monster** (Jem Accessories) | 32×32, 6×6 inch car panel, model `MAM7-1001-ICM` (Amazon `B0DC7KY83V`, also Walmart and Home Depot). Ships under its own app name, *Monster Pixel Light* — a rebranded build of iPixel Color. Both APKs declare the same BLE UUID set (`0000fa02`, `0000fee8`, `0000fee9`, `0000ae00`–`0000ae02`, `00002902`) and share 103k string-table entries, so the app speaks this protocol. Its panel has not been confirmed on hardware. |

These are listed separately on purpose. For B.K. Light the id came from actual
hardware, for HYPERLITE and EZYEVY from the vendor's own configuration; for
Fockety, CHICIRIS and LUXONIC only from a seller's description, and for Monster
from the vendor's app rather than the panel. None of them has been confirmed on
real hardware, and a rebranded app does not prove the advertised name matches
`LED_BLE_*`. If you own one, the [reporting
flow](#your-panel-is-not-listed) turns that into a confirmed entry.

Panel resolution is read from the device itself; 64×16 is the usual size. Sizes seen in the wild so far are 32×32, 64×16, 64×20 and 96×16. If your panel reports the wrong dimensions, see [Troubleshooting](#troubleshooting).

All of these are the same hardware from one manufacturer — **Shenzhen Heaton Technology Co., Ltd.**, who also publish the iPixel Color app itself. The panels are white-label goods, so the brand on the box says nothing about the electronics inside and a new one can appear with any reseller. That is why no complete brand list exists anywhere, and why the table above grows through reports rather than from a vendor document.

How far that goes is visible in the electronics: every panel examined so far runs the same **JieLi AC6951C** microcontroller with a ZBIT SPI flash, regardless of the name on the box.

### Your panel is not listed?

It will still work. Geometry comes from the **device type**, not from the brand, so an unrecognised panel behaves exactly like a known one — only the manufacturer field in the device registry stays empty.

Two diagnostic sensors tell you what to report:

| Sensor | What it says |
| --- | --- |
| **Product ID** | The identifier the panel advertises, e.g. `000702` |
| **Device Type** | Decides the resolution |

You do not have to look them up, though. An unrecognised panel raises a notice under **Settings → System → Repairs**, and its **Learn more** button opens a bug report with the technical values already filled in — product id, device type, reported size, firmware and integration version. All that is left for you is the brand, the model, and ideally a photo of the type label on the back. A photo of the packaging is welcome but optional.

Once the id is added to the table, the notice disappears by itself.

**New models do not have to wait for a release.** Besides the table built into each release, the integration fetches [`brands.json`](data/brands.json) from this repository once a day and uses it for panels the built-in table does not know. The built-in table always wins; the file only adds to it. The last good copy is kept in `.storage`, so a missing connection or a broken file changes nothing. This is the only request the integration makes on its own, to `raw.githubusercontent.com`, and it carries no data about your panel or your setup. To turn it off, untick **Look up brand names for new panels online** in the panel's options.

The brand table has two sources of differing quality: the `0025` range comes from the vendor's own configuration, while `000702` was identified from actual hardware. Everything else is genuinely unknown rather than deliberately omitted.

## The bundled picture gallery

The integration ships **159 pictures**, drawn for a 32×32 panel, 24 of them animated. Nothing to download, no file paths, no `/config/www/`: pick one and it goes to the panel.

The quickest way is the **Gallery** select entity on the device page — choose a picture and it appears. The same list is available to automations through the `show_gallery_image` action, which additionally accepts a slot to store the picture in.

| Category | What is in it |
| --- | --- |
| **Status** | Doors, windows, locks, motion, alarm, water leak, smoke, presence, lights, heating, cooling, appliances, garage, blinds, TV, air quality, letter and parcel delivered |
| **Energy** | Battery levels, charging, grid import and export, solar panel, plug, meter, high consumption |
| **Weather** | Sun, cloud, rain, snow, thunderstorm, fog, wind, moon, rainbow, hot, cold, humidity |
| **Occasion** | Alarm clock, timer, calendar, birthday, Christmas (tree, Santa, reindeer, candy cane, bauble, stocking), Easter (bunny, chick, basket, lamb), Halloween (pumpkin, ghost, bat, spider, witch hat, gravestone), Valentine's (two hearts, rose, Cupid's arrow, love letter, chocolates, kiss, ring, falling hearts), fireworks, bin day |
| **Notification** | Doorbell, incoming call, message, e-mail, warning, error, all-good, info, question, muted |
| **Decoration** | Smileys, animals, food, fire, music, heartbeat, rocket, invader, Pac-Man |
| **Symbol** | Arrows, Wi-Fi, Bluetooth, working spinner |
| **Sign** | Stop, no entry, give way, speed limit, crossing, no parking, roadworks, traffic light |
| **Office** | In a meeting, do not disturb, free, on air, headset, video call, muted microphone, desk |

```yaml
action: ble_led_pixel.show_gallery_image
target:
  entity_id: text.arbeitszimmer_display
data:
  motif: washing-machine
```

Pictures shown often are worth storing on the panel itself. A stored picture is recalled with seven bytes instead of a whole frame buffer — on a 32×32 panel that is 7 bytes rather than 12288. The panel holds **ten** writable slots:

```yaml
action: ble_led_pixel.preload_gallery
target:
  entity_id: text.arbeitszimmer_display
data:
  motifs:
    - washing-machine
    - door-open
    - rain
```

Afterwards `show_slot` with slot 1, 2 or 3 brings them straight back.

`send_text` takes a `save_slot` too, and the device page has a **Slot** number with **Save Slot**, **Show Slot** and **Clear Slot** buttons that act on the chosen slot. `delete_all_slots` erases everything stored on the panel and cannot be undone.

`show_slot` first switches the panel back to its stored content (DIY mode off), waits a second, then selects the slot. This was worked out on a 64×20 panel (product 000105, see `docs/protocol.md`, A.8); other models are untested. Switching from one stored slot to another can take about 5 seconds to appear.

`show_slot` also takes a list of slots. The panel then plays them in turn by itself, each picture once round, and loops, with nothing more sent from Home Assistant. This is the play list the vendor app sends after storing several pictures, and it keeps going while Home Assistant stays connected (tested on a 32×32 panel):

```yaml
action: ble_led_pixel.show_slot
target:
  entity_id: text.my_panel_display
data:
  slot: [1, 2, 3, 4, 5]
```

**Why 32×32.** Pixel art does not scale like vector art — a motif that reads at 32×32 turns to mush at 16 and goes blocky at 64. The supported panels come in thirty geometries, so no single bundled set fits them all. `show_gallery_image` therefore defaults to `fit`, which scales the whole picture down and pads with black, rather than cropping a narrow slice out of the middle on a wide panel.

Every picture is generated by `tools/build_gallery.py` from rectangles, lines, circles and polygons; the few that carry a word use a 3×5 face defined pixel by pixel rather than an imported font file. Nothing is traced and no third-party image set is used, so the whole gallery carries this repository's licence. To change one, edit its drawing function and re-run the script; it rewrites the pictures, `index.json` and the action's dropdown together.

## Actions

<img src="assets/actions.svg" alt="The five actions the integration provides: send_text for device-rendered scrolling text, send_image_file for images and animated GIFs, send_mdi_icon for Material Design Icons, send_layout to combine up to four icons an image and four text areas, and send_test_pattern to verify panel size and colour order" width="100%">

All actions target the panel's `text` entity and are callable from automations, scripts, and Developer Tools → Actions.

### Actions only some panels have

Four more actions drive features built into the panel's own firmware. Not every
model has them — the vendor app decides what to offer from the panel's LED type
and product id, and this integration follows the same table.

| Action | What it does |
| --- | --- |
| `show_preset` | Show one of 20 animations stored in the firmware. Six bytes on the wire, no image transfer. Which animations depends on the model: some ship road signs, others moods. |
| `set_scoreboard` | Two scores, 0–65535 each. |
| `set_countdown` | Start or stop a countdown the panel runs itself. |
| `set_stopwatch` | Start or stop a stopwatch the panel runs itself. |

The **Supported features** diagnostic sensor lists what your panel accepts.
Calling an action the panel does not support fails with an explanatory message
rather than doing nothing, because these panels acknowledge unknown commands
without complaint — a silent no-op would be indistinguishable from success.

If your panel does have one of these and the sensor says otherwise, turn on
*Offer presets, scoreboard, countdown and stopwatch anyway* in the integration
options and [open an issue](https://github.com/sphings79/ha-ble-led-pixel-display/issues)
with the Product ID sensor's value, so the table can be corrected.

Neither the elapsed stopwatch time nor the remaining countdown can be read
back — the protocol has no command for it.

### Password-protected panels

A panel can be locked with a password from the vendor app. A locked panel still
connects and still shows up normally — it just discards everything sent to it,
without an error. The **Password protection** diagnostic sensor tells you
whether that is what you are looking at.

Put the password into the integration options and it is sent after every
connect, because the panel forgets it as soon as the link drops. Most models
use six digits; two known models use four, and the integration picks the right
length from the product id.

Setting and removing a password is possible too, through the
`set_password` action (administrators only). It is an action rather than a switch on purpose: a
locked panel connects normally and then silently discards everything, and the
way back without the password is a power-cycle reset at the panel itself. The
action stores the password in the options as part of the same step, so the
integration keeps working — but write it down somewhere else as well.

To remove a password, call the same action with the current password and
*Enabled* off.

Forgot it? [docs/password_reset.md](docs/password_reset.md) describes the
power-cycle reset.

### Firmware versions and clock faces

The **MCU Version** and **WiFi Version** sensors now carry real numbers. The
device-info response contains no version at all — they come from a second read
(opcode `0x8005`) that no traffic-derived implementation had, because nothing
visible happens when you send it. An **MCU build** sensor reports the same
number in the integer form the vendor's firmware lookup uses (`4.06` → `406`),
which is the value worth quoting in a bug report about firmware behaviour.

The clock style selector now offers as many faces as the panel actually has.
That is eight on most panels, nine on a 32×32, ten on a 32×16 and six on a
144×16. The vendor app presents these as preview images and gives them no
names, so they stay numbered here.

### Choosing the text effect

The panel animates text six ways. Pick one with the **Text Effect** entity —
Fixed, Scroll left, Scroll right, Blinking, Breathing or Snowflake — and
it applies the next time the display refreshes.

**Scroll up** and **Scroll down** (codes 3 and 4) are offered on 32×32 panels.
On other panels they are off unless you turn on *Offer scroll up and scroll
down text effects* in the integration options. `pypixelcolor` warns that they
can put some devices into a boot loop outside 32×32, but they work on at least
the 64×20 panel. Turn the option on at your own risk, and turn it off again if
your panel misbehaves.

In `text` mode the **Text Size** select sets the character height. The panel
draws that mode itself in whole 16px rows, so only 16, 32, 48 and 64 differ, and
only the sizes that fit the panel are offered. **Font Size** is for `textimage`
mode; on the first start after upgrading, Text Size is taken from it so text
looks the same as before.

### Orientation

The **Orientation** select turns everything the panel shows, its own clock faces
and effects included, so a panel can hang the other way round. Square panels
offer 0, 90, 180 and 270 degrees; any other shape only 0 and 180 (the vendor app
hides 90 and 270 there too, and on a 64x16 panel every value but 0 turned it
upside down). On the one square panel it was tried on, the picture turned
counter-clockwise with rising values. Nothing is sent until you choose a
rotation, so a panel turned in the vendor app is left alone; the last choice is
sent again after a restart.

### Text gradients

**Text Gradient** paints the text with one of eight colour ramps the panel
renders itself, or leaves it in the colour set by the text colour light.

The vendor app numbers these and nothing more — `GRADIENT_COLOR_01` to `_08` —
so the labels here are ours, describing the actual ramps read out of the app:
Spectrum, Navy to blush, Cyan to gold, Blue to cyan, Spectrum vivid, Colour
wheel, Warm wheel and Warm wheel wide. The gradient number stays in the label
so nothing rests on our choice of adjectives.

### Font size and line spacing, per mode

These two behave differently depending on the display mode, which is not
obvious from the entities themselves.

| | Mode `textimage` | Mode `text` |
| --- | --- | --- |
| **Font Size** | `0` means auto-fit; any value in 0.5 steps is honoured | Whole 16px rows only — the value is capped at the panel height, raised to at least 16, then rounded down to a multiple of 16. On a 32px panel that leaves 16 and 32. `0` becomes 16, so there is no auto-fit. |
| **Line Spacing** | Honoured, 0–20px | **No effect.** |

The reason is where the text is drawn. In `textimage` mode this integration
renders the text into a picture and sends pixels, so it controls the layout.
In `text` mode the panel receives a bitmask plus properties and lays the text
out in firmware, which offers no field for line spacing and works in whole
16px rows.

Both settings stay visible in `text` mode rather than being greyed out, and
the log says when a value cannot be used as given — once per change, not on
every refresh.

> **Not every panel broadcasts a product id.** Some advertise their name and
> nothing else — a 64×16 panel sold as B.K. Light does exactly that, while the
> 32×32 from the same brand reports `000702`. Where there is nothing to read,
> the Product ID and Brand sensors say `not advertised` rather than going
> unavailable, and the panel works normally: its resolution comes from the
> device type, not the brand.

### Event when a panel connects

Whenever the link to a panel comes up (also at start-up), Home Assistant fires the event `ble_led_pixel_connected` with the panel's Bluetooth address in `address`. Use it to send a frame the moment a panel is back instead of polling:

```yaml
triggers:
  - trigger: event
    event_type: ble_led_pixel_connected
    event_data:
      address: "AA:BB:CC:DD:EE:FF"
```

### Dashboard card: see what the panel shows

Every panel gets a **Preview** image entity, and the integration brings the matching card with it: nothing to install and no resource to add. Add a card, search for **BLE LED Pixel Display**, and pick the panel's Preview entity. The content is drawn as LEDs; the shape, pixel size, gap and frame are options in the card editor.

```yaml
type: custom:ble-led-pixel-card
entity: image.living_room_panel_preview
shape: round
frame_width: 6
```

The options are `shape` (`round` or `square`), `pixel_size` (0 fits the card), `gap` between the LEDs, `frame_width` (the dark frame around the panel in px, 0 for none) and `name` (a title above the panel).

It shows what Home Assistant last sent to the panel successfully, including what your automations send. Limits:

- A change made with the vendor app or a remote is not shown: the panel does not report its content.
- The clock, stored slots, presets, scoreboard, countdown and stopwatch are drawn by the panel itself, so the card shows a label instead of a picture.
- A panel that is offline is marked and dimmed.
- Text effects are animated: scroll left, right, up and down, blinking and breathing. The panel's firmware does the real animation and does not document it, so the card imitates it: scroll speed, the blink rate (2 per second) and the breathing rhythm (3 seconds) are estimates, and snowflake stays a still picture. The rainbow setting is not shown.
- In text mode the panel lays the text out itself, so the preview is close, not identical: characters sit in half- or full-width cells as the panel receives them, but the exact position of a short text may differ.
- A GIF (an animated layout or image file) shows its first frame only.

## Installation

### Installing this fork

The fork uses the same domain (`ble_led_pixel`) as the original, so it **replaces** it: your
panels, entities and automations stay as they are.

**By hand (simplest):**

1. Download the code of this fork: **Code → Download ZIP** on the `fork-main` branch, or the
   zip of a [tag](https://github.com/jeroen-zzx/ha-ble-led-pixel-display/tags) such as
   `v2.6.0-fork.13`.
2. Replace the folder `custom_components/ble_led_pixel` in your Home Assistant configuration
   with the one from the zip.
3. Restart Home Assistant.
4. Reload the browser page with **Ctrl+F5** (or close and reopen the app), so the LED Panels page
   and the cards load the new version. A tab that was already open keeps running the old one.

**Through the Marketplace or HACS:** add `https://github.com/jeroen-zzx/ha-ble-led-pixel-display`
as a *custom repository* of type *Integration*, then install **BLE LED Pixel Display (jeroen-zzx
fork)** from it, and restart Home Assistant. It replaces the original: do not install that one
from the catalog as well. Updates then show up in the Marketplace like any other. As long as the
fork has no GitHub releases, the Marketplace follows the `fork-main` branch and shows a commit id
as the version; with releases it offers those.

The sections below install the **original** integration, without this fork's additions.

### Marketplace (Home Assistant 2026.11 and newer)

Home Assistant 2026.11 replaces HACS with the built-in **Marketplace**, and BLE LED Pixel Display is in its default catalog: open **Settings → Marketplace**, search for **BLE LED Pixel Display** and install it.

You can also use this button:

[![Open your Home Assistant instance and open this repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=sphings79&repository=ha-ble-led-pixel-display&category=integration)

Restart Home Assistant if a repair asks you to.

### HACS (Home Assistant 2026.10 and older)

BLE LED Pixel Display is in HACS' default list: open HACS in Home Assistant, search for **BLE LED Pixel Display** and install it.

You can also use this button:

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=sphings79&repository=ha-ble-led-pixel-display&category=integration)

Restart Home Assistant after installing.

### Manual

1. Copy `custom_components/ble_led_pixel` into your Home Assistant `custom_components` directory
2. Restart Home Assistant

### Adding the panel

Power the panel on and make sure no phone is connected to it — a panel that is already connected to the vendor app will not advertise, and Home Assistant cannot find it.

Home Assistant usually discovers it by itself and offers it under **Settings → Devices & Services**. Otherwise add it manually: **Add Integration → BLE LED Pixel Display**, then pick your panel from the list. Devices whose name starts with `LED_BLE_` are marked with a star. Manual entry of a MAC address is available as a fallback.

## Entities you get

| Entity | Domain | What it does |
| --- | --- | --- |
| **Display** | `text` | The text shown on the panel. Write to it from any automation. |
| **Text Color** | `light` | Foreground colour as RGB |
| **Background Color** | `light` | Background colour as RGB |
| **Brightness** | `number` | 1–100 |
| **Mode** | `select` | `textimage`, `text` or `clock` — see [Display modes](#display-modes) |
| **Font** | `select` | TTF/OTF fonts, see [Fonts](#fonts) |
| **Font Size**, **Line Spacing** | `number` | Layout in `textimage` mode |
| **Text Animation**, **Text Speed**, **Text Rainbow** | `number` | Scrolling and effects in `text` mode |
| **Clock Style** | `select` | 9 clock faces |
| **Clock 24h**, **Clock Show Date** | `switch` | Clock options |
| **Antialiasing** | `switch` | Smoothing in `textimage` mode |
| **Auto Update** | `switch` | **Read [Avoiding flicker](#avoiding-flicker-how-updates-actually-work) before touching this** |
| **Update Display** | `button` | Renders the stored state to the panel |
| **Sync Time** | `button` | Sets the device clock |
| **Preview** | `image` | What the panel shows, for the [dashboard card](#dashboard-card-see-what-the-panel-shows) |
| Device Type, Display Width, Display Height, MCU/WiFi Version | `sensor` | Diagnostics |

## Display modes

| Mode | Rendering | Good for |
| --- | --- | --- |
| **`text`** | The device renders the text itself | Scrolling tickers, lowest Bluetooth traffic, smoothest animation |
| **`textimage`** | Home Assistant renders text to an image with Pillow, then sends the image | Custom TTF fonts, precise sizing, antialiasing, multiline with `\n` |
| **`clock`** | Device-side clock | A clock, with 9 styles |

### Colouring single words

In `text` mode and in the `send_text` action, the panel can paint individual characters. Wrap them in a hex tag and close it with `[/]`:

```yaml
action: ble_led_pixel.send_text
target:
  entity_id: text.arbeitszimmer_display
data:
  text: "[#ff0000]ALARM[/] Kitchen"
  color: [255, 255, 255]
```

`ALARM` comes out red, ` Kitchen` in the Text Colour set alongside. Tags win wherever they apply; the colour parameter fills in everywhere else.

Several tags in one string work, and a tag left open runs to the end:

```yaml
text: "[#40d858]PV[/] 2400W [#ff3838]Grid[/] 180W"
text: "Battery [#ffbe00]17%"
```

Three rules worth knowing:

- **Six-digit hex only.** `[#f00]` is not recognised and reaches the panel as written.
- **`textimage` mode cannot do this.** It renders a whole line into one greyscale mask and tints it afterwards, so there is no per-character colour to give. Tags are stripped there rather than displayed as markup — the text still shows, just in one colour.
- **With a text gradient active**, the panel colours the text itself. How that interacts with per-character colours has not been tested on hardware.

## Panel groups: mirror, side by side or stacked

Several panels can be driven as one. Once two or more panels are set up,
**Add Integration → BLE LED Pixel Display** first asks whether to add a panel
or a **group**. A group picks two to four of the panels that are already set
up, and one of four modes:

| Mode | What the panels show |
| --- | --- |
| **Mirror** | All the same. Every action aimed at the group is handed to each panel, exactly as if it had been aimed at that panel. |
| **Side by side** | One wide canvas, left to right: two 64×16 panels make 128×16. |
| **Stacked** | One tall canvas, top to bottom: two 64×16 panels make 64×32. |
| **2×2 grid** | Four panels of one size, row by row: four 64×16 panels make 128×32. |

For the last three a second step asks which panel sits where (left to right,
top to bottom, or top left → top right → bottom left → bottom right). To swap
two panels, swap them there; to change it later use the group's
**Configure** button. A panel that hangs upside down is turned with its own
**Orientation** select, which works in every mode.

The group is a device of its own with a **Display** text entity, a power
switch, a brightness slider and a **Preview** for the dashboard card. Aim the
usual actions at the group's Display:

```yaml
action: ble_led_pixel.send_text
target:
  entity_id: text.living_room_wall_display   # the group
data:
  text: "Welcome home"
  animation: 1          # scroll left
  color: [0, 200, 255]
```

The panels stay ordinary panels: they keep their own entities and can still
be used on their own. The group's power and brightness switch the members'
own entities, so those stay in step.

**Side by side, stacked and grid, in detail.** Pictures, layouts and icons
are rendered once at the size of the whole group and cut into one piece per panel, which are sent
at the same time. The actions that work this way are `send_text`,
`send_layout`, `send_image_file`, `send_mdi_icon`, `show_gallery_image`,
`send_photo`, `send_image_data` and `show_drawing`, plus typing into the
group's Display. Text fills the canvas height, so on a stacked group it is
twice as tall. `show_slot`, `delete_slot` and
`delete_all_slots` go to every panel unchanged, so stored slices stay
together. Other actions (presets, scoreboard, timers, emoji, the test
pattern) cannot span and are refused with a message — switch the group to
mirror for those.

Text needs a note: the panel's firmware draws and scrolls text on its own
screen only, so a spanning group renders text itself (in the
`VCR_OSD_MONO` font unless the call names another bundled font) and sends
scrolling text as an animated GIF. Both halves come from the same frames,
but each panel starts its half when it has received it; the panels share no
clock, so the halves can run a fraction of a second apart. Rainbow modes are
drawn by the firmware and are not available across panels.

When the panels have drifted apart (or one missed a message), press the
group's **Resync** button (`button.<group>_resync`, also on the LED Panels
page): the group sends what it shows now to all its panels again, at the
same moment, so they start together.

All members must be set up, and their sizes must fit together: equally tall
side by side, equally wide when stacked, all the same in a grid. A member that is out of range
fails only its own slice (or, mirrored, its own copy); the others still update.

## Photos as pixel art

`send_photo` turns an ordinary photo into pixel art that reads on the panel,
instead of shrinking it into a smear:

1. It crops to the panel's shape around the **busiest part** of the photo
   (edges in any colour; flat sky or lawn does not count) — or the middle
   (`crop: center`), or keeps everything with black bars (`crop: fit`).
   `focus_x` / `focus_y` (0–1) pick the centre by hand, and `zoom` (1–8)
   takes a smaller part around it: 2 is half as wide and high.
2. It raises contrast and saturation, shrinks by averaging, and reduces the
   result to a few clear colours: picked from the photo (`palette: adaptive`,
   `colors` 2–64), sixteen bright LED colours (`vivid`) or `grayscale`.
3. Dark pixels below `black_point` are switched fully off, which is how LEDs
   show them anyway. Dithering is off by default; on LEDs it reads as noise.

The photo can come from a file, a URL, or Home Assistant's media — upload it
under **Media → Local media** and pick it with the media selector:

```yaml
action: ble_led_pixel.send_photo
target:
  entity_id: text.living_room_display
data:
  media:
    media_content_id: media-source://media_source/local/holiday.jpg
    media_content_type: image/jpeg
  colors: 12
```

Aimed at a side-by-side group, the photo is converted once for the whole
canvas. `send_image_data` shows a PNG or GIF passed inline as base64 — this
is what the pixel editor card sends.

## The LED Panels page

As soon as the first panel is set up, a page called **LED Panels** appears in
the sidebar, for every user of Home Assistant (changing a group's layout stays
for administrators). Nothing to configure; it lists every panel
and group the integration knows, including ones added later.

**Displays** shows a card per panel and group: live preview, on/off, what is
shown now, and quick buttons for power, the carousel and the next screen.
Under the preview a row of small labels says what the display does by itself:
*Carousel 4*, *Wake light 06:30*, *Ramp 07:00*, *Animals 07:30–19:30*, or
*Nothing planned* when it only shows what you send. A row of chips on top
counts panels, groups, running carousels and wake lights.

A card opens that display's own page. The preview and **What it does** (one
line per thing that is switched on, with times and what comes next; tap a
line to go there) stay on the left; the rest is in tabs. A green dot on a tab
means that part is switched on. Parts that are switched off show only their
switch: their settings appear once you switch them on.

- **Control**: power, brightness, text for the Display, the pixel editor, and
  notifications (send a test one with a priority, or clear all).
- **Carousel**: the screens, with an icon and what each shows. *Add screen*
  asks what the screen should show and gives a form for it, with entity
  pickers instead of YAML:

  | Screen | Shows |
  |---|---|
  | Sensor value | any entity with icon, label, unit and decimals |
  | Energy | the same, the picker offers power, energy and price sensors |
  | Weather | a weather icon for the condition and the temperature |
  | Calendar | the next appointment, scrolling; skipped when there is none |
  | Clock | the time, optionally with the date |
  | Text, Drawing | your own text (templates allowed), a saved drawing or photo |
  | Photo album | your own photos, a different one each time the screen comes up |
  | Photo | a photo as pixel art; drag the frame on it to choose the part |
  | Advanced | any carousel action with JSON data |

  Every screen except Advanced can be shown **only when** an entity is above
  or below a value, equals something, or is on or off: for example the power
  use only while `sensor.electricity_price` is above 0.35. The page writes an
  ordinary carousel screen (`send_layout` with templates, and a `show_if`)
  and keeps the form with it, so the screen opens in the same form again.
- **Photo album**: *Add photo* picks a photo on your phone or computer;
  drag the frame to the part you want, give it a name and *Save photo*. It
  is turned into pixel art at the display's size and saved with the
  drawings, so it can be used again (in another album, as a Drawing screen
  or from an automation with `show_drawing`). Tap saved photos to put them in
  the album; they come in the order you tap them. Between two other screens
  the album gives photo 1, info, photo 2, info, and so on.
- **Wake light**: the wake light and, as a card of its own, the brightness
  ramp (see below).
- **Animals** (panels): see below. The choice under *Walk now* stays after
  a walk; *Random* picks a new one every time.
- **Schedule**: see [Week schedule](#week-schedule).
- **Draw**: the pixel editor (see [Pixel editor card](#pixel-editor-card-draw-and-send))
  for this display, and your own walking figures: draw two shapes of up to
  16×16 that take turns, choose how it moves (walk, run, jump with a height,
  or fly in a wave), watch the preview, and save it. Saved figures can be
  edited, tried on the panel and deleted. Drawings, photos and figures are
  shared by all panels.
- **Settings**: what applies to everything the display shows.
  **Rotation** (panels): 0°, 90°, 180° or 270°. **Layout** (groups): mirror,
  side by side, stacked or 2×2, and which panel goes where. Saving reloads
  the group. **Resync** sends what the group shows to all its panels again
  when they run out of step.
  **Style**: how the display changes from one picture to the next, and a colour theme. The
  transition (flip clock, pixel by pixel, raining in, push aside, slide up,
  loading bar, circle, fade, or a different one each time) plays as a small
  preview. Seven ready-made themes (Classic, Ocean, Sunset, Forest, Neon,
  Candy, Night) or your own four colours: text, icons, background and accent
  (the edge or sparkle in a transition). New screens use the theme's colours
  (*Colour: Theme*); a screen can also keep its own colour, and have its own
  transition.
  The transition is used for carousel screens and notifications, and, unless
  *Also for text you send* is off, for text typed into the Display or set by
  an automation (`set_carousel` with `transition_text`).

The **+** in the top bar opens the integration's page in Settings to add a
panel or group.

The page disappears again when the last panel or group is removed. It reads
`GET /api/ble_led_pixel/overview`, keeps own figures with
`/api/ble_led_pixel/figures` (GET, POST, DELETE), saves a group's layout with
`POST /api/ble_led_pixel/group_layout`, and changes everything else through
the integration's own entities and actions.

### Wake light: red until it is time to get up

For a child's room. On the chosen days the display turns on at the *red*
time and fills with red, turns green at the *green* time, and goes off at
the *off* time — switched off as well, if you like. While it runs it is pinned on the carousel: screens and ordinary
notifications wait, only a *critical* notification still shows.

The buttons **Auto / Red / Green / Off** set the colour by hand, for example
to show green right away while teaching that green means "you may get up".
A colour set by hand lasts until the next moment the schedule changes
something, so the next morning runs by itself again.

```yaml
action: ble_led_pixel.set_wake_light
target:
  entity_id: text.bedroom_display
data:
  enabled: true
  days: [0, 1, 2, 3, 4]   # Monday is 0
  on_time: "06:30"
  green_time: "07:00"
  off_time: "08:00"
  brightness: 20
  red_effect: left_to_right   # how red comes on
  red_minutes: 10             # ... and how long it takes to fill
  green_effect: instant
  strength: 30                # colour strength in %
```

`mode: green` (or `red`, `off`, `auto`) does what the buttons do.

**Coming on slowly.** All LEDs at once can be too bright in a dark room, even
at the lowest brightness. Each colour therefore has an *effect* and a number
of *minutes* in which the display fills:

| Effect | What it does |
| --- | --- |
| `instant` | all at once |
| `fade` | everything together, slowly brighter |
| `left_to_right`, `right_to_left` | a loading bar |
| `bottom_up` | rising like water |
| `center_out` | a circle growing from the middle |
| `outside_in` | from the edges to the middle |
| `sunrise` | a half circle rising from the bottom |
| `sparkle` | pixel by pixel, in a fixed random order |

The display gets a new picture at most every 3 seconds (at most 60 steps), so
Bluetooth stays quiet. After a restart of Home Assistant the effect continues
where it would have been. The page shows each effect as a small moving
preview.

**Colour strength** dims the colours themselves (an RGB value of 255 becomes
for example 77 at 30%). That goes further than the panel's own brightness,
whose lowest step is still quite bright.

**Brightness building up.** Separately from the colours, the panel's own
brightness can build up slowly on the wake light's days: from a start time,
over a number of minutes, from one percentage to another. With *light to
dark* it runs the other way and the panel goes off at the end — a night
light that slowly goes out. While the ramp runs, the wake light turns on at
the ramp's brightness instead of its own.

```yaml
action: ble_led_pixel.set_wake_light
target:
  entity_id: text.bedroom_display
data:
  ramp_enabled: true
  ramp_start: "07:00"
  ramp_minutes: 30
  ramp_from: 1      # the dark end, %
  ramp_to: 40       # the bright end, %
  ramp_down: false  # true: from 40 to 1, then off
```

### Animals walking across

Now and then an animal walks across whatever the panel shows: a rabbit, a
frog, a bee, a duck, a horse, a pig, a dog, a cat or a monkey, drawn for a
panel 16 pixels high. Saved drawings (the pixel editor's **Save**) can walk
along too: their lit pixels are the figure, black is see-through. So can your
own figures from the **Draw** tab: two shapes that take turns, walking,
running (twice as fast), jumping (every other step up by a chosen height) or
flying (up and down in a wave). Walks happen only between two times on the
chosen days. *count* walks share each stretch of *min* to *max* minutes,
spread evenly: 10 with 1 to 2 minutes is one every 6 to 12 seconds. The next
walk always waits until the last one has crossed the panel (about 10 seconds
on a 64-pixel panel), so very short stretches give fewer walks than asked.
With the [week schedule](#week-schedule) on, its animal blocks decide when
and how often instead. Walks are
skipped while the panel is off, while the wake light is still filling in, and
when the panel shows plain text it draws itself (there is no picture to walk
over then). While an animal walks, the other LEDs go dark, unless *keep the picture
behind* is on; either way the picture comes back afterwards. Panels only, not groups.

```yaml
action: ble_led_pixel.set_walkers
target:
  entity_id: text.bedroom_display
data:
  enabled: true
  days: [0, 1, 2, 3, 4, 5, 6]
  start_time: "07:30"
  end_time: "19:30"
  min_minutes: 10
  max_minutes: 20
  animals: [rabbit, frog, bee, duck, horse]
  count: 1                 # walks per stretch of min to max minutes
  drawings: [my_drawing]
  figures: [my_figure]     # own figures from the Draw tab
  keep_background: false   # false: the other LEDs go dark while it walks
```

`ble_led_pixel.show_walker` with `animal: duck` (or `animal: random`,
`drawing: my_drawing`, `figure: my_figure`) lets one walk across right away. Like the carousel's transitions, a walk is
one GIF that the panel plays itself and that ends on the picture that was
there, held for ten minutes. When the wake light's colour ends and the
carousel does not take over, the panel is left empty, so an animal that keeps
the picture behind walks over black instead of an old colour.

### Week schedule

The **Schedule** tab plans the week in four rows, each a list of blocks on
days you choose (single days, weekdays, weekend or every day), with a start
and an end time; a block that ends before it starts runs past midnight.

| Row | During a block |
|---|---|
| Do not disturb | the panel is off and stays off: if anything switches the panel or the carousel on, the schedule switches it off again within 10 seconds |
| Carousel | the carousel runs |
| Animals | animals walk, *count* times per *min* to *max* minutes (see above) |
| Brightness | the panel's brightness |

Animals and brightness may overlap everything; the carousel and animals may
run together. Nothing may overlap do not disturb: such a block cannot be
saved, the page says why, and those times are hatched in the other rows.
Outside carousel and animal blocks the panel is switched off. The schedule
acts when a block starts or ends: switching something on by hand outside do
not disturb holds until the next change. The schedule is off until you
switch it on, and switching it on puts it into effect at once (as does a
restart of Home Assistant).

The wake light is not part of the schedule but is shown in it, read only, and
goes first, even during do not disturb: while its colour shows or its
brightness ramp runs, the schedule leaves the panel alone, and afterwards
puts everything into effect again (including the brightness of a block that
covers that time). A last row, **Outcome**, shows what the panel does over
the day.

```yaml
action: ble_led_pixel.set_schedule
target:
  entity_id: text.bedroom_display
data:
  enabled: true
  blocks:
    - {layer: dnd, days: [0, 1, 2, 3, 4, 5, 6], start: "19:00", end: "06:00"}
    - {layer: dnd, days: [0, 1, 2, 3, 4], start: "12:00", end: "15:00"}
    - {layer: animals, days: [5, 6], start: "08:00", end: "12:00",
       min_minutes: 1, max_minutes: 2, count: 10}
    - {layer: carousel, days: [0, 1, 2, 3, 4], start: "15:00", end: "19:00"}
    - {layer: brightness, days: [0, 1, 2, 3, 4, 5, 6], start: "06:00", end: "19:00", value: 30}
```

Days run from Monday 0 to Sunday 6. `blocks` replaces the whole list.

## Pixel editor card: draw and send

The integration also brings a second card, **BLE LED Pixel Editor**, for
drawing on a panel pixel by pixel. Pick the panel's (or group's) **Display**
entity; the size comes from the device's Preview entity, so a side-by-side
group of two 64×16 panels gives a 128×16 canvas.

```yaml
type: custom:ble-led-pixel-editor-card
entity: text.living_room_display
title: Draw
```

- **Pen, eraser, fill and colour picker**, sixteen LED-friendly colours plus
  any colour, undo and clear. Works with a mouse, a pen or a finger.
- **Start from a photo**: choose a picture on your phone or computer. The
  browser shrinks it, the integration converts it with the same code as
  `send_photo`, and the result lands in the grid to touch up. The photo
  appears with a frame in the panel's shape: drag the frame to the part you
  want, zoom in with the slider, or press *Centre*. *Smart* lets the
  integration choose, *Whole photo* keeps everything with black bars. Palette
  and number of colours can be changed and the photo is converted again.
- **Send to panel** calls `send_image_data` on the Display entity.
- **Save photo** appears under a photo you start from, with the file's name
  filled in; it saves the converted photo like a drawing.
- **Save** stores the drawing under a name as
  `<config>/ble_led_pixel/drawings/<name>.png`. Saved drawings are listed in
  the card to open again or delete, and automations show them by name:

```yaml
action: ble_led_pixel.show_drawing
target:
  entity_id: text.living_room_display
data:
  name: heart
```

The optional `width` and `height` set the canvas size by hand, for example
when the Preview entity is disabled.

## Carousel and notifications

Every panel and every group has a **carousel**: a list of screens it shows
in turn, and notifications that interrupt it. Three entities come with it:
a **Carousel** switch, a **Carousel screen** sensor (what is shown now) and a
**Next screen** button.

A screen is any display action with its data and a duration. `text` shows
text as if typed into the Display; templates are rendered each time the
screen comes round, so entity values stay current. `show_if` skips a screen
while a template is false.

```yaml
action: ble_led_pixel.set_carousel
target:
  entity_id: text.living_room_display
data:
  enabled: true
  screens:
    - name: clock
      text: "{{ now().strftime('%H:%M') }}"
      duration: 15
    - name: power
      action: send_layout
      data:
        icon: mdi:flash
        text: "{{ states('sensor.house_power') }} W"
    - name: sun
      action: show_drawing
      data: { name: sun }
      show_if: "{{ is_state('sun.sun', 'above_horizon') }}"
```

A screen can also **take turns** with a list: each time it comes up, the
next item of `rotate` is laid over its `data`. That is how the photo album
works:

```yaml
    - name: album
      action: show_drawing
      data: {}
      rotate: [{ name: beach }, { name: cat }, { name: birthday }]
```

**Transitions and colour themes.** The change from one screen to the
next can be animated. Home Assistant builds the step from the old picture
to the new one as a short GIF (about a second) and the panel plays it
itself, so it costs one send per screen, a little longer than a still
picture. Only still pictures get a transition; scrolling or blinking text
simply appears.

```yaml
action: ble_led_pixel.set_carousel
target:
  entity_id: text.living_room_display
data:
  transition: flip     # flip, dissolve, rain, push, slide_up, wipe, circle, fade, random, none
  theme:
    name: ocean
    text: "#7fdfff"
    icon: "#00a0ff"
    background: "#000814"
    accent: "#00ffcc"
```

Screen data that says `"@text"`, `"@icon"`, `"@background"` or `"@accent"`
where a colour goes gets the theme's colour when the screen is shown, so a
new theme recolours all those screens at once. A screen may have its own
`transition`.

`carousel_add_screen` adds or replaces one screen by name (handy from the
action editor in the app), `carousel_remove_screen` removes one, and
`carousel_next` skips ahead. Screens and the switch survive a restart.

**Notifications** go in front of the carousel:

```yaml
action: ble_led_pixel.show_notification
target:
  entity_id: text.living_room_display
data:
  name: doorbell
  text: "Doorbell!"
  duration: 10
  priority: high
```

- `low` waits until the current screen has ended; `normal`, `high` and
  `critical` show at once.
- A higher priority also interrupts a lower notification; that one is shown
  again afterwards for the time it had left.
- A notification with the name of one still waiting replaces it;
  `dismiss_notification` removes one by name, or all.
- When no notification is left the carousel continues. With the carousel
  off, notifications are still shown and the last one stays on the panel.

Notes:

- Content you send by hand or from an automation stays only until the next
  screen; switch the carousel off to keep it.
- Run a carousel on a group *or* on its members, not both: they would take
  turns overwriting each other.
- Screens are shown through the same actions as everything else, so a group
  that spans its panels can only use the actions a spanning group supports.

`[mdi:name]` icons work here too, drawn as tall as the line in the colour active at that point:

```yaml
action: ble_led_pixel.send_text
target:
  entity_id: text.arbeitszimmer_display
data:
  text: "[mdi:train][#ff2020]4m[/] S3 Rhenen [#606060]|[/] [mdi:train][#00e050]18m[/] S2 Breukelen"
  font: Micro5
```

pypixelcolor draws per-character colour only in fixed-width fonts. When the text holds an icon, or uses colour tags in a variable-width font (most bundled fonts), the integration renders the line itself — with the same renderer as `send_layout` — and sends it as the panel's own one-colour 8- and 16-pixel blocks. The panel still scrolls it at its own speed, and the upload stays at one or two kilobytes, where the same line as a scrolling `send_layout` animation is tens of kilobytes. Each block holds one colour, so where the colour changes the gap before it is widened or narrowed by a few pixels to start the new colour on a block boundary. The text may need up to 255 blocks (about 2,000 pixels). Plain text, and colour tags in a fixed-width font, go through pypixelcolor as before.

## Avoiding flicker: how updates actually work

This is the part that is not obvious, and it decides whether your panel looks smooth or flickers on every change.

**With `Auto Update` on, every single change renders immediately.** Setting the text is one Bluetooth write, setting the colour is another. Between the two, the panel briefly shows the old value in the new colour, or the new value in the old colour. On a slow Bluetooth link that gap is over a second and clearly visible.

**With `Auto Update` off, `text.set_value` and `light.turn_on` only store the value.** Nothing reaches the panel until you press the `Update Display` button — which then renders text and colour together, in a single write.

So for anything that updates regularly:

```yaml
# Once, manually: turn the Auto Update switch off.
actions:
  - action: text.set_value
    target: { entity_id: text.display }
    data: { value: "PV 2400W" }
  - action: light.turn_on
    target: { entity_id: light.text_color }
    data: { rgb_color: [0, 255, 0] }
  - action: button.press          # both land on the panel at once
    target: { entity_id: button.update_display }
```

Two further benefits: it is faster, because one Bluetooth round trip replaces two or three, and the timing gets predictable.

The one trade-off: with `Auto Update` off, changing text or colour by hand in the Home Assistant UI does nothing visible until the button is pressed. If an automation presses it regularly anyway, you will not notice.

> **Tip:** Only write the colour when it actually changed. On a panel that cycles through five screens where only one is green, that saves four Bluetooth writes per cycle.

## Examples

### Energy display cycling through several values

A single automation that rotates through PV production, battery state of charge and house consumption every five seconds:

```yaml
alias: LED panel energy cycle
triggers:
  - trigger: time_pattern
    seconds: /5
mode: single
max_exceeded: silent
variables:
  screens: >-
    {% set pv = states('sensor.pv_power') | float(0) %}
    {% set soc = states('sensor.battery_soc') | float(0) %}
    {% set house = states('sensor.house_consumption') | float(0) %}
    {% set ns = namespace(l=[]) %}
    {% if pv > 0 %}
      {% set ns.l = ns.l + [{'text': 'PV %d W' | format(pv), 'color': [0, 255, 0]}] %}
    {% endif %}
    {% set ns.l = ns.l + [{'text': 'SoC %d%%' | format(soc), 'color': [255, 0, 0]}] %}
    {% set ns.l = ns.l + [{'text': 'H %d W' | format(house), 'color': [255, 0, 0]}] %}
    {{ ns.l }}
actions:
  - variables:
      screen: "{{ screens[(states('counter.panel_step') | int(0)) % (screens | length)] }}"
  - action: text.set_value
    target: { entity_id: text.display }
    data: { value: "{{ screen.text }}" }
  - if:
      - "{{ (state_attr('light.text_color', 'rgb_color') or []) | list != screen.color }}"
    then:
      - action: light.turn_on
        target: { entity_id: light.text_color }
        data: { rgb_color: "{{ screen.color }}" }
  - action: button.press
    target: { entity_id: button.update_display }
  - action: counter.increment
    target: { entity_id: counter.panel_step }
```

The screen list is built as data, so screens without meaning drop out of the cycle by themselves — no PV screen at night. A `counter` helper holds the position.

> **Mind the character limit.** Many panels switch to a second view when the text is longer than fits, which looks like the display jumping. Keep strings short and predictable, and pad numbers to a fixed width.

### An image or animated GIF

```yaml
- action: ble_led_pixel.send_image_file
  target: { entity_id: text.display }
  data:
    file_path: /config/www/panel/rain.gif
    resize_method: fit          # or "crop"
```

The path must be readable by Home Assistant and listed under `allowlist_external_dirs` if it is outside `/config`. Any other path is refused.

### A Material Design Icon

```yaml
- action: ble_led_pixel.send_mdi_icon
  target: { entity_id: text.display }
  data:
    icon: mdi:weather-pouring
    color: [65, 189, 245]
    scale: 1.0
```

Icons are fetched on demand, so any MDI name works without shipping the icon set.

### Weather icon and temperature side by side

```yaml
- action: ble_led_pixel.send_layout
  target: { entity_id: text.display }
  data:
    icon: mdi:weather-sunny
    icon_x: 0
    icon_y: 0
    icon_size: 16
    icon_color: [255, 193, 7]
    text: "{{ states('sensor.outside_temperature') | round(0) }}°C"
    text_x: 20
    text_y: 4
    text_color: [230, 237, 243]
```

`send_layout` composes up to four icons, an image and four independent text areas, each with its own position, colour, alignment and optional scrolling or blinking.

A scrolling text area loops by default. Set `scroll_mode: bounce` to have it slide to its end, rest for a second and slide back instead. Lines that fit stay still, so this suits song titles and artist names:

```yaml
- action: ble_led_pixel.send_layout
  target: { entity_id: text.display }
  data:
    scroll_frame_ms: 160
    texts:
      - text: "{{ state_attr('media_player.spotify', 'media_title') }}"
        y: 0
        font: Micro5
        size: 11
        scroll: true
        scroll_mode: bounce
      - text: "{{ state_attr('media_player.spotify', 'media_artist') }}"
        y: 7
        font: Micro5
        size: 11
        scroll: true
        scroll_mode: bounce
```

Bouncing areas turn around together, so each animation ends where it started. A text too long for the 240-frame limit moves faster than `scroll_step`.

Text areas can also colour single words and hold MDI icons inline: wrap a part in `[#rrggbb]…[/]` to colour it, and write `[mdi:name]` for an icon as tall as the line, in the colour active at that point. This works in static, looping and bouncing text alike. For a single line that only needs to scroll, `send_text` takes the same markup and is much quicker to upload (see [Colouring single words](#colouring-single-words)):

```yaml
texts:
  - text: "[mdi:train][#ff2020]4m[/] S3 Rhenen [#606060]|[/] [mdi:train][#00e050]18m[/] S2 Breukelen"
    font: Micro5
    size: 11
    y: 5
    scroll: true
```

Text with inline markup is not word-wrapped; `\n` still breaks lines.

### Scrolling text rendered by the device

```yaml
- action: ble_led_pixel.send_text
  target: { entity_id: text.display }
  data:
    text: "Doorbell — someone is at the front door"
    color: [255, 107, 107]
    animation: 1        # scroll
    speed: 60
```

This is the lightest option: the panel does the scrolling itself, Home Assistant sends the string once.

### Checking a new panel

```yaml
- action: ble_led_pixel.send_test_pattern
  target: { entity_id: text.display }
```

Four coloured quadrants — verifies resolution and colour channel order in one shot.

### Trying commands on new hardware (administrators only)

`send_raw_command` sends hex frames to a panel exactly as given and returns every reply it makes, so a command can be tried from **Developer Tools → Actions** (tick *Return response*). Nothing is checked: a frame can set or clear the panel's password or erase its storage. For that reason only administrators can call it, and it needs an explicit panel as its target.

```yaml
- action: ble_led_pixel.send_raw_command
  target: { device_id: <your panel> }
  data:
    frames: ["04 00 01 01", "05 00 08 80 01"]
```

## Where the entities appear

The everyday controls — power, mode, message, brightness, Update Display and the gallery — sit at the top of the device page. Everything that is a setting (fonts, colours, sizes, effects, clock options, slots) is listed under **Configuration**, and is left out of automatically generated dashboards and of voice assistants' default exposure. Entity names start with the panel's name.

## Fonts

Fonts are picked in the **Font** select entity and looked up in this order:

1. `<config>/fonts/` — your own fonts; they survive HACS updates, and a file with the same name as a bundled one replaces it
2. `custom_components/ble_led_pixel/fonts/` — shipped with the integration
3. The `pypixelcolor` package
4. System font directories

Whatever you pick is resolved to an absolute path and handed to the renderer that way, so the same font works in every mode and in the `send_text` action. To add your own, drop a `.ttf` or `.otf` into `<config>/fonts/` and reload the integration. A `<font>.json` next to it with per-height metrics is honoured in `text` mode. If a font cannot be found anywhere, `VCR_OSD_MONO` is used and a warning is logged.

Bundled: `3x5-de`, `WP7xn`, `OpenSans-Light`, `Lepidos`, `VCR_OSD_MONO`, `Silkscreen`, `Tiny5`, `Micro5`, `Jersey10`, `PixelifySans`, `VT323` and `PressStart2P`. `Silkscreen` has capital letters only. The last seven are set up for 16, 24 and 32 pixel panels but have not been tuned on every panel size.

> **Why the paths matter:** pypixelcolor also has built-in font names, but they are not stable — 0.4 shipped `CUSONG`, `SIMSUN` and `VCR_OSD_MONO`, later versions replaced all three with a single `UNIFONT`. Upstream passed those names straight through, so a library update would have changed or broken the font. This fork resolves everything to a file path instead, and ships `VCR_OSD_MONO` so it is always available.

## History: why this integration is a fork

This continues [cagcoach/ha-ipixel-color](https://github.com/cagcoach/ha-ipixel-color) by Christian Grund, which has had no commits since December 2025 while pull requests and issues piled up. It merges the image, MDI icon and layout work from [tigers75](https://github.com/tigers75/ha-ipixel-color) and adds fixes of its own — among them the font fallback above, and pinning `pypixelcolor` below 0.5 because the library has since removed the fonts that existing installations depend on.

**The domain is `ble_led_pixel`, not `ipixel_color`.** Both integrations can therefore be installed side by side, so you can migrate one panel at a time instead of switching everything at once.

## Troubleshooting

**The panel is not discovered.** Disconnect the vendor app first — a connected panel stops advertising. Check that Home Assistant's Bluetooth integration is set up and the panel is within range of the host or a Bluetooth proxy.

**The panel advertises but will not connect.** Check its power supply before anything else. The vendor manual requires **5 V / 2 A** and warns that an inadequate supply causes "screen shutdown, Bluetooth connection errors, or a yellowish color" — it explicitly rules out computer USB ports, car USB media ports and non-standard phone chargers. A panel that is visible in the device list but refuses every connection attempt is the exact symptom this produces. Range is the second suspect: advertising needs far less signal than a held connection, so a panel can be seen through a wall it cannot be reached through.

**The panel asks for a password, or refuses to connect after one was set.** It can be reset without the app, using nothing but the power switch — see [Resetting a password-locked panel](docs/password_reset.md).

**Wrong width or height.** The dimensions come from the device. Some firmware reports them incorrectly; check the Display Width and Display Height sensors against reality.

**Text is cut off or the display jumps between two views.** The string is longer than the panel fits. Shorten it, or use `send_text` with scrolling.

**The Display text field rejects text over ~255 characters.** That is a Home Assistant core limit, not this integration's: every `text` entity's value is capped at 255 characters because it is stored as the entity's state, and state strings are capped at 255 characters platform-wide. The panel protocol itself allows up to 500 characters — to use the full range, call the `send_text` action instead of writing to the `Display` field; it is not limited by the state cap.

**The selected font has no effect.** Check the log for `Font ... not found in any location`. Font files belong in the integration's `fonts/` folder; a restart is needed after adding one.

**Colour and text change at different times.** See [Avoiding flicker](#avoiding-flicker-how-updates-actually-work).

**Nothing happens when I change something in the UI.** `Auto Update` is off. Press `Update Display`.

Debug logging:

```yaml
logger:
  logs:
    custom_components.ble_led_pixel: debug
```

## FAQ

**Does this need the vendor app or an account?** No. Everything is local Bluetooth LE.

**Does it work with a Bluetooth proxy?** Yes, the panel does not have to be near the Home Assistant host.

**Can I run this next to the original `ipixel_color` integration?** Yes — different domain, no conflict. Do not connect both to the same panel at the same time.

**Can I read whether the panel is switched on?** No. The protocol has a command to switch power, but none to query it. The switch reflects what Home Assistant last sent, not the device.

**How many panels can I use?** As many as your Bluetooth setup handles. Each becomes its own device.

**Which resolutions work?** Whatever the device reports, typically 64×16.

## Further documentation

- [Protocol documentation](docs/protocol.md) — the Bluetooth protocol these panels speak, reconstructed from the vendor app
- [Resetting a password-locked panel](docs/password_reset.md) — recovering a panel locked from the app

## More Home Assistant projects

- [Marstek Modbus Suite](https://github.com/sphings79/marstek-modbus-suite) — Marstek Venus battery storage over local Modbus TCP
- [Shelly Modbus](https://github.com/sphings79/shelly-modbus-home-assistant) — Shelly energy meters and relays over Modbus TCP, no cloud
- [StateGuard](https://github.com/sphings79/stateguard-home-assistant) — alerts when entities go unavailable or stop reporting
- [IntegrationGuard](https://github.com/sphings79/integrationguard-home-assistant) — which of your HACS extensions is still maintained
- [MyIP.wtf](https://github.com/sphings79/myip-wtf-home-assistant) — public IPv4/IPv6, ISP and geolocation as sensors
- [Leasing KM](https://github.com/sphings79/leasing-km-home-assistant) — mileage allowance for a leased car
- [Marstek Venus BLE](https://github.com/sphings79/ha-marstek-ble) — Marstek Venus E over Bluetooth LE
- [Marstek offline endpoint](https://github.com/sphings79/Marstek-offline-endpoint) — run a Venus battery without the cloud
- [Power Flow Card Plus Mushroom](https://github.com/sphings79/power-flow-card-plus-mushroom) — power flow card with multiple batteries and PV sources

## Contributing

Issues and pull requests are welcome — especially reports from panels of other brands, and the exact model name and reported resolution.

If this integration got your energy data onto the wall, a ⭐ on the repository genuinely helps other people find it.

<a href="https://buymeacoffee.com/sphings"><img src="https://img.shields.io/badge/Buy%20me%20a%20coffee-FFDD00?style=for-the-badge&logo=buymeacoffee&logoColor=black" alt="Buy me a coffee"></a>

## Disclaimer

Unofficial, community-built integration. Not affiliated with, endorsed by, or supported by Home Assistant, Nabu Casa, Action, BGLight, or any panel manufacturer. Brand names are used only to describe compatibility. See [NOTICE](NOTICE).

## License

[GPL-3.0](LICENSE) — inherited from the original work by Christian Grund. Protocol library [pypixelcolor](https://github.com/lucagoc/pypixelcolor) by lucagoc is MIT.

---

<sub>Home Assistant LED matrix · Bluetooth LE pixel display · BGLight Home Assistant · B.K. Light LED Pixel Board Action · VAETTLO LED Pixel Art Display · Led-pixelbord Action · Led-pixel scherm · LED fun screen · iPixel Color integration · LED_BLE · 64x16 pixel panel · Marketplace custom integration · HACS custom integration · display sensor value on LED panel · animated GIF on LED matrix · Material Design Icon on display · scrolling text ticker · energy dashboard wall display · PV production display · battery state of charge panel · no cloud · local Bluetooth · pypixelcolor</sub>
