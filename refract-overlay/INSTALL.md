# n53 overlay for refract

New files that add the iPhone 5s (`n53`) to [refract](https://github.com/CelestialSayuki/refract).
They do not modify any refract file except one line in `ports/ipsw_sources.py` (below).

## Apply onto a refract checkout

```sh
git clone --recursive https://github.com/CelestialSayuki/refract.git
# copy the overlay into the checkout:
cp refract-overlay/devices/n53.py                     refract/devices/
cp refract-overlay/ports/n53.py                       refract/ports/
cp refract-overlay/patches/shared/impl/carry/native13_n53.py refract/patches/shared/impl/carry/
mkdir -p refract/patches/device/n53
cp refract-overlay/patches/device/n53/donor_whitelist.py refract/patches/device/n53/
```

`native13_n53.py` is the iPhone-5s kernel-port config (the 12→13 symbol resolution). It inherits the
iPad A7 engine config from `native13.py` and overrides what differs on the iphone6 kernel.

Then add this entry by hand to the `_FILES` tuple in `refract/ports/ipsw_sources.py`
(the 5s base; verified with a HEAD request against Apple on 2026-12-27):

```python
("2026WinterFCS/fullrestores/047-28551/FB7714DB-6E9C-4750-8012-082B09341569/iPhone_4.0_64bit_12.5.8_16H88_Restore.ipsw",
 "65bb7235c1c8c76c951a37c76746c3e7015fdbe9f05850e1a4705103c1f00238", 3017069797),
```

### Boot-set firmware components (not vendored)

This repo contains no Apple firmware. The small boot-set components the port needs — the n53 and j97
device trees and the j96 static trust cache — are fetched from the **public** IPSWs on demand by
`tools/extract_firmware.py`, which pulls only the needed entries over HTTP range requests (no multi-GB
download), strips the IM4P wrapper, and converts the device trees with `devicetree-parse` (built on the
fly, macOS or Linux). Run it (or `n53kit.sh` → *Extract firmware components*):

```sh
python3 tools/extract_firmware.py --refract /path/to/refract
```

It writes `n53-16H88/DeviceTree.jsonc`, `j97-17H35/DeviceTree.jsonc` and `j96-17H35/StaticTrustCache`
into refract's `ipsw/cache/derived/firmware/`. Nothing device-specific is fetched: device-tree identity
fields are syscfg references or zero, and the trust cache is the model's static cache.

## Status

The profile loads, refract selects the `n53-ios13` patch chain (no baseband, no factorydata, like the
iPad mini 2 build), and **the kernel port now resolves fully (26/26 of the 12→13 external-symbol stage,
zero guesses) and synthesizes the 10 essential A7 kexts into a kernelcache.** See `KERNEL-PORT.md` in the
repo root for the full method and history.

### Building the kernelcache (the iphone6 kernel port — done)

With both kernels extracted into refract's firmware cache (iphone6 12.5.8 `n53-16H88/kernel.raw` and the
j96 13.7 base `j96-17H35/kernel.base.raw`):

```sh
REFRACT_PORT=patches.shared.impl.carry.native13_n53 python3 -m patches.lib.epitaxy.classes.family_port \
  --input ipsw/cache/derived/firmware/j96-17H35/kernel.base.raw --out build/n53
```

This regenerates the derived match/data caches (standard harvest pipeline) and emits
`build/n53/kernelcache.a7_kexts.raw` with `audit.json` showing `verify_problems: []`, 0 guessed slots,
0 failures. The build is **deterministic** (byte-identical kernelcache from clean caches) and
**self-contained** — it depends only on the two input kernels plus this committed config, not on any
hand-edited cache. GPU/AGX, Wi-Fi, audio, VXE380 video and the ADBE0 display back-end are deferred for a
first headless boot.

### Open items

1. ~~iphone6 kernel port config~~ — **done** (see above; native13_n53.py).
2. **iPhone model files + A/B RegulatoryImages** (N51/N53): `device/s5l8960x/.../model_files.py` is written
   for the iPad's single image.
3. ~~4" device tree (1136×640)~~ — **handled** (`tools/extract_firmware.py` pulls the n53 device tree and
   the j97 13.x template on demand). Still to do: confirm whether a baseband volume exists with
   `slots identify`.
4. **Bring-up (needs the device + Mac):** the small boot-set components are fetched on demand by
   `tools/extract_firmware.py` (both device trees and the j96 static trust cache). Remaining: extract the
   j96 rootfs DMG, run refract's dynamic `trustcache_builder`, assemble the bootable image, and test a
   tethered checkm8/gaster boot.
   iOS 12 stays untouched (a panic reboots to iOS 12); never run `refract.py llb dfu` on A7.
5. Later: re-enable the deferred modules (GPU/Wi-Fi/audio/video/display back-end); iPhone SE (n69) 13.7
   userland instead of the iPad mini 4 (j96).

The kernel work above is done on the Mac without the device. A real boot also depends on Activation Lock
being cleared first through Apple's official process (see the repo README).

> Inline code comments in the overlay follow refract's upstream house style (Chinese) so the files stay
> easy to merge upstream. Ask if you want them in English instead.
