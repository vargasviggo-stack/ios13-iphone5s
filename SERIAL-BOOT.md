# Validating the first boot (serial)

Goal of this step: confirm the **ported iOS 13 kernel actually boots** on the iPhone 5s and reaches
userland — before investing in display/GPU/input drivers. It does **not** give you a usable phone yet.

> **This first build is headless.** The screen stays **black** (display back-end, GPU, Wi-Fi, audio and
> touch are deferred). You confirm the boot over the **serial console**, not on the screen. There is no
> kernel-only shortcut in refract: validating the boot means installing the headless build onto a new
> volume and tethered-booting it.

## Safety (unchanged)
- The install goes on a **new APFS volume**. Your stock **iOS 12 is never written** and stays your backup.
- The boot is **tethered**: iOS 13 runs only while driven from the Mac; a **panic reboots into iOS 12**.
- **Never** `refract.py llb dfu` on A7 (not offered by n53kit) — it bricks until a full restore. The only
  LLB action here is `llb restore` (returns to a normal iOS 12 boot).
- No Activation Lock bypass. Clear Activation the official way first. Your device identity (ECID, IM4M)
  stays on your Mac and never enters the repo.

## What you need on the Mac
- A **USB-to-UART serial cable** wired to the 5s's Lightning serial lines. **This is the gating hardware** —
  without it you cannot read the boot log. refract reads it from `/dev/cu.usbserial*`,
  `/dev/cu.SLAB_USBtoUART*`, `/dev/cu.wchusbserial*` (or `/dev/ttyUSB*` on Linux).
- checkm8 tooling for A7: `gaster`, plus `img4`, `iBoot64Patcher`, `irecovery`, and refract's Python deps
  (`pyusb`). refract's own stages call these.
- ~15 GB free disk (this is the install phase: the full IPSWs download and the ~2.5 GB rootfs is extracted).
- The iPhone 5s able to enter **DFU**.

## Procedure
Do the offline build first (`n53kit.sh` → *Do everything*, or option 4). Then, in `n53kit.sh` →
**6) Device bring-up**. The 5s must be in **pwned DFU** (`gaster pwn`) so the IM4M can be read and the
boot chain sent. Two ways:

**Recommended — one shot:**
1. `S` **serial** — in a second terminal, start the serial capture (`n53kit.sh` → 6 → `S`). It finds the
   USB-UART device and logs to `refract/serial.log`.
2. `A` **all** — refract runs the whole flow in the right order: init → ramdisk → extract-im4m → volumes →
   rootfs → patch-rootfs → **rootfs-finalize** → build → **boot**, re-signing with your device's IM4M, and
   passes verbose serial boot-args (`-v serial=3 …`). This is the safe path — you can't skip a step.

**Manual (for debugging only)** — run the stages *in this order*, don't skip `rootfs-finalize`:
`i` init → `m` extract-im4m → `r` ramdisk → `v` volumes → `f` rootfs → `p` patch-rootfs →
`z` **rootfs-finalize** → `b` build → `o` boot. The IM4M (from `m`) is written under refract locally and
never leaves your Mac.

## Reading the result
On the serial console you want to see, in order:
- iBoot handing off, then the **XNU banner** (`darwin`/version), then **kext loading** for the 11
  synthesized A7 kexts (ApplePMGR, AppleS5L8960X*, AppleARMWatchDogTimer, AppleD2045PMU, display-panel
  kexts, AppleVXE380, …).
- The kernel reaching **`launchd`** / userland (you may then get an SSH prompt from the ramdisk tooling).

If instead you get a **panic**: copy the serial text. The panic string + backtrace tells us exactly which
kext or call faulted — that's the signal we iterate on. A panic is safe: the device reboots into iOS 12.

Likely honest outcomes for a first headless boot:
- **Best:** kernel boots, kexts load, reaches userland (black screen is expected). ✅ validated.
- **Common:** a panic in power-management or display init (we deferred the display back-end). The log
  pinpoints it and becomes the next increment.

Paste the serial log (or the panic block) back and we take the next step from there.
