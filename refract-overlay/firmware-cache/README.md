# Pre-extracted firmware components (n53)

These are components refract would otherwise extract from the stock IPSWs at build time. They are
pre-extracted here so the port can be assembled on the Mac **without re-downloading the 3 GB IPSW**, and
without needing refract's macOS-only extraction tools.

Copy the tree into a refract checkout at `ipsw/cache/derived/firmware/` (same layout):

```sh
mkdir -p refract/ipsw/cache/derived/firmware
cp -r refract-overlay/firmware-cache/* refract/ipsw/cache/derived/firmware/
```

## n53-16H88/DeviceTree.jsonc

The iPhone 5s (iPhone6,2 / **N53AP**) native device tree, extracted from the **public** iOS 12.5.8
(16H88) restore IPSW and converted with `devicetree-parse`. This is refract's `native_dt` input for the
n53 port (`ports/n53.py`); refract patches it at build time (boot volumes, A7 platform, etc.).

**No personal data.** This is the model-generic device tree shipped in Apple's IPSW. All device-identity
fields are either empty or runtime references to the device's own `syscfg`, not real values:

- `serial-number`, `mlb-serial-number` → `syscfg/...` references (filled on-device at boot)
- `unique-chip-id` (ECID), `die-id` → `0`

### How it was extracted (offline, from the public CDN)

The IPSW is a ZIP; only the ~19 KB DeviceTree entry was pulled via HTTP range requests (no full download),
inflated, and the IM4P (`dtre`) payload fed to `devicetree-parse`:

1. Range-read the ZIP central directory to locate `Firmware/all_flash/DeviceTree.n53ap.im4p`.
2. Range-download + inflate that entry; strip the IM4P ASN.1 wrapper to the raw device tree.
3. `devicetree-parse devicetree.n53ap.raw > DeviceTree.jsonc`.

`devicetree-parse` (github.com/khanhduytran0/devicetree-parse) ships a macOS-only Makefile. To build the
parse path on Linux: `clang -fblocks -O2 -w -Dgetprogname()='"devicetree-parse"' -o devicetree-parse
devicetree-parse.c parse.c blocks_shim.c`, where `blocks_shim.c` provides empty
`_Block_object_assign`/`_Block_object_dispose` and `_NSConcreteStackBlock`/`_NSConcreteGlobalBlock`
(the stack blocks are invoked synchronously and never copied, so the shim is behavior-neutral).

## j96-17H35/StaticTrustCache

The static trust cache shipped in the iOS 13.7 (17H35) **iPad (iPad_64bit_TouchID)** restore IPSW — the
donor firmware refract uses for the j96/n53 13.7 userland. BuildManifest maps `StaticTrustCache` →
`Firmware/038-68261-036.dmg.trustcache` (the rootfs DMG's trust cache). Stored **as-is** (IM4P-wrapped,
type `trst`), the exact form refract's `_component` keeps. refract's n53 port references it as
`j96-17H35/StaticTrustCache`.

## j97-17H35/DeviceTree.jsonc

The iPad5,2 (J97AP) device tree from the same 13.7 IPSW, used by the n53 port as the 13.x device-tree
template (`j97_dt`). Extracted from `Firmware/all_flash/DeviceTree.j97ap.im4p` (IM4P → raw → devicetree-parse).

All three files above come from **public** Apple IPSWs (the iPhone 5s 12.5.8 and the iPad 13.7 donor);
none contains any data tied to a specific device.

## Still needed at build time (not pre-extracted — large / device-coupled)

- **j96 rootfs DMG** `038-68261-036.dmg` (the iOS 13.7 filesystem, ~GB) — the userland refract installs,
  and the input to the **dynamic** `trustcache_builder`. This is extracted and processed on the Mac during
  `build` / `patch-rootfs`; it is too large to vendor here and partly depends on what ends up installed.
- **j96 KernelCache** — already handled separately (the port's kernel work; see `KERNEL-PORT.md`).
