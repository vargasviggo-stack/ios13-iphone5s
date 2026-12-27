# iphone6 kernel port — status and plan

The 5s iOS 13 kernel = J96 (iPad mini 4) 13.7 base + A7 drivers transplanted from the 5s 12.5.8 kernel
(`kernelcache.release.iphone6`). The transplant engine is refract's epitaxy. Because the 5s 12.5.8 kernel
is a different binary from the A7 iPads' `kernelcache.release.ipad4`, J72's port config cannot be reused
as-is; it must be re-derived for the iphone6 kernel. This file tracks that.

Config: `refract-overlay/patches/shared/impl/carry/native13_n53.py`.

## Done (offline, reproducible, no device)

1. Extracted the 5s 12.5.8 kernel and the J96 13.7 kernel.
2. Global matcher: **37,248 function pairs + 45,915 data objects** matched in ~21 s (~34 reversals on recheck).
3. `prepare` pipeline reaches `pairs.json`, `match.json` (2317/3168 externals, 73%), `datamap.json`,
   `layouts.json`.
4. Driver-set delta for the 5s identified from the real kernel and applied to `ORDER`:
   D2045 PMU, Pinot LCD + Chestnut display PMU (MIPI), CS42L67 codec (CS35L19 amp kept from donor),
   touch SPIC1F57, and a real `AppleS5L8960XWatchDogTimer` kext.

## Next (the iterative RE loop — the expensive part)

In order, each step surfaces the next and is fixed against the iphone6 kernel:

1. **Families & virtual kexts.** Define `FAMILIES` for the D2045 PMU and the 5s watchdog kext; drop J72's
   ipad4 `VIRTUAL` watchdog range. Re-run `prepare` until the per-kext inference (`infer`) completes.
2. **12-side fact tables.** Re-derive, against the iphone6 kernel, the anchors J72 hardcoded for ipad4:
   `CTOR12`, `PURE12`, the `kernel12` address map, `SITE_SEEDS`, `FACTS`, `KEPT_VSLOTS`. These are what the
   build's `ledger.json` flags as unresolved; fix them one by one.
3. **Offline kernelcache build.** `family_port` / `native_build`, iterating on `audit.json` until it verifies.
4. **Device tree, model files, 4" screen** (`devices/n53.py`, iPhone A/B RegulatoryImages).

## Then (needs the Mac + the 5s; not doable from the build host)

5. DFU, decrypt iBSS/iBEC, 12.5.8 ramdisk, snapshot the donor whitelist, install to a NEW partition pair
   (`default_placement: new` — stock iOS 12 is untouched), boot tethered.
6. Bring-up: display, touch, console; then Wi-Fi/Bluetooth; audio; camera; Touch ID. Baseband last.

## Reproduce step 1–2 of "Done"

```sh
./apply-overlay.sh ./refract          # applies the profile overlay
# then, inside ./refract, with deps installed:
REFRACT_PORT=patches.shared.impl.carry.native13_n53 python3 -m patches.lib.epitaxy.classes.prepare
```

## Reality check

This is the same per-device effort refract's author did for each supported device: many build iterations
plus on-device panic debugging. It is not close to a booting kernel yet. And a *usable* result is the
goal now that Activation Lock is cleared — keep stock iOS 12 as the fallback and never run `llb dfu` on A7.
