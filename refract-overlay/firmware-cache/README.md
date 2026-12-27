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
