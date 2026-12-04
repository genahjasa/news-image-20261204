"""news-image-20261204: copy the front-page collage to /output/entry.png.

The entry image is a pre-rendered JPEG (1024x1024) that sums up the world
news of Friday 4 December 2026 in four panels: Kim Jong Un's return home
after his first state visit to China, India's women's reservation and
delimitation bills, the UN's $2.8 billion famine appeal for the Horn of
Africa, and the SpaceX NROL-132 launch from Vandenberg. This program only
validates the bundled image and copies it to the output path, byte for
byte, so the picture the judge sees is exactly the picture in this repo.

Standard library only. No network access. Deterministic: the output is
always an exact copy of image.jpg, so repeated runs produce identical
bytes and identical sha256 digests.
"""

import hashlib
import os
import struct
import sys

SOURCE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "image.jpg")
DESTINATION = "/output/entry.png"

MAX_WIDTH = 1024
MAX_HEIGHT = 1024


def fail(message):
    """Print an error to stderr and exit non-zero."""
    print("error: " + message, file=sys.stderr)
    raise SystemExit(1)


def read_source(path):
    """Read the bundled image, rejecting a missing or empty file."""
    if not os.path.isfile(path):
        fail("source image not found: " + path)
    with open(path, "rb") as handle:
        data = handle.read()
    if len(data) == 0:
        fail("source image is empty: " + path)
    return data


def jpeg_dimensions(data):
    """Return (width, height) from a JPEG's first SOF marker.

    Walks the JPEG segment chain from the SOI marker, skipping standalone
    markers, and reads the frame size out of the first start-of-frame
    segment. Raises ValueError for anything that is not a well-formed
    JPEG prefix.
    """
    if len(data) < 4 or data[0:2] != b"\xff\xd8":
        raise ValueError("missing JPEG start-of-image marker (FFD8)")
    offset = 2
    while offset + 4 <= len(data):
        if data[offset] != 0xFF:
            raise ValueError("bad marker byte at offset %d" % offset)
        marker = data[offset + 1]
        if marker == 0xD9:
            raise ValueError("reached end-of-image before any frame header")
        if marker == 0x01 or 0xD0 <= marker <= 0xD8:
            offset += 2
            continue
        segment_length = struct.unpack(">H", data[offset + 2:offset + 4])[0]
        if segment_length < 2 or offset + 2 + segment_length > len(data):
            raise ValueError("truncated JPEG segment at offset %d" % offset)
        if marker in (0xC0, 0xC1, 0xC2):
            if segment_length < 7:
                raise ValueError("frame header too short at offset %d" % offset)
            height, width = struct.unpack(
                ">HH", data[offset + 5:offset + 9]
            )
            return width, height
        offset += 2 + segment_length
    raise ValueError("no JPEG frame header found")


def validate_jpeg(data):
    """Check the bytes are a whole, in-limits JPEG; return (width, height)."""
    if data[-2:] != b"\xff\xd9":
        fail("source image is truncated: missing JPEG end-of-image marker (FFD9)")
    try:
        width, height = jpeg_dimensions(data)
    except ValueError as exc:
        fail("source image is not a valid JPEG: " + str(exc))
    if width > MAX_WIDTH or height > MAX_HEIGHT:
        fail(
            "source image is %dx%d, larger than the %dx%d limit"
            % (width, height, MAX_WIDTH, MAX_HEIGHT)
        )
    return width, height


def main():
    data = read_source(SOURCE)
    width, height = validate_jpeg(data)
    source_hash = hashlib.sha256(data).hexdigest()

    os.makedirs(os.path.dirname(DESTINATION), exist_ok=True)
    with open(DESTINATION, "wb") as handle:
        handle.write(data)

    with open(DESTINATION, "rb") as handle:
        written = handle.read()
    if hashlib.sha256(written).hexdigest() != source_hash:
        fail("copy verification failed: output sha256 does not match source")

    print("wrote %s (%dx%d, %d bytes, sha256 %s)"
          % (DESTINATION, width, height, len(written), source_hash))


if __name__ == "__main__":
    main()
