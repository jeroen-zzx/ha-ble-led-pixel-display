"""Image display commands using pypixelcolor."""
from __future__ import annotations

from typing import Optional

try:
    from pypixelcolor.commands.send_image import send_image_hex
    from pypixelcolor.lib.transport.send_plan import SendPlan
except ImportError:
    send_image_hex = None
    SendPlan = None

try:  # private in pypixelcolor: used only to send a finished GIF unchanged
    from pypixelcolor.commands.send_image import _build_send_plan
except ImportError:
    _build_send_plan = None


def make_image_command(
    image_bytes: bytes,
    file_extension: str = ".png",
    resize_method: str = "crop",
    device_info_dict: Optional[dict] = None,
    save_slot: int = 0,
    as_is: bool = False,
):
    """Build an image SendPlan using pypixelcolor.

    Returns the raw SendPlan (not extracted command bytes): image payloads
    can exceed a single BLE packet, so they must be sent via
    BluetoothClient.send_plan(), which chunks each window per
    pypixelcolor's own protocol (244-byte chunks + per-window ACK) rather
    than a single unchunked write.

    Args:
        image_bytes: Raw image data bytes (PNG, GIF, JPEG, etc.)
        file_extension: File extension to indicate image type (default: '.png')
        resize_method: Resize method - 'crop' (default) or 'fit'
                      'crop' will fill the entire target area and crop excess
                      'fit' will fit the entire image with black padding
        device_info_dict: Device information dict from api.get_device_info()
        save_slot: If >= 1, saves the image to that device memory slot.
        as_is: Send a GIF exactly as given, already at the panel's size.
            pypixelcolor otherwise re-encodes every GIF frame by frame, each
            with its own colour palette, while the panel uses only the first
            frame's palette: a walking animal (walkers.py) or a transition
            then shows in the wrong colours, or not at all.

    Returns:
        A pypixelcolor SendPlan object, to be passed to
        BluetoothClient.send_plan().

    Raises:
        ImportError: If pypixelcolor is not available
    """
    if send_image_hex is None:
        raise ImportError("pypixelcolor library is not installed")

    if as_is and _build_send_plan is not None and file_extension.lower().endswith("gif"):
        from ..gif import size_of

        size = size_of(image_bytes)
        wanted = None if device_info_dict is None else (device_info_dict["width"], device_info_dict["height"])
        # Only a GIF at the panel's own size: anything else still needs
        # pypixelcolor's resizing.
        if size is not None and (wanted is None or size == wanted):
            return _build_send_plan(image_bytes, True, plan_name="send_image_hex", save_slot=save_slot)

    # Convert bytes to hex string for pypixelcolor
    hex_string = image_bytes.hex()

    # Build device_info object from dict if provided
    device_info = None
    if device_info_dict is not None:
        from pypixelcolor.lib.device_info import DeviceInfo
        device_info = DeviceInfo(
            device_type=device_info_dict.get("device_type", 0),
            mcu_version=device_info_dict.get("mcu_version", "Unknown"),
            wifi_version=device_info_dict.get("wifi_version", "Unknown"),
            width=device_info_dict["width"],
            height=device_info_dict["height"],
            has_wifi=device_info_dict.get("has_wifi", False),
            password_flag=device_info_dict.get("password_flag", 255),
            led_type=device_info_dict.get("led_type", None)
        )

    # Call pypixelcolor's send_image_hex function
    send_plan = send_image_hex(
        hex_string=hex_string,
        file_extension=file_extension,
        resize_method=resize_method,
        device_info=device_info,
        save_slot=save_slot,
    )

    return send_plan
