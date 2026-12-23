"""Build the golden files in tests/vectors. Run from tools/: python -m tests.make_vectors

They are signed with the published key of RFC 8032, section 7.1, test 1, so anyone can recreate them.
A real device must never carry this key. The C tests in firmware/tests are meant to read the same files.
"""
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

from fieldflash_pkg.format import PARAM, Profile, Section, build_profile, build_time

FOLDER = Path(__file__).parent / "vectors"
TEST_KEY = Ed25519PrivateKey.from_private_bytes(
    bytes.fromhex("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60"))


def pattern(length, seed):
    return bytes((i * 7 + seed) & 0xFF for i in range(length))


def params(**values):
    return Section(2, b"".join(PARAM.pack(k.encode(), v) for k, v in values.items()))


def vectors():
    copter = Profile("test-copter", "Test copter", 3, "ardupilot", "copter", "4.6.0", board_ids=[9, 1013],
                     sections=[Section(1, pattern(1000, 1)), params(ARMING_CHECK=1, ATC_RAT_RLL_P=0.135)])
    fpv = Profile("test-fpv", "Test FPV", 1, "dfu", firmware_version="4.5.1", full_erase=False, flash_kb=1024,
                  target_name="STM32F405",
                  sections=[Section(1, pattern(512, 2), 0x08000000), Section(1, pattern(2048, 3), 0x08008000)])
    rover = Profile("test-rover-params", "Test rover settings", 7, "params", "rover",
                    sections=[params(CRUISE_SPEED=2.5, SERIAL1_BAUD=57)])
    return {
        "copter.pkg": build_profile(copter, TEST_KEY),
        "fpv.pkg": build_profile(fpv, TEST_KEY),
        "rover_params.pkg": build_profile(rover, TEST_KEY),
        "time.sig": build_time(1798761600, TEST_KEY),  # 2027-01-01 00:00:00 UTC
        "test_key.pub": TEST_KEY.public_key().public_bytes(Encoding.PEM, PublicFormat.SubjectPublicKeyInfo),
    }


if __name__ == "__main__":
    FOLDER.mkdir(exist_ok=True)
    for name, data in vectors().items():
        (FOLDER / name).write_bytes(data)
        print(name, len(data))
