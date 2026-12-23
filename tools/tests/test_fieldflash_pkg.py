"""Run from tools/: python -m unittest"""
import base64
import contextlib
import hashlib
import io
import json
import os
import shutil
import struct
import subprocess
import tempfile
import unittest
import zlib
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from fieldflash_pkg import format as fmt
from fieldflash_pkg import keys
from fieldflash_pkg.__main__ import main
from fieldflash_pkg.format import PackageError, Profile, Section, build_profile, build_time, load
from fieldflash_pkg.inputs import read_apj, read_hex, read_params
from fieldflash_pkg.manifest import load_manifest
from tests.make_vectors import FOLDER, TEST_KEY, params, pattern, vectors

PUBLIC = TEST_KEY.public_key()


def record(kind, offset, data):
    raw = bytes([len(data)]) + struct.pack(">HB", offset, kind) + data
    return ":" + (raw + bytes([-sum(raw) & 0xFF])).hex().upper()


def ihex(*parts):
    lines = []
    for address, data in parts:
        for i in range(0, len(data), 16):
            lines += [record(4, 0, struct.pack(">H", (address + i) >> 16)), record(0, (address + i) & 0xFFFF, data[i:i + 16])]
    return "\n".join(lines + [record(1, 0, b"")]).encode()


def apj(raw=b"ArduCopter V4.6.0\0" + bytes(9), **changes):
    d = {"magic": "APJFWv1", "board_id": 9, "image": base64.b64encode(zlib.compress(raw)).decode(),
         "image_size": len(raw), "extf_image_size": 0, "image_maxsize": 1 << 20}
    d.update(changes)
    return json.dumps(d).encode()


def resign(data, edit):
    """Change the header and sign it again: a valid signature over wrong contents."""
    n = struct.unpack_from("<I", data, 12)[0]
    header = bytearray(data[:n])
    edit(header)
    return bytes(header) + TEST_KEY.sign(bytes(header)) + data[n + 64:]


