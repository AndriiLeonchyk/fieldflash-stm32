"""The signed container: packing, signing and checking. Mirrors docs/package-format.md.

File = header (signed) | Ed25519 signature (64 bytes) | sections, back to back.
"""
import hashlib
import re
import struct
from dataclasses import dataclass, field

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

MAGIC = b"FFPKG\x1a\r\n"
FORMAT_VERSION = 1
TYPE_PROFILE, TYPE_TIME, TYPE_UPDATE = 1, 2, 3  # TYPE_UPDATE is reserved for the programmer's own firmware

COMMON = struct.Struct("<8sHHIIHH8s")  # magic, format, type, header length, file length, sections, zero, key id
PROFILE = struct.Struct("<32s32s32sIHHIIHH8I32s12s")
SECTION = struct.Struct("<IIII64s")  # type, offset, length, load address, SHA-512
TIME = struct.Struct("<Q8s")  # Unix time in seconds (UTC), zero
PARAM = struct.Struct("<16sf")
SIGNATURE_LEN = 64

SECTION_FIRMWARE, SECTION_PARAMS = 1, 2
METHODS = {"params": 0, "ardupilot": 1, "dfu": 2, "swd": 5}  # 3 (ESC) and 4 (ExpressLRS) are reserved
VEHICLES = {"none": 0, "copter": 1, "plane": 2, "rover": 3}
FLAG_FULL_ERASE = 1

MAX_SECTIONS = 16
MAX_PARAMS = 4096
MAX_FILE = 3 * 1024 * 1024  # the FAT drive of the device is about 4 MB
FLASH_BASE = 0x08000000
MAX_FLASH_KB = 4096
MAX_VERSION = 99_999_999  # room for dates like 20261231; a typing error cannot use up the numbers
MAX_TIME = 0xFFFFFFFF  # the device keeps the time in 32 bits; enough until 2106


class PackageError(Exception):
    """The input or the package breaks a rule; the message is meant for the administrator."""


@dataclass
class Section:
    type: int
    data: bytes
    address: int = 0


@dataclass
class Profile:
    id: str
    name: str
    version: int
    method: str
    vehicle: str = "none"
    firmware_version: str = ""
    full_erase: bool = False
    flash_kb: int = 0
    mcu_id: int = 0
    board_ids: list = field(default_factory=list)
    target_name: str = ""
    sections: list = field(default_factory=list)


def key_id(public_key):
    return hashlib.sha512(public_key.public_bytes(Encoding.Raw, PublicFormat.Raw)).digest()[:8]


def _pack_text(value, size, what):
    if not re.fullmatch(r"[ -~]*", value) or len(value) >= size:
        raise PackageError(f"{what}: at most {size - 1} printable ASCII characters, got {value!r}")
    return value.encode("ascii")


def _unpack_text(raw, what):
    text, _, rest = raw.partition(b"\0")
    if rest.strip(b"\0") or len(text) == len(raw) or not re.fullmatch(rb"[ -~]*", text):
        raise PackageError(f"{what}: broken text field")
    return text.decode("ascii")


