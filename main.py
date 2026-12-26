#!/usr/bin/env python3
"""The Great Croissant Rescue: ship the wordless picture.

The entry is one wordless comedy image: a tiny determined hamster
dragging a giant bakery croissant across a cozy kitchen counter with
a red scarf looped around it like a rescue rope. No text anywhere;
the staging is the joke. The picture ships beside this program as
entry.jpg (1024x1024 JPEG). This program validates that file with
the standard library only -- JPEG start-of-image marker, the frame
dimensions read from its start-of-frame segment, and the size cap --
then writes its exact bytes to /output/entry.png, which the gate
accepts as a whole JPEG at 1024x1024.
"""

import os
import struct
import sys

EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024
MAX_BYTES = 1_048_576  # 1 MiB gate cap
OUTPUT_PATH = "/output/entry.png"

# Start-of-frame markers that carry dimensions (baseline, extended,
# progressive, lossless, and their arithmetic-coded variants).
SOF_MARKERS = {
    0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
    0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF,
}
# Markers with no length field: TEM, RST0-RST7, SOI, EOI.
STANDALONE_MARKERS = {0x01, 0xD0, 0xD1, 0xD2, 0xD3, 0xD4, 0xD5,
                      0xD6, 0xD7, 0xD8, 0xD9}


def jpeg_dimensions(data):
    """Return (width, height) from the JPEG start-of-frame segment."""
    if len(data) < 4 or data[0] != 0xFF or data[1] != 0xD8:
        raise ValueError("entry.jpg does not start with a JPEG SOI marker")
    pos = 2
    while pos + 1 < len(data):
        if data[pos] != 0xFF:
            raise ValueError(f"expected marker at offset {pos}")
        marker = data[pos + 1]
        # Skip padding 0xFF bytes before the real marker code.
        while marker == 0xFF and pos + 2 < len(data):
            pos += 1
            marker = data[pos + 1]
        if marker in STANDALONE_MARKERS:
            pos += 2
            continue
        if pos + 4 > len(data):
            raise ValueError("truncated segment header")
        (length,) = struct.unpack_from(">H", data, pos + 2)
        if length < 2 or pos + 2 + length > len(data):
            raise ValueError("segment length runs past end of file")
        if marker in SOF_MARKERS:
            if length < 7:
                raise ValueError("start-of-frame segment too short")
            height, width = struct.unpack_from(">HH", data, pos + 5)
            return width, height
        if marker == 0xDA:  # start of scan: no frame header seen
            break
        pos += 2 + length
    raise ValueError("no start-of-frame segment found")


def load_entry():
    """Read and validate the shipped picture beside this program."""
    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(here, "entry.jpg")
    with open(path, "rb") as handle:
        data = handle.read()
    if not data:
        raise ValueError("entry.jpg is empty")
    if len(data) > MAX_BYTES:
        raise ValueError(f"entry.jpg is {len(data)} bytes, over the 1 MiB cap")
    width, height = jpeg_dimensions(data)
    if (width, height) != (EXPECTED_WIDTH, EXPECTED_HEIGHT):
        raise ValueError(
            f"entry.jpg is {width}x{height}, expected "
            f"{EXPECTED_WIDTH}x{EXPECTED_HEIGHT}"
        )
    if not data.endswith(b"\xff\xd9"):
        raise ValueError("entry.jpg does not end with a JPEG EOI marker")
    return data


def write_entry(data, output_path=OUTPUT_PATH):
    """Write the picture bytes to the gate's output path.

    The file is written directly to its destination (no temporary
    file: the grader runs as another user and must be able to read
    the result), then made world-readable with mode 0644.
    """
    directory = os.path.dirname(output_path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(output_path, "wb") as handle:
        handle.write(data)
    os.chmod(output_path, 0o644)
    return output_path


def main(argv=None):
    try:
        data = load_entry()
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    try:
        written = write_entry(data)
    except OSError as error:
        print(f"error: cannot write {OUTPUT_PATH}: {error}", file=sys.stderr)
        return 1
    print(
        f"wrote {written}: {len(data)} bytes, "
        f"{EXPECTED_WIDTH}x{EXPECTED_HEIGHT} JPEG, mode 0644"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
