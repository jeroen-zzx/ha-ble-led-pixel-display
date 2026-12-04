"""Pictures passed inline, as base64 text, in an action call."""
from __future__ import annotations

import base64
import binascii

from homeassistant.exceptions import ServiceValidationError

# An inline picture is a drawing or a converted photo for a small panel; a
# few hundred kilobytes is already far more than that needs.
MAX_IMAGE_DATA_BYTES = 1024 * 1024


def decode_image_data(data: str) -> tuple[bytes, str]:
    """Decode base64 (optionally a data: URL) into (bytes, ".png" or ".gif")."""
    text = data.strip()
    if text.startswith("data:"):
        _, _, text = text.partition(",")
    if len(text) > MAX_IMAGE_DATA_BYTES * 4 // 3 + 4:
        raise ServiceValidationError("The picture is too large.")
    try:
        picture = base64.b64decode(text, validate=True)
    except (binascii.Error, ValueError) as err:
        raise ServiceValidationError(f"The picture is not valid base64: {err}") from err
    if picture.startswith(b"\x89PNG\r\n\x1a\n"):
        return picture, ".png"
    if picture[:6] in (b"GIF87a", b"GIF89a"):
        return picture, ".gif"
    raise ServiceValidationError("Only PNG and GIF pictures can be passed as image data.")
