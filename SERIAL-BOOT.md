# Validating the first boot (serial)

Goal of this step: confirm the **ported iOS 13 kernel actually boots** on the iPhone 5s and reaches
userland — before investing in display/GPU/input drivers. It does **not** give you a usable phone yet.

> **This first build is headless.** The screen stays **black** (display back-end, GPU, Wi-Fi, audio and
> touch are deferred). You confirm the boot over the **serial console**, not on the screen. There is no
> kernel-only shortcut in refract: validating the boot means installing the headless build onto a new
> volume and tethered-booting it.

## Safety (unchanged)
- The install goes on a **new APFS volume**. Your stock **iOS 12 is never written** and stays your backup.
  This port sets `default_placement=new`, so refract places iOS 13 on **free** slices and never on the
  stock System/Data (`s1`/`s2`). It needs free space in the APFS container first — **free ~3–4 GB** on the
  5s before you start, or the install has nowhere to go.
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
boot chain sent. Run the steps in this order:

**Recommended — guided:**
1. `P` **preflight** — checks host tools / serial cable / disk / build are ready. Touches no device.
2. `I` **identify** — with the 5s in DFU, refract boots its ramdisk and reads your partition layout. This
   is **required before `A`**: it is what lets refract pick **free** slices for iOS 13 instead of stopping
   (it never uses `s1`/`s2`, so iOS 12 is safe either way). Run `l` afterwards to see iOS 12 still listed.
3. `S` **serial** — in a second terminal, start the serial capture (`6` → `S`). It finds the USB-UART
   device and logs to `serial.log` (flushed per line, so a panic is still saved).
4. `A` **all** — refract runs the whole flow in the right order: init → ramdisk → extract-im4m → volumes →
   rootfs → patch-rootfs → **rootfs-finalize** → build → **boot**, re-signing with your device's IM4M, and
   passes verbose serial boot-args (`-v serial=3 …`). This is the safe path — you can't skip a step.

**Manual (for debugging only)** — run the stages *in this order*, run `I` (identify) once before `v`, and
don't skip `rootfs-finalize`:
`I` identify → `i` init → `m` extract-im4m → `r` ramdisk → `v` volumes → `f` rootfs → `p` patch-rootfs →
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

## Turning the log into driver fixes (`tools/resolve_on_device.py`)

Once you have a boot log, this tool does the address bookkeeping for the device-gated references that
can't be resolved from the files (restructured code, runtime `bss` values, runtime receiver classes):

```bash
python3 tools/resolve_on_device.py status                 # list what's still pending, per driver
python3 tools/resolve_on_device.py parse serial.log       # pull the KASLR slide + panic backtrace
python3 tools/resolve_on_device.py lldb --slide 0x…        # emit an LLDB/KDP script for the live reads
python3 tools/resolve_on_device.py seed --old 0x… --live 0x… --slide 0x…   # -> a line for native13_n53.py
```

For live kernel reads, add `debug=0x2148 kdp_match_name=serial` to the boot-args (menu 6), then from the
Mac: `lldb` → `kdp-remote /dev/cu.usbserial-XXXX`. The tool only re-expresses addresses you read — it
touches no device and does no lock/DRM bypass. Paste each emitted line back and we rebuild with that driver
activated, one at a time.
