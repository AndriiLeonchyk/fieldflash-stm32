"""Turn firmware and parameter files into plain data, so that the device never has to parse them."""
import base64
import json
import math
import re
import struct
import zlib

from .format import FLASH_BASE, MAX_FILE, MAX_FLASH_KB, MAX_PARAMS, PARAM, PackageError

# Shorter gaps in a .hex are filled with 0xFF. The limit is low on purpose: such a gap must
# never cover a whole flash page, and pages of some STM32 families are small. Longer ones stay gaps: in Betaflight images the sector between two parts
# holds the saved settings, and writing it would destroy them.
SMALL_GAP = 128

BANNERS = {"copter": b"ArduCopter V", "plane": b"ArduPlane V", "rover": b"ArduRover V"}

# Values measured on one particular vehicle; copying them to another one makes it fly or drive worse.
PER_VEHICLE = re.compile(r"COMPASS_(OFS|DIA|ODI|SCALE|DEV_ID|PRIO|MOT\d?_)|INS\d?_(ACC|GYR)\w*(OFFS|SCAL|ID)|"
                         r"AHRS_TRIM|BARO\d?_GND_PRESS|STAT_")


def pad4(data):
    return data + b"\xff" * (-len(data) % 4)


def _inflate(text, size, what):
    try:
        unpacker = zlib.decompressobj()
        data = unpacker.decompress(base64.b64decode(text, validate=True), MAX_FILE + 1)
    except (ValueError, TypeError, zlib.error) as e:
        raise PackageError(f".apj: cannot unpack the {what}: {e}") from None
    if not unpacker.eof or len(data) != size:
        raise PackageError(f".apj: the {what} is damaged or its size does not match the description")
    return data


def read_apj(raw, vehicle):
    """Return (image, board id)."""
    try:
        d = json.loads(raw)
    except (ValueError, RecursionError) as e:
        raise PackageError(f".apj: not valid JSON: {e}") from None
    if not isinstance(d, dict) or d.get("magic") != "APJFWv1":
        raise PackageError(".apj: magic 'APJFWv1' not found")
    board, size = d.get("board_id"), d.get("image_size")
    if type(board) is not int or type(size) is not int or size <= 0:
        raise PackageError(".apj: board_id or image_size is missing")
    if d.get("extf_image_size"):
        raise PackageError(".apj: this firmware also needs external flash, which is not supported yet")
    image = _inflate(d.get("image"), size, "image")
    limit = d.get("image_maxsize")
    if type(limit) is int and 0 < limit < size:
        raise PackageError(".apj: the image is larger than the flash of the board")
    found = [name for name, banner in BANNERS.items() if banner in image]
    if found and vehicle not in found:
        raise PackageError(f".apj: this is firmware for {'/'.join(found)}, but the manifest says {vehicle}")
    return pad4(image), board


def read_hex(raw):
    """Return [(address, data)], sorted, with an entry for every separate part of the image."""
    chunks, base, ended = [], 0, False
    try:
        lines = raw.decode("ascii").split()
    except UnicodeDecodeError:
        raise PackageError(".hex: not a text file") from None
    for n, line in enumerate(lines, 1):
        try:
            record = bytes.fromhex(line[1:]) if line.startswith(":") else b""
        except ValueError:
            record = b""
        if ended or len(record) < 5 or record[0] != len(record) - 5 or sum(record) & 0xFF:
            raise PackageError(f".hex: record {n} is damaged")
        offset, kind, data = int.from_bytes(record[1:3], "big"), record[3], record[4:-1]
        if kind == 0 and data:
            if offset + len(data) > 0x10000:
                raise PackageError(f".hex: record {n} crosses a 64 KB boundary")
            chunks.append((base + offset, data))
        elif kind == 1 and not data:
            ended = True
        elif kind in (2, 4) and len(data) == 2:
            base = int.from_bytes(data, "big") << (4 if kind == 2 else 16)
        elif kind not in (3, 5):  # start addresses are not needed: the target starts from its vector table
            raise PackageError(f".hex: record {n} has an unknown type")
    if not ended or not chunks:
        raise PackageError(".hex: the file is empty or cut short")

    chunks.sort(key=lambda c: c[0])
    if chunks[0][0] < FLASH_BASE or chunks[-1][0] + len(chunks[-1][1]) > FLASH_BASE + MAX_FLASH_KB * 1024:
        raise PackageError(".hex: data outside the main flash (option bytes must never be in a package)")
    parts = []
    for address, data in chunks:
        if parts:
            start, body = parts[-1]
            gap = address - start - len(body)
            if gap < 0:
                raise PackageError(f".hex: overlapping data at 0x{address:08x}")
            if gap < SMALL_GAP:
                body += b"\xff" * gap + data
                continue
        lead = address % 4
        parts.append((address - lead, bytearray(b"\xff" * lead + data)))
    return [(address, pad4(bytes(body))) for address, body in parts]


def read_params(raw):
    """Return (packed records, names that look like per-vehicle calibration)."""
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise PackageError(".param: not a text file") from None
    values = {}
    for n, line in enumerate(text.splitlines(), 1):
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        tokens = re.split(r"[,=\s]+", line)
        if len(tokens) != 2:
            raise PackageError(f".param: line {n}: expected 'NAME,VALUE', got {line!r}")
        name, number = tokens
        if not re.fullmatch(r"[A-Z][A-Z0-9_]{0,15}", name) or name in values:
            raise PackageError(f".param: line {n}: bad or repeated name {name!r}")
        try:
            if not re.fullmatch(r"[-+]?(\d+\.?\d*|\.\d+)([eE][-+]?\d+)?", number):
                raise ValueError
            packed = struct.unpack("<f", struct.pack("<f", float(number)))[0]
        except (ValueError, OverflowError):
            raise PackageError(f".param: line {n}: {number!r} is not a usable number") from None
        if not math.isfinite(packed) or (packed == 0 and float(number) != 0) or (float(number).is_integer() and packed != float(number)):
            raise PackageError(f".param: line {n}: {number} does not fit a 32-bit float")
        values[name] = packed
    if not 0 < len(values) <= MAX_PARAMS:
        raise PackageError(f".param: 1 to {MAX_PARAMS} parameters expected, got {len(values)}")
    return (b"".join(PARAM.pack(k.encode(), v) for k, v in values.items()),
            [k for k in values if PER_VEHICLE.match(k)])
