# Python profile tool

`fieldflash_pkg` builds and signs `.pkg` profile packages on the administrator's PC.

## What is in a `.pkg` package

| Part | What it is |
| --- | --- |
| Firmware | `.apj` (ArduPilot) or `.hex` / `.bin` |
| Parameters | `.param` |
| Manifest | name, version, compatible boards |
| Signature | digital signature of the whole package |

## How it works

1. The administrator assembles a package from firmware, parameters and a manifest.
2. The tool signs the package with the **private key**, held only by the administrator.
3. The package is copied into the device's `INBOX` folder.
4. The device verifies the signature with the **public key** built into its firmware, and only then accepts the profile.

Private keys are never stored in this repository — `*.pem`, `*.key` and the `keys/` folder are in `.gitignore`.