class Format(unittest.TestCase):
    def test_vectors_match_the_files(self):
        for name, data in vectors().items():
            self.assertEqual((FOLDER / name).read_bytes(), data, name)

    def test_round_trip(self):
        p = load(vectors()["copter.pkg"], PUBLIC)
        self.assertEqual((p.id, p.version, p.method, p.vehicle, p.board_ids), ("test-copter", 3, "ardupilot", "copter", [9, 1013]))
        self.assertEqual(p.sections[0].data, pattern(1000, 1))
        self.assertEqual(build_profile(p, TEST_KEY), vectors()["copter.pkg"])
        self.assertEqual(load(vectors()["time.sig"], PUBLIC), 1798761600)

    def test_every_damaged_byte_is_caught(self):
        for name in ("rover_params.pkg", "fpv.pkg", "time.sig"):
            data = vectors()[name]
            for i in range(len(data)):
                bad = bytearray(data)
                bad[i] ^= 1 << (i % 8)
                with self.assertRaises(PackageError, msg=f"{name} byte {i}"):
                    load(bytes(bad), PUBLIC)

    def test_every_length_is_checked(self):
        data = vectors()["rover_params.pkg"]
        for n in range(len(data)):
            with self.assertRaises(PackageError):
                load(data[:n], PUBLIC)
        with self.assertRaises(PackageError):
            load(data + b"\0", PUBLIC)

    def test_other_key(self):
        with self.assertRaisesRegex(PackageError, "another key"):
            load(vectors()["copter.pkg"], Ed25519PrivateKey.generate().public_key())

    def test_type_cannot_be_swapped(self):
        for name, kind in (("time.sig", 1), ("rover_params.pkg", 2), ("rover_params.pkg", 3)):
            with self.assertRaises(PackageError):
                load(resign(vectors()[name], lambda h: struct.pack_into("<H", h, 10, kind)), PUBLIC)

    def rejects(self, message, call, *args):
        with self.assertRaisesRegex(PackageError, message, msg=message):
            call(*args)

    def test_signed_but_wrong_header(self):
        data, table = vectors()["fpv.pkg"], 32 + 192
        for message, at, code, value in (
                ("reserved", 22, "<H", 1), ("reserved", 212, "<B", 1), ("unknown method", 132, "<H", 3),
                ("unknown vehicle", 134, "<H", 9), ("unknown flags", 136, "<I", 2), ("version must", 128, "<I", 0),
                ("board id list", 148, "<I", 5), ("board id list", 146, "<H", 9), ("wrong type, offset", table, "<I", 7),
                ("wrong type, offset", table + 4, "<I", 0), ("wrong type, offset", table + 8, "<I", 0xFFFFFFFC),
                ("without overlap", table + 12, "<I", 0x1FFFC000),
                ("without overlap", table + 80 + 12, "<I", 0x08000100), ("profile id: broken", 32, "<B", 0xFF),
                ("target name: broken", 180, "32s", b"A\0B"), ("target name: broken", 180, "32s", b"A" * 32)):
            bad = resign(data, lambda h: struct.pack_into(code, h, at, value))
            self.rejects(message, load, bad, PUBLIC)
        rover = vectors()["rover_params.pkg"]
        digest = hashlib.sha512(rover[-40:-20]).digest()
        shorter = resign(rover, lambda h: struct.pack_into("<I4x64s", h, table + 8, 20, digest))
        self.rejects("extra data after", load, shorter, PUBLIC)
        for seconds in (0, 1 << 32):
            bad = resign(vectors()["time.sig"], lambda h: struct.pack_into("<Q", h, 32, seconds))
            self.rejects("broken time file", load, bad, PUBLIC)

    def test_size_limit(self):
        big = Profile("a", "A", 1, "ardupilot", "copter", board_ids=[9], sections=[Section(1, bytes(fmt.MAX_FILE))])
        self.rejects("the limit is", build_profile, big, TEST_KEY)
        data = vectors()["copter.pkg"]
        with patch.object(fmt, "MAX_FILE", 1000):
            self.rejects("wrong file length", load, data, PUBLIC)

    def test_profile_rules(self):
        copter, fpv, rover = (load(vectors()[n], PUBLIC) for n in ("copter.pkg", "fpv.pkg", "rover_params.pkg"))
        image, par = copter.sections
        low, high = fpv.sections
        for base, message, change in (
                (fpv, "profile id", {"id": "Bad Id"}), (fpv, "profile id", {"id": "-a"}), (fpv, "profile id", {"id": "a" * 32}),
                (fpv, "name is empty", {"name": " "}), (fpv, "printable ASCII", {"name": "x" * 32}),
                (fpv, "printable ASCII", {"name": "Дрон"}), (fpv, "version must", {"version": 0}),
                (fpv, "version must", {"version": fmt.MAX_VERSION + 1}), (fpv, "holds 1 to 16", {"sections": []}),
                (fpv, "holds 1 to 16", {"sections": [low] * 17}), (fpv, "multiple of 4", {"sections": [Section(1, b"123", low.address)]}),
                (fpv, "flash size must", {"flash_kb": 8192}), (fpv, "needs the flash size", {"flash_kb": 0}),
                (fpv, "does not fit", {"flash_kb": 32}), (fpv, "needs the target name", {"target_name": ""}),
                (fpv, "with a space", {"target_name": " "}), (fpv, "12-bit", {"mcu_id": 0x1000}),
                (fpv, "firmware only", {"sections": [low, par]}), (fpv, "without overlap", {"sections": [high, low]}),
                (fpv, "start-up code", {"sections": [high], "full_erase": True}), (fpv, "do not apply", {"vehicle": "copter"}),
                (fpv, "do not apply", {"board_ids": [9]}), (fpv, "needs the MCU id", {"method": "swd"}),
                (copter, "at most 8", {"board_ids": list(range(1, 10))}), (copter, "no repeats", {"board_ids": [9, 9]}),
                (copter, "positive", {"board_ids": [0]}), (copter, "a board id", {"board_ids": []}),
                (copter, "one image", {"sections": [image, image]}), (copter, "one image", {"sections": [par]}),
                (copter, "firmware first", {"sections": [par, image]}), (copter, "at most one", {"sections": [image, par, par]}),
                (copter, "vehicle type", {"vehicle": "none"}), (copter, "do not apply", {"flash_kb": 1024}),
                (copter, "do not apply", {"full_erase": True}), (copter, "no load addresses", {"sections": [replace(image, address=4)]}),
                (rover, "parameters only", {"sections": [image]}), (rover, "vehicle type", {"vehicle": "none"}),
                (rover, "wrong length", {"sections": [Section(2, bytes(24))]}),
                (rover, "bad or repeated", {"sections": [Section(2, par.data[:20] * 2)]}),
                (rover, "not a finite", {"sections": [params(A=float("inf"))]}),
                (rover, "not a finite", {"sections": [params(A=float("nan"))]})):
            self.rejects(message, build_profile, replace(base, **change), TEST_KEY)

    def test_swd(self):
        p = Profile("blue-pill", "Blue Pill", 1, "swd", flash_kb=64, mcu_id=0x410, full_erase=True,
                    sections=[Section(1, pattern(64, 1), fmt.FLASH_BASE)])
        self.assertEqual(load(build_profile(p, TEST_KEY), PUBLIC), p)

    @unittest.skipUnless(shutil.which("openssl"), "OpenSSL is not installed")
    def test_signature_with_openssl(self):
        data = vectors()["copter.pkg"]
        n = struct.unpack_from("<I", data, 12)[0]
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "header").write_bytes(data[:n])
            (Path(tmp) / "sig").write_bytes(data[n:n + 64])
            (Path(tmp) / "key.pub").write_bytes(vectors()["test_key.pub"])
            r = subprocess.run(["openssl", "pkeyutl", "-verify", "-pubin", "-inkey", "key.pub", "-rawin", "-in", "header",
                                "-sigfile", "sig"], cwd=tmp, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


class Inputs(unittest.TestCase):
    def test_apj(self):
        image, board = read_apj(apj(), "copter")
        self.assertEqual((image, board), (b"ArduCopter V4.6.0\0" + bytes(9) + b"\xff", 9))
        for bad in (b"{", b"[" * 200000, b"[]", apj(magic="x"), apj(image_size=5), apj(board_id="9"), apj(extf_image_size=4), apj(image="@@"),
                    apj(image_maxsize=3), apj(image=None), apj(image=base64.b64encode(zlib.compress(bytes(27))[:-3]).decode())):
            with self.assertRaises(PackageError, msg=bad[:60]):
                read_apj(bad, "copter")
        with self.assertRaisesRegex(PackageError, "firmware for copter"):
            read_apj(apj(), "plane")

    def test_apj_unpacking_is_bounded(self):
        with patch("fieldflash_pkg.inputs.MAX_FILE", 1000), self.assertRaisesRegex(PackageError, "damaged"):
            read_apj(apj(bytes(5000)), "copter")

    def test_hex_keeps_the_settings_gap(self):
        first, second = pattern(100, 1), pattern(70000, 2)
        self.assertEqual(read_hex(ihex((0x08008000, second), (0x08000000, first))),
                         [(0x08000000, first), (0x08008000, second)])

    def test_hex_small_gaps_and_alignment(self):
        self.assertEqual(read_hex(ihex((0x08000002, b"ab"), (0x0800000A, b"c"))),
                         [(0x08000000, b"\xff\xffab\xff\xff\xff\xff\xff\xffc\xff")])
        self.assertEqual(len(read_hex(ihex((0x08000000, bytes(4)), (0x08000083, b"x")))), 1)
        self.assertEqual(len(read_hex(ihex((0x08000000, bytes(4)), (0x08000084, b"x")))), 2)

    def test_hex_rejects(self):
        good = ihex((0x08000000, bytes(32)))
        for bad in (b"", b"hello", b"\xff", good[:-13], good.replace(b":10", b":11", 1), good + b"\n" + good,
                    ihex((0x08000000, bytes(16)), (0x08000008, bytes(16))), ihex((0x1FFFC000, bytes(16))),
                    ihex((0x07FFFFF0, bytes(32))), record(1, 0, b"").encode()):
            with self.assertRaises(PackageError, msg=bad[:40]):
                read_hex(bad)

    def test_params(self):
        data, suspicious = read_params("\ufeff# note\nARMING_CHECK,1\r\nATC_RAT_RLL_P 0.135 # x\nCOMPASS_OFS_X\t-3e1\n".encode())
        self.assertEqual(fmt.parse_params(data), {"ARMING_CHECK": 1, "ATC_RAT_RLL_P": struct.unpack("<f", struct.pack("<f", .135))[0],
                                                  "COMPASS_OFS_X": -30})
        self.assertEqual(suspicious, ["COMPASS_OFS_X"])
        for bad in ("", "A", "A,1,2", "1\t1\tA\t1\t9", "a,1", "A,1\nA,2", "A,nan", "A,inf", "A,1e99", "A,1e-50", "A,16777217", "A,0x10", "A,1_0",
                    "A" * 17 + ",1", "A,1 @READONLY"):
            with self.assertRaises(PackageError, msg=bad):
                read_params(bad.encode())


class CommandLine(unittest.TestCase):
    PASSWORD = "correct horse battery"

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def run_tool(self, *args, password=PASSWORD):
        out = io.StringIO()
        with patch("fieldflash_pkg.__main__.getpass", return_value=password), contextlib.redirect_stdout(out), \
                contextlib.redirect_stderr(out):
            code = main([str(a) for a in args])
        return code, out.getvalue()

    def write(self, manifest, **files):
        (self.dir / "m.toml").write_text(manifest, encoding="utf-8")
        for name, data in files.items():
            (self.dir / name.replace("_", ".")).write_bytes(data)
        return self.dir / "m.toml"

    COPTER = ('[profile]\nid="c1"\nname="Copter"\nversion=2\nmethod="ardupilot"\nvehicle="copter"\n'
              '[firmware]\nfile="a.apj"\n[parameters]\nfile="a.param"\n')
    FPV = ('[profile]\nid="f1"\nname="FPV"\nversion=1\nmethod="dfu"\n[target]\nname="STM32F405"\nflash_kb=1024\n'
           '[firmware]\nfile="a.hex"\nfull_erase=true\n')

    def test_whole_cycle(self):
        k = self.dir / "keys"
        self.assertEqual(self.run_tool("keygen", k)[0], 0)
        self.assertIn(b"ENCRYPTED", (k / "admin.key").read_bytes())
        if os.name == "nt":
            access = subprocess.run(["icacls", str(k / "admin.key")], capture_output=True).stdout
            self.assertEqual(access.count(b":("), 1, access)  # one entry: the current user
        self.assertIn("overwritten", self.run_tool("keygen", k)[1])
        m = self.write(self.COPTER, a_apj=apj(), a_param=b"ARMING_CHECK,1\nCOMPASS_OFS_X,5\n")
        pkg = self.dir / "c.pkg"
        code, out = self.run_tool("build", m, "-k", k / "admin.key", "-o", pkg)
        self.assertEqual(code, 0, out)
        self.assertIn("COMPASS_OFS_X", out)
        code, out = self.run_tool("verify", pkg, "-p", k / "admin.pub")
        self.assertEqual(code, 0, out)
        self.assertIn("board ids 9", out)
        self.assertEqual(self.run_tool("build", m, "-k", k / "admin.key", "-o", pkg)[0], 1)  # does not overwrite
        self.assertEqual(self.run_tool("time", "-k", k / "admin.key", "-o", self.dir / "T.SIG")[0], 0)
        self.assertEqual(self.run_tool("time", "-k", k / "admin.key", "-o", self.dir / "T.SIG")[0], 0)  # may overwrite
        self.assertIn("UTC", self.run_tool("verify", self.dir / "T.SIG", "-p", k / "admin.pub")[1])
        self.assertIn("wrong password", self.run_tool("time", "-k", k / "admin.key", password="x")[1])
        self.assertNotIn(str(self.dir).encode(), pkg.read_bytes())

    def test_failed_write_leaves_nothing(self):
        with patch.object(Path, "write_bytes", side_effect=OSError(28, "No space left")):
            self.assertIn("No space left", self.run_tool("keygen", self.dir / "k")[1])
        self.assertEqual(list((self.dir / "k").iterdir()), [])
        (self.dir / "file").write_bytes(b"")
        self.assertEqual(self.run_tool("keygen", self.dir / "file")[0], 1)

    def test_short_password(self):
        self.assertEqual(self.run_tool("keygen", self.dir / "k", password="short")[0], 1)
        self.assertFalse((self.dir / "k").exists())

    def test_test_key_is_refused(self):
        path = self.dir / "t.key"
        path.write_bytes(keys.encrypt_private(TEST_KEY, "p"))
        with self.assertRaisesRegex(PackageError, "test key"):
            keys.load_private(path, "p")

    def test_manifests(self):
        files = {"a_apj": apj(), "a_param": b"A,1\n", "a_hex": ihex((0x08000000, bytes(64))), "a_bin": bytes(5)}
        self.assertEqual(load_manifest(self.write(self.COPTER, **files))[0].board_ids, [9])
        self.assertTrue(load_manifest(self.write(self.FPV, **files))[0].full_erase)
        p, warnings = load_manifest(self.write(self.COPTER.replace("[firmware]", "[target]\nboard_ids=[9, 1013]\n[firmware]")))
        self.assertEqual(p.board_ids, [9, 1013])
        self.assertIn("1013", warnings[0])
        load_manifest(self.write("\ufeff" + self.COPTER))
        as_bin = self.FPV.replace("a.hex", "a.bin")
        p = load_manifest(self.write(as_bin + "address=0x08000000\n", **files))[0]
        self.assertEqual(p.sections, [Section(1, bytes(5) + b"\xff" * 3, 0x08000000)])
        for bad in (as_bin, self.FPV + "address=1\n", self.FPV.replace("full_erase=true", ""), self.FPV + "typo=1\n", "[x]\na=1", "=",
                    self.FPV.replace("version=1", 'version="1"'), self.FPV.replace("version=1", "version=true"),
                    self.COPTER.replace("a.apj", "a.hex"), self.COPTER.replace("a.apj", "none.apj"), self.COPTER.replace("copter", "boat"),
                    self.COPTER.replace("[firmware]", "[target]\nboard_ids=[10]\n[firmware]"), "profile=1", "a=" + "[" * 9999,
                    self.COPTER.replace("a.apj", "a\\u0000.apj"), '[profile]\nid="a"\n'):
            with self.assertRaises(PackageError, msg=bad):
                load_manifest(self.write(bad))


if __name__ == "__main__":
    unittest.main()
