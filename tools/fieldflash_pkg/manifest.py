"""Read a TOML manifest and the files it names."""
import tomllib
from pathlib import Path

from .format import (METHODS, SECTION_FIRMWARE, SECTION_PARAMS, VEHICLES, PackageError, Profile, Section)
from .inputs import pad4, read_apj, read_hex, read_params

KEYS = {
    "profile": {"id": str, "name": str, "version": int, "firmware_version": str, "method": str, "vehicle": str},
    "target": {"board_ids": list, "name": str, "flash_kb": int, "mcu_id": int},
    "firmware": {"file": str, "address": int, "full_erase": bool},
    "parameters": {"file": str},
}


def _read(folder, table, section):
    if "file" not in table:
        raise PackageError(f"manifest: [{section}] needs 'file'")
    path = folder / table["file"]
    try:
        return path.suffix.lower(), path.read_bytes()
    except (OSError, ValueError) as e:
        raise PackageError(f"cannot read {path}: {getattr(e, 'strerror', None) or e}") from None


def load_manifest(path):
    """Return (Profile, warnings). File names in the manifest are relative to the manifest."""
    path = Path(path)
    try:
        m = tomllib.loads(path.read_text(encoding="utf-8-sig"))
    except OSError as e:
        raise PackageError(f"cannot read {path}: {e.strerror}") from None
    except (ValueError, RecursionError) as e:
        raise PackageError(f"manifest: {e}") from None
    for section, table in m.items():
        if section not in KEYS or not isinstance(table, dict):
            raise PackageError(f"manifest: unknown section {section!r}")
        for key, value in table.items():
            if key not in KEYS[section]:
                raise PackageError(f"manifest: unknown key {key!r} in [{section}]")
            if type(value) is not KEYS[section][key]:
                raise PackageError(f"manifest: [{section}] {key} must be of type {KEYS[section][key].__name__}")

    info, target, fw = m.get("profile", {}), m.get("target", {}), m.get("firmware")
    for key in ("id", "name", "version", "method"):
        if key not in info:
            raise PackageError(f"manifest: [profile] needs {key!r}")
    if any(type(b) is not int for b in target.get("board_ids", [])):
        raise PackageError("manifest: board_ids must be whole numbers")
    p = Profile(info["id"], info["name"], info["version"], info["method"], info.get("vehicle", "none"),
                info.get("firmware_version", ""), False, target.get("flash_kb", 0), target.get("mcu_id", 0),
                list(target.get("board_ids", [])), target.get("name", ""))
    if p.method not in METHODS:
        raise PackageError(f"manifest: method must be one of {', '.join(METHODS)}")
    if p.vehicle not in VEHICLES:
        raise PackageError(f"manifest: vehicle must be one of {', '.join(VEHICLES)}")

    warnings = []
    if fw is not None:
        suffix, raw = _read(path.parent, fw, "firmware")
        if (suffix == ".apj") != (p.method == "ardupilot"):
            raise PackageError("method 'ardupilot' takes an .apj file, the other methods take .hex or .bin")
        if (suffix == ".bin") != ("address" in fw):
            raise PackageError("'address' is required for a .bin file and not allowed for the others")
        if suffix == ".apj":
            image, board = read_apj(raw, p.vehicle)
            if p.board_ids and board not in p.board_ids:
                raise PackageError(f"the firmware is for board id {board}, which is not in board_ids")
            p.board_ids = p.board_ids or [board]
            if len(p.board_ids) > 1:
                warnings.append(f"the firmware was built for board id {board}; board_ids also allows it on "
                                + ", ".join(str(b) for b in p.board_ids if b != board))
            parts = [(0, image)]
        elif suffix == ".hex":
            parts = read_hex(raw)
        elif suffix == ".bin":
            parts = [(fw["address"], pad4(raw))]
        else:
            raise PackageError(f"unknown firmware file type {suffix!r}")
        p.sections += [Section(SECTION_FIRMWARE, data, address) for address, data in parts]
        if p.method in ("dfu", "swd") and "full_erase" not in fw:
            raise PackageError("manifest: [firmware] needs full_erase = true (also wipes the settings saved on the "
                               "target) or false (keeps them)")
        p.full_erase = fw.get("full_erase", False)
    if "parameters" in m:
        data, suspicious = read_params(_read(path.parent, m["parameters"], "parameters")[1])
        p.sections.append(Section(SECTION_PARAMS, data))
        if suspicious:
            warnings.append("these parameters look like the calibration of one particular vehicle and should not "
                            "go to others: " + ", ".join(suspicious))
    return p, warnings