def check_profile(p):
    """Rules shared by the builder and the checker, so neither accepts what the other rejects."""
    def need(ok, message):
        if not ok:
            raise PackageError(message)

    need(re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,30}", p.id), "profile id: 1-31 characters of a-z, 0-9, '-' and '_'")
    need(p.name.strip(), "profile name is empty")
    need(1 <= p.version <= MAX_VERSION, f"profile version must be a whole number from 1 to {MAX_VERSION}")
    need(len(p.board_ids) <= 8 and len(set(p.board_ids)) == len(p.board_ids), "board ids: at most 8, no repeats")
    need(all(1 <= b <= 0xFFFFFFFF for b in p.board_ids), "board ids must be positive 32-bit numbers")
    need(0 <= p.flash_kb <= MAX_FLASH_KB, f"flash size must be at most {MAX_FLASH_KB} KB")
    need(0 <= p.mcu_id <= 0xFFF, "MCU id is the 12-bit DEV_ID")
    need(p.target_name == p.target_name.strip(), "target name starts or ends with a space")

    firmware = [s for s in p.sections if s.type == SECTION_FIRMWARE]
    params = [s for s in p.sections if s.type == SECTION_PARAMS]
    need(1 <= len(p.sections) <= MAX_SECTIONS, f"a package holds 1 to {MAX_SECTIONS} sections")
    need(p.sections == firmware + params and len(params) <= 1, "sections: firmware first, then at most one of parameters")
    need(all(s.data and len(s.data) % 4 == 0 for s in p.sections), "every section must be a non-empty multiple of 4 bytes")

    if p.method in ("ardupilot", "params"):
        need(p.vehicle != "none", f"method {p.method!r} needs the vehicle type")
        need(not p.full_erase and not p.flash_kb and not p.mcu_id and not p.target_name,
             f"flash size, MCU id, target name and full erase do not apply to method {p.method!r}")
        need(all(s.address == 0 for s in p.sections), f"method {p.method!r} has no load addresses")
        if p.method == "ardupilot":
            need(len(firmware) == 1 and p.board_ids, "method 'ardupilot' needs one image and a board id")
        else:
            need(not firmware and params, "method 'params' carries parameters only")
    else:
        need(firmware and not params, f"method {p.method!r} carries firmware only: parameters go over MAVLink")
        need(p.vehicle == "none" and not p.board_ids, f"vehicle and board ids do not apply to method {p.method!r}")
        need(p.flash_kb, f"method {p.method!r} needs the flash size of the target")
        need(p.target_name if p.method == "dfu" else p.mcu_id,
             "method 'dfu' needs the target name" if p.method == "dfu" else "method 'swd' needs the MCU id")
        end = FLASH_BASE
        for s in firmware:
            need(s.address % 4 == 0 and s.address >= end, "firmware sections must be aligned, in order, without overlap, "
                                                          "and start inside the main flash")
            end = s.address + len(s.data)
        need(not p.full_erase or firmware[0].address == FLASH_BASE,
             "full erase with an image that does not start at 0x08000000 would leave the target without a start-up code")
        need(end <= FLASH_BASE + p.flash_kb * 1024, "firmware does not fit in the main flash of the target")
    for s in params:
        parse_params(s.data)


def parse_params(data):
    if len(data) % PARAM.size or len(data) > MAX_PARAMS * PARAM.size:
        raise PackageError("parameter section has a wrong length")
    result = {}
    for raw, value in PARAM.iter_unpack(data):
        name = raw.rstrip(b"\0")
        if not re.fullmatch(rb"[A-Z][A-Z0-9_]*", name) or name.decode() in result:
            raise PackageError(f"parameter section: bad or repeated name {name!r}")
        if value != value or value in (float("inf"), float("-inf")):
            raise PackageError(f"parameter {name.decode()} is not a finite number")
        result[name.decode()] = value
    return result


def _sign(kind, body, sections, private_key):
    header_len = COMMON.size + len(body) + SECTION.size * len(sections)
    offset = header_len + SIGNATURE_LEN
    table = b""
    for s in sections:
        table += SECTION.pack(s.type, offset, len(s.data), s.address, hashlib.sha512(s.data).digest())
        offset += len(s.data)
    if offset > MAX_FILE:
        raise PackageError(f"package is {offset} bytes, the limit is {MAX_FILE}")
    header = COMMON.pack(MAGIC, FORMAT_VERSION, kind, header_len, offset, len(sections), 0,
                         key_id(private_key.public_key())) + body + table
    return header + private_key.sign(header) + b"".join(s.data for s in sections)


