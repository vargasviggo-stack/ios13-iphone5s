**n53 v0.0.10** — open-and-run test build for porting iOS 13.7 to the iPhone 5s (iPhone6,2 / n53) with [refract](https://github.com/CelestialSayuki/refract).

**0.0.10 change:** fixes the first-real-test blocker — the kit now sets up refract's device tools (SSH
ramdisk gaster) automatically instead of falling back to an unreliable download that could arrive corrupt.
Menu 6 → `I`/`A` run `tools/setup.py` on first use when the gaster is missing (and check for Xcode CLI on
macOS). Everything from the test-ready drop below is included.
- **Serial capture now works.** `tools/capture_serial.py` (which menu 6 → `S` calls) was missing; it is now
  included — a dependency-light logger that auto-detects the USB-UART cable, tees the boot log to
  `serial.log`, and flushes per line so a panic that kills the link is still saved. Reading the headless
  boot was impossible without it.
- **Preflight check.** Menu 6 → `P` reports host-tool / serial-cable / disk / build readiness (touches no
  device) so the install doesn't fail halfway.
- **Device tools now auto-set-up.** The kit never ran refract's `tools/setup.py`, so the first device stage
  fell back to an unreliable `gaster-Darwin.zip` download (which could arrive corrupt and leave the SSH
  ramdisk unbuildable). Menu 6 → `I`/`A` now run that setup automatically when the SSHRD gaster is missing —
  building and placing it — and the preflight reports device-tool readiness (and flags a missing Xcode CLI on
  macOS). Fixes a false "found: gaster" from the preflight matching the `tools/gaster` source directory.
- **Resolver-on-device.** `tools/resolve_on_device.py` turns a boot log (+ an LLDB/KDP session over the same
  cable) into the refract seeds that activate the device-gated drivers — it reads the KASLR slide and panic
  backtrace, converts a live iOS 13 address to the static one refract stores, and prints the exact
  `native13_n53.py` line to paste. Touches no device; does no lock/DRM bypass. See SERIAL-BOOT.md.
- **Partition identify + safety.** Menu 6 → `I` runs `slots identify` (needed before `A) all`, or refract
  stops at slice resolution) and `l` lists systems so you can confirm stock iOS 12 (`s1`/`s2`) is intact.
  The port already sets `default_placement=new`, so iOS 13 installs onto **free** volumes and iOS 12 is
  never overwritten; identify is what lets refract find those free slices. (Fixes the `slots` flag order so
  these actually run.)
- **Engine patches shipped.** The overlay now carries small, idempotent refract engine patches
  (`refract-overlay/engine-patches/`, applied by menu 2 and `apply-overlay.sh`); verified to leave the
  shipping kernelcache byte-identical. The GPU (AGXG3) now reaches a fully clean rewrite ledger; it and the
  other deferred drivers are each blocked only on a small set of device-gated items (see KERNEL-PORT.md
  Updates (x)/(y)). Kernelcache unchanged from 0.0.8.

**0.0.8 change:** the **AppleVXE380** H.264 video encoder now ships in the kernelcache. It ports completely
clean (empty audit `verify_problems` / `guessed_slots` / `skipped`), so a clean build now shows **11
synthesized kexts**, kernelcache **36,438,016 bytes** (md5 `ebc04bffe9a9bcf068a07407ae81f857`). Still
headless — display/GPU/Wi-Fi/touch/audio remain deferred; the first boot is still validated over serial.

**0.0.7 fix:** device bring-up (menu 6) now has **`A) all`** — the full guided on-device flow (init → ramdisk → im4m → install → build → boot, re-signed with your IM4M), the recommended path. It also adds the **`rootfs-finalize`** stage that the manual list was missing (a manual run could otherwise fail the install). `check_env` now reports `img4` from refract's own tree. Build path unchanged.

**0.0.6 fix:** refract needs **Python ≥ 3.10** (pinned numpy/capstone), but macOS ships `python3` 3.9 → `ModuleNotFoundError: numpy`. n53kit now prepares a proper Python env (`.venv`) and runs the build + device stages through it: it reuses a system Python ≥ 3.10 if present, otherwise falls back to refract's own `bootstrap.sh` (one-time Python 3.12 download). First build may take a bit longer while this is set up.

**0.0.5 fix:** a fresh-clone build needs two things the build step didn't do: it now **compiles `img4`** (refract's IM4P tool; `COMMONCRYPTO=1` on macOS, no OpenSSL) before fetching kernels, and it registers the **`n53` board in `FAMILY`** so `firmware.get` can resolve the 5s donor kernel. Verified end-to-end from a cleared cache: clean build, 10 kexts, kernelcache 35,995,648 bytes.

**0.0.4 fix:** the build step asked refract for a firmware maker that doesn't exist (`kernel.base.raw`), crashing with `KeyError`. Now it fetches the valid `kernel.raw` and derives the base by trimming the stray trailing Mach-O (kc_expand precondition). Verified end-to-end: clean build, 10 kexts, kernelcache 35,995,648 bytes.

**0.0.3 fix:** the overlay step used `install -D` (GNU-only), which fails on macOS (`install: illegal option -- D`) and silently left the 4 overlay files uncopied. Now a portable `mkdir -p` + `cp` with error checking — the step aborts loudly if a file can't be copied.

**What's in 0.0.2 / 0.0.3**
- `A) Do everything`: one-shot host-side setup + offline kernelcache build (clone refract, apply overlay, register the public 5s IPSW, fetch boot-set firmware by range, build). Deterministic, clean (26/26 symbols, 10 kexts).
- `n53kit.command` double-click launcher; firmware fetched on demand (no Apple firmware vendored).
- First-boot **serial validation** path (`SERIAL-BOOT.md` + bring-up option `S` serial capture, `m` extract-im4m, verbose `-v serial=3` boot). Still **headless** (display/GPU/Wi-Fi/touch deferred) — the first boot is validated over the serial console, not on screen.


> ⚠️ **TETHERED · EXPERIMENTAL.** Your stock **iOS 12 is preserved** — a panic just reboots into it. Nothing here bypasses Activation Lock (clear it the official way first), puts an A7 into permanent DFU, or stores your device's identity.

### How to use
1. Download **`n53kit-v0.1-test1.zip`** below and unzip it.
2. Double-click **`n53kit.command`** (or run `bash n53kit.sh`).
3. Choose **`A) Do everything`**.

It clones refract, applies the n53 overlay, registers the public iPhone 5s IPSW, fetches the small boot-set firmware (device trees + static trust cache) via HTTP range requests, and builds the A7 kernelcache. A clean result shows `verify_problems: []` and 11 synthesized kexts.

### Requirements (macOS)
Xcode Command Line Tools (`git`, `clang`, `curl`), Python 3, internet. Disk: **~1 GB** for the offline kernelcache build (refract reads the kernels from the public IPSWs over HTTP range requests — no full download), and **~15 GB** for the later device install (that step pulls the full IPSWs and extracts the ~2.5 GB rootfs). Device bring-up (menu 6) additionally needs `gaster`/`irecovery`/`img4` and the iPhone in DFU.

### Status
Kernel port complete and reproducible (26/26 symbols, 0 guesses, deterministic kernelcache). Device bring-up (rootfs + tethered boot) is the next phase. See `KERNEL-PORT.md`.

This release contains **no Apple firmware**; the tooling fetches what it needs from Apple's public servers at run time.
