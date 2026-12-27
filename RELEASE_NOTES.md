**Open-and-run test build** for porting iOS 13.7 to the iPhone 5s (iPhone6,2 / n53) with [refract](https://github.com/CelestialSayuki/refract).

> ⚠️ **TETHERED · EXPERIMENTAL.** Your stock **iOS 12 is preserved** — a panic just reboots into it. Nothing here bypasses Activation Lock (clear it the official way first), puts an A7 into permanent DFU, or stores your device's identity.

### How to use
1. Download **`n53kit-v0.1-test1.zip`** below and unzip it.
2. Double-click **`n53kit.command`** (or run `bash n53kit.sh`).
3. Choose **`A) Do everything`**.

It clones refract, applies the n53 overlay, registers the public iPhone 5s IPSW, fetches the small boot-set firmware (device trees + static trust cache) via HTTP range requests, and builds the A7 kernelcache. A clean result shows `verify_problems: []` and 10 synthesized kexts.

### Requirements (macOS)
Xcode Command Line Tools (`git`, `clang`, `curl`), Python 3, ~20 GB free disk, internet. The first kernelcache build downloads ~6 GB of public IPSWs (that's where the kernels come from). Device bring-up (menu 6) additionally needs `gaster`/`irecovery`/`img4` and the iPhone in DFU.

### Status
Kernel port complete and reproducible (26/26 symbols, 0 guesses, deterministic kernelcache). Device bring-up (rootfs + tethered boot) is the next phase. See `KERNEL-PORT.md`.

This release contains **no Apple firmware**; the tooling fetches what it needs from Apple's public servers at run time.
