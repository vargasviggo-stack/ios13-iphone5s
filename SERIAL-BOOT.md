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
**6) Device bring-up**, run the stages in order (each asks before it runs; n53 is experimental so every
stage passes `--allow-experimental`):

1. `i` **init** — create the iOS 13 system record and volume plan.
2. `m` **extract-im4m** — grab this device's signing ticket (IM4M). Put the 5s in **pwned DFU** first
   (`gaster pwn`). The IM4M is written under refract locally; it never leaves your Mac.
3. `r` **ramdisk** — boot the restore ramdisk (sets up the install over SSH).
4. `v` **volumes** — create the new APFS System/Data. iOS 12 untouched.
5. `f` **rootfs** — install the iOS 13.7 (j96) userland onto the new System volume.
6. `p` **patch-rootfs** — apply the rootfs patches + trust cache.
7. `b` **build** — assemble the boot image from the ported kernelcache + device tree + trust cache,
   signed with your IM4M.
8. `S` **serial** — in a second terminal, start the serial capture (`n53kit.sh` → 6 → `S`). It finds the
   UART device and logs to `refract/serial.log`.
9. `o` **boot** — with the 5s in DFU, tethered-boot. n53kit passes verbose serial boot-args
   (`-v serial=3 amfi_get_out_of_my_way=1 cs_enforcement_disable=1 wdt=-1`).

## Reading the result
On the serial console you want to see, in order:
- iBoot handing off, then the **XNU banner** (`darwin`/version), then **kext loading** for the 10
  synthesized A7 kexts (ApplePMGR, AppleS5L8960X*, AppleARMWatchDogTimer, AppleD2045PMU, display-panel
  kexts, …).
- The kernel reaching **`launchd`** / userland (you may then get an SSH prompt from the ramdisk tooling).

If instead you get a **panic**: copy the serial text. The panic string + backtrace tells us exactly which
kext or call faulted — that's the signal we iterate on. A panic is safe: the device reboots into iOS 12.

Likely honest outcomes for a first headless boot:
- **Best:** kernel boots, kexts load, reaches userland (black screen is expected). ✅ validated.
- **Common:** a panic in power-management or display init (we deferred the display back-end). The log
  pinpoints it and becomes the next increment.

Paste the serial log (or the panic block) back and we take the next step from there.
