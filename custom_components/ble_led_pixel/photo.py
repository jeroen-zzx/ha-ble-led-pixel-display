"""Where a photo comes from: a file, a URL, or Home Assistant's media.

Pictures uploaded in Home Assistant end up in one of two places:

* **Media → Local media** (the media browser's upload button) stores them in
  a media directory; the media picker hands them over as
  ``media-source://media_source/<dir>/<path>``.
* **Image upload** (the picture selector of dashboard cards) stores them under
  ``<config>/image/<id>/original``; they are referred to as
  ``media-source://image/<id>``.

Both are resolved to a file here, and every path is checked against the
directory it claims to be in, so a crafted id cannot read other files.
"""
from __future__ import annotations

import logging
from pathlib import Path
from urllib.parse import unquote

import aiohttp

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers.aiohttp_client import async_get_clientsession

_LOGGER = logging.getLogger(__name__)

# A phone photo is a few megabytes; refuse anything far beyond that.
MAX_PHOTO_BYTES = 20 * 1024 * 1024
DOWNLOAD_TIMEOUT = 30

MEDIA_SOURCE_PREFIX = "media-source://media_source/"
IMAGE_UPLOAD_PREFIX = "media-source://image/"


def _inside(base: Path, candidate: Path) -> bool:
    try:
        candidate.relative_to(base)
    except ValueError:
        return False
    return True


def resolve_media_path(hass: HomeAssistant, media: str) -> Path:
    """The file behind a media-source id, refusing anything outside its folder."""
    if media.startswith(MEDIA_SOURCE_PREFIX):
        rest = unquote(media[len(MEDIA_SOURCE_PREFIX):])
        source_dir, _, relative = rest.partition("/")
        media_dirs = getattr(hass.config, "media_dirs", {}) or {}
        if source_dir not in media_dirs:
            raise ServiceValidationError(
                f"Unknown media folder '{source_dir}'. Known: {', '.join(media_dirs) or 'none'}."
            )
        base = Path(media_dirs[source_dir]).resolve()
        path = (base / relative).resolve()
    elif media.startswith(IMAGE_UPLOAD_PREFIX):
        image_id = unquote(media[len(IMAGE_UPLOAD_PREFIX):]).strip("/")
        base = Path(hass.config.path("image")).resolve()
        path = (base / image_id / "original").resolve()
    else:
        raise ServiceValidationError(
            "A media id starts with media-source://media_source/ (Media → Local media) "
            "or media-source://image/ (an uploaded picture)."
        )
    if not _inside(base, path):
        raise ServiceValidationError(f"'{media}' points outside its media folder.")
    return path


def _read_limited(path: Path) -> bytes:
    if not path.is_file():
        raise ServiceValidationError(f"No picture at '{path}'.")
    if path.stat().st_size > MAX_PHOTO_BYTES:
        raise ServiceValidationError(f"'{path.name}' is larger than {MAX_PHOTO_BYTES // 2**20} MB.")
    return path.read_bytes()


async def async_load_picture(
    hass: HomeAssistant,
    *,
    file_path: str | None = None,
    url: str | None = None,
    media: str | dict | None = None,
) -> bytes:
    """Read a picture from exactly one of the three sources.

    `media` is a media-source id, or what a media selector returns (a dict
    holding it as media_content_id).
    """
    if isinstance(media, dict):
        media = media.get("media_content_id") or None
    given = [name for name, value in (("file_path", file_path), ("url", url), ("media", media)) if value]
    if len(given) != 1:
        raise ServiceValidationError("Give exactly one of file_path, url or media.")

    if file_path:
        from .text import _require_allowed_path

        await _require_allowed_path(hass, file_path)
        return await hass.async_add_executor_job(_read_limited, Path(file_path))

    if media:
        path = await hass.async_add_executor_job(resolve_media_path, hass, media)
        return await hass.async_add_executor_job(_read_limited, path)

    session = async_get_clientsession(hass)
    try:
        async with session.get(url, timeout=aiohttp.ClientTimeout(total=DOWNLOAD_TIMEOUT)) as resp:
            resp.raise_for_status()
            if (resp.content_length or 0) > MAX_PHOTO_BYTES:
                raise ServiceValidationError(f"The picture at {url} is too large.")
            data = await resp.content.read(MAX_PHOTO_BYTES + 1)
    except (aiohttp.ClientError, TimeoutError) as err:
        raise HomeAssistantError(f"Could not download {url}: {err}") from err
    if len(data) > MAX_PHOTO_BYTES:
        raise ServiceValidationError(f"The picture at {url} is too large.")
    return data
