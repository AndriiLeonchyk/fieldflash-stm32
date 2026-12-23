"""Command line: python -m fieldflash_pkg {keygen,build,time,verify} ..."""
import argparse
import sys
import time
from datetime import datetime, timezone
from getpass import getpass
from pathlib import Path

from . import keys
from .format import (SECTION_FIRMWARE, PackageError, Profile, build_profile, build_time, key_id, load, parse_params)
from .manifest import load_manifest


def describe(item):
    if not isinstance(item, Profile):
        return f"time file: {datetime.fromtimestamp(item, timezone.utc):%Y-%m-%d %H:%M:%S} UTC"
    lines = [f"profile {item.id}, version {item.version}: {item.name}",
             f"  method {item.method}, vehicle {item.vehicle}, firmware version {item.firmware_version or '-'}"]
    if item.board_ids:
        lines.append("  board ids " + ", ".join(map(str, item.board_ids)))
    if item.flash_kb:
        lines.append(f"  target {item.target_name or '-'}, MCU id 0x{item.mcu_id:03x}, flash {item.flash_kb} KB, "
                     f"{'full erase' if item.full_erase else 'keeps other sectors'}")
    for s in item.sections:
        lines.append(f"  firmware {len(s.data)} bytes at 0x{s.address:08x}" if s.type == SECTION_FIRMWARE
                     else f"  {len(parse_params(s.data))} parameters")
    return "\n".join(lines)


def save(path, data, public_key, overwrite=False):
    load(data, public_key)  # never hand out a file that the device would reject
    try:
        f = open(path, "wb" if overwrite else "xb")
    except FileExistsError:
        raise PackageError(f"{path} already exists") from None
    except (OSError, ValueError) as e:
        raise PackageError(f"cannot write {path}: {getattr(e, 'strerror', None) or e}") from None
    try:
        with f:
            f.write(data)
    except OSError as e:
        Path(path).unlink(missing_ok=True)
        raise PackageError(f"cannot write {path}: {e.strerror}") from None


def main(argv=None):
    parser = argparse.ArgumentParser(prog="fieldflash_pkg", description="Build and check signed FieldFlash packages.")
    sub = parser.add_subparsers(dest="command", required=True)
    c = sub.add_parser("keygen", help="create the administrator's key pair")
    c.add_argument("folder", nargs="?", default="keys")
    c = sub.add_parser("build", help="build and sign a profile from a manifest")
    c.add_argument("manifest")
    c.add_argument("-k", "--key", required=True, help="private key (admin.key)")
    c.add_argument("-o", "--output", help="default: <id>-<version>.pkg")
    c = sub.add_parser("time", help="write a signed time file; do it right before copying it to the device")
    c.add_argument("-k", "--key", required=True)
    c.add_argument("-o", "--output", default="TIME.SIG")
    c = sub.add_parser("verify", help="check a file the way the device does and show what is in it")
    c.add_argument("file")
    c.add_argument("-p", "--public", required=True, help="public key (admin.pub)")
    a = parser.parse_args(argv)
    try:
        if a.command == "keygen":
            password = getpass("New password for the private key: ")
            if password != getpass("Repeat the password: "):
                raise PackageError("the passwords differ")
            public, private_only = keys.keygen(a.folder, password)
            if not private_only:
                print("warning: could not limit access to admin.key; other users of this PC may be able to read it",
                      file=sys.stderr)
            print(f"key {key_id(public).hex()} written to {a.folder}\n"
                  "Back up admin.key and its password. Give public_key.h to the firmware build. Never share admin.key.")
        elif a.command == "verify":
            public = keys.load_public(a.public)
            if key_id(public) == keys.TEST_KEY_ID:
                print("warning: this is the public test key; the signature proves nothing", file=sys.stderr)
            try:
                data = Path(a.file).read_bytes()
            except OSError as e:
                raise PackageError(f"cannot read {a.file}: {e.strerror}") from None
            print("signature OK\n" + describe(load(data, public)))
        else:
            warnings, profile = [], None
            if a.command == "build":
                profile, warnings = load_manifest(a.manifest)
            else:
                print(f"time to sign: {datetime.now().astimezone():%Y-%m-%d %H:%M %z}. Stop with Ctrl+C if it is wrong.")
            private = keys.load_private(a.key, getpass("Password of the private key: "))
            data = build_profile(profile, private) if profile else build_time(int(time.time()), private)
            output = a.output or f"{profile.id}-{profile.version}.pkg"
            save(output, data, private.public_key(), overwrite=a.command == "time")
            for w in warnings:
                print("warning: " + w, file=sys.stderr)
            print(f"{output}: {len(data)} bytes\n" + describe(load(data, private.public_key())))
    except PackageError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("stopped", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
