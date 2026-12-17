"""Read the structure of a GIF: which frames carry their own colour table."""


def local_tables(data: bytes) -> list[bool]:
    """Per frame: True when it has a local colour table."""
    pos = 6
    packed = data[pos + 4]
    pos += 7
    if packed & 0x80:
        pos += 3 * (2 ** ((packed & 7) + 1))
    out = []
    while pos < len(data):
        block = data[pos]
        if block == 0x3B:  # trailer
            break
        if block == 0x21:  # extension: skip its sub-blocks
            pos += 2
            while data[pos]:
                pos += data[pos] + 1
            pos += 1
            continue
        if block == 0x2C:  # image descriptor
            packed = data[pos + 9]
            pos += 10
            out.append(bool(packed & 0x80))
            if packed & 0x80:
                pos += 3 * (2 ** ((packed & 7) + 1))
            pos += 1  # LZW minimum code size
            while data[pos]:
                pos += data[pos] + 1
            pos += 1
            continue
        raise ValueError(f"unexpected block {block:#x} at {pos}")
    return out
