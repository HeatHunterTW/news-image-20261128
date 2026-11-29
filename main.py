"""Entry for make.fun bounty news-image-20261128.

Builds the entry image deterministically, with no network access.

The front page is bundled as frontpage.png (1024x1024, under 1 MiB). This
script validates that file and copies it byte-for-byte to
/output/entry.png, which is what the harness grades.

Validation performed here:
  * frontpage.png exists next to this script
  * it is a PNG (8-byte signature) and not larger than 1 MiB
  * its IHDR says exactly 1024 x 1024 pixels
  * the copy written to /output/entry.png is byte-identical (sha256 check)

Run:  python3 main.py
"""

import hashlib
import os
import shutil
import struct
import sys

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "frontpage.png")
OUT_DIR = "/output"
OUT = os.path.join(OUT_DIR, "entry.png")
MAX_BYTES = 1_048_576
PNG_SIG = b"\x89PNG\r\n\x1a\n"
EXPECTED_W, EXPECTED_H = 1024, 1024


def fail(message):
    print(f"ERROR: {message}", file=sys.stderr)
    sys.exit(1)


def read_png_size(path):
    """Return (width, height) from the PNG IHDR chunk, stdlib only."""
    with open(path, "rb") as fh:
        head = fh.read(33)
    if len(head) < 33 or head[:8] != PNG_SIG:
        fail("frontpage.png is not a PNG file")
    length, ctype = struct.unpack(">I4s", head[8:16])
    if ctype != b"IHDR" or length != 13:
        fail("frontpage.png has no valid IHDR chunk")
    width, height = struct.unpack(">II", head[16:24])
    return width, height


def has_iend(path):
    """True if the file ends with a proper IEND chunk (not truncated)."""
    with open(path, "rb") as fh:
        fh.seek(-12, os.SEEK_END)
        tail = fh.read(12)
    return len(tail) == 12 and tail[4:8] == b"IEND"


def sha256_of(path):
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main():
    if not os.path.isfile(SRC):
        fail("frontpage.png not found next to main.py")
    size = os.path.getsize(SRC)
    if size > MAX_BYTES:
        fail(f"frontpage.png is {size} bytes, over the 1 MiB limit")
    width, height = read_png_size(SRC)
    if (width, height) != (EXPECTED_W, EXPECTED_H):
        fail(f"frontpage.png is {width}x{height}, expected 1024x1024")
    if not has_iend(SRC):
        fail("frontpage.png is truncated (no IEND chunk)")
    os.makedirs(OUT_DIR, exist_ok=True)
    shutil.copyfile(SRC, OUT)
    if sha256_of(SRC) != sha256_of(OUT):
        fail("copy to /output/entry.png is not byte-identical")
    print(f"frontpage.png: {width}x{height}, {size} bytes, "
          f"sha256 {sha256_of(SRC)[:16]}...")
    print(f"wrote {OUT} ({os.path.getsize(OUT)} bytes, byte-identical)")


if __name__ == "__main__":
    main()
