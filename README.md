# iOS 13.7 → iPhone 5s (n53)

Notes and build log for porting iOS 13.7 to the iPhone 5s (`iPhone6,2`, board `n53ap`, A7)
with the **[refract](https://github.com/CelestialSayuki/refract)** framework (GPL-3.0, by CelestialSayuki),
which already has a verified A7 device: the iPad Air (j72), a near-twin of the 5s.

Hobby project on hardware the author owns. Boot is always *tethered*. And fully vibecoded.

## Quick start (open and run)

On a Mac with Xcode Command Line Tools + Python 3:

```sh
bash n53kit.sh          # then pick  A) Do everything
```

`A) Do everything` clones refract, applies the n53 overlay, registers the public iPhone 5s IPSW, fetches
the small boot-set firmware, and builds the A7 kernelcache — behind one confirmation. A clean result shows
`verify_problems: []` and 11 kexts (10 headless + AppleVXE380). Double-clicking `n53kit.command` does the same in Terminal. Build the
shareable bundle with `tools/make_release.sh`.

## Status

**Kernel port done (offline).** The iphone6 12→13 symbol port resolves fully (26/26, zero guesses) and
synthesizes the 10 essential A7 kexts into a kernelcache; the build is deterministic and reproducible from
the committed config. Device bring-up (rootfs install + tethered boot) is the next phase and needs the
iPhone + a Mac. See `KERNEL-PORT.md` for the method.

- `n53kit.sh` — interactive menu (Legacy-iOS-Kit style) to drive the port: check prerequisites, apply the
  overlay, build the kernelcache offline, and run the tethered bring-up stages. Run `./n53kit.sh`.
- `KERNEL-PORT.md` — how the kernel port was done, and its verification.
- `LOG.md` — a log of each attempt (build, failure, change).
- `refract-overlay/` — the new n53 files to drop into a refract checkout (see `refract-overlay/INSTALL.md`).

## Prerequisite: Activation Lock

A ported OS does not get a device past Activation Lock. Any device that is iCloud / Activation-Locked
must first be cleared through **Apple's official process** — proof of purchase via Apple Support, or
account recovery at iforgot.apple.com. **This project does not bypass Activation Lock and will not add a
feature to do so.** Once a device is cleared and signed out of iCloud, refract's normal activation
(already working on the iPad Air) handles the rest.

## What never goes in this repo

Nothing that identifies a device or its owner: **IMEI, serial number, ECID, the IM4M/APTicket, or any
activation files** (`activation_record.plist`, `IC-Info.sisv`, etc.). Those stay off any repo.

## License

Documentation under the repo author's chosen license. Code derived from refract is GPL-3.0.
This repo contains no Apple firmware.