def build_profile(p, private_key):
    check_profile(p)
    body = PROFILE.pack(
        _pack_text(p.id, 32, "profile id"), _pack_text(p.name, 32, "profile name"),
        _pack_text(p.firmware_version, 32, "firmware version"), p.version,
        METHODS[p.method], VEHICLES[p.vehicle], FLAG_FULL_ERASE if p.full_erase else 0, p.flash_kb,
        p.mcu_id, len(p.board_ids), *(p.board_ids + [0] * 8)[:8],
        _pack_text(p.target_name, 32, "target name"), b"")
    return _sign(TYPE_PROFILE, body, p.sections, private_key)


def build_time(seconds, private_key):
    if not 0 < seconds <= MAX_TIME:
        raise PackageError("time is out of range")
    return _sign(TYPE_TIME, TIME.pack(seconds, b""), [], private_key)


def _name_of(table, value, what):
    for name, number in table.items():
        if number == value:
            return name
    raise PackageError(f"unknown {what} {value}")


def load(data, public_key):
    """Check a file in the order the device does; return a Profile or the time in seconds."""
    if len(data) < COMMON.size or not data.startswith(MAGIC):
        raise PackageError("not a FieldFlash file")
    _, version, kind, header_len, file_len, count, zero, signer = COMMON.unpack_from(data)
    if version != FORMAT_VERSION:
        raise PackageError(f"unsupported format version {version}")
    body = {TYPE_PROFILE: PROFILE, TYPE_TIME: TIME}.get(kind)
    if body is None:
        raise PackageError(f"unsupported file type {kind}")
    if count > MAX_SECTIONS or header_len != COMMON.size + body.size + SECTION.size * count:
        raise PackageError("wrong header length")
    if file_len != len(data) or file_len > MAX_FILE or file_len < header_len + SIGNATURE_LEN:
        raise PackageError("wrong file length: the file is cut short or has extra data")
    if signer != key_id(public_key):
        raise PackageError(f"signed with another key ({signer.hex()})")
    try:
        public_key.verify(data[header_len:header_len + SIGNATURE_LEN], data[:header_len])
    except InvalidSignature:
        raise PackageError("bad signature") from None

    # Only now is anything in the header worth trusting.
    if zero:
        raise PackageError("reserved field is not zero")
    sections, offset = [], header_len + SIGNATURE_LEN
    for i in range(count):
        s_type, s_offset, length, address, digest = SECTION.unpack_from(
            data, COMMON.size + body.size + i * SECTION.size)
        if s_type not in (SECTION_FIRMWARE, SECTION_PARAMS) or s_offset != offset or length > file_len - offset:
            raise PackageError(f"section {i + 1}: wrong type, offset or length")
        content = data[offset:offset + length]
        if hashlib.sha512(content).digest() != digest:
            raise PackageError(f"section {i + 1}: contents are damaged")
        sections.append(Section(s_type, content, address))
        offset += length
    if offset != file_len:
        raise PackageError("extra data after the last section")

    fields = body.unpack_from(data, COMMON.size)
    if any(fields[-1]):
        raise PackageError("reserved field is not zero")
    if kind == TYPE_TIME:
        if count or not 0 < fields[0] <= MAX_TIME:
            raise PackageError("broken time file")
        return fields[0]
    p_id, name, fw, p_version, method, vehicle, flags, flash_kb, mcu, n_ids, *ids, target, _ = fields
    if flags & ~FLAG_FULL_ERASE or n_ids > 8 or any(ids[n_ids:]):
        raise PackageError("unknown flags or broken board id list")
    p = Profile(_unpack_text(p_id, "profile id"), _unpack_text(name, "profile name"), p_version,
                _name_of(METHODS, method, "method"), _name_of(VEHICLES, vehicle, "vehicle"),
                _unpack_text(fw, "firmware version"), bool(flags & FLAG_FULL_ERASE), flash_kb, mcu,
                ids[:n_ids], _unpack_text(target, "target name"), sections)
    check_profile(p)
    return p
