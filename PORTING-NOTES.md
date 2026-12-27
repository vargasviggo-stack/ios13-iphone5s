# Port iOS 13.7 → iPhone 5s (n53) · technical notes

Reviewed against refract 1.0.1 (commit `51ffb14`) and against the DeviceTree and kernels extracted from
the official IPSWs. **Nothing has been compiled or tested on a phone yet.**

## Key points

| Topic | Reality |
| --- | --- |
| Install placement | refract's default is to **overwrite s1/s2** (the stock system). The n53 profile sets `"default_placement": "new"` and always uses `--system new:13`, so stock iOS 12 is kept on its own partitions. |
| "Copy j72 and rename" | Not enough. The 5s needs its own kernel driver port (table below). That is the main work. |
| Activation | On j72 with 13.7, activation, account sign-in, App Store and FairPlay are reported working. refract's normal activation handles it once the device is signed out of iCloud. No special patch needed. |
| Activation Lock | Separate from the above and **not** something this project touches: see README. A ported OS still meets the same lock; clear it via Apple's official process first. |
| Touch ID | refract already ships an iOS-12-SEP bridge (`mesa_bridge`, GPL-3.0) for this same j96 13.7 kernel. Built for A8 and unverified, but a starting point. The surrealra1n SEP bridge is not needed. |
| Baseband | Same firmware as the cellular iPad Air: `Mav7Mav8-10.80.02`. Voice/SIM remain unproven; the first build ships without the `baseband` feature (like the iPad mini 2) and it is added later if the modem is healthy. |
| Userland donor | j96 (iPad mini 4) is the refract-blessed A7 path and reuses all existing s5l8960x patches. iPhone SE (n69) 13.7 is a closer 4" match but would require reworking those patches — a later optimization, not the first build. |

**Never run `refract.py llb dfu` on an A7.** On the iPad mini 2 it left the device unbootable until a
full Finder restore (full erase). refract blocks it via `llb_dfu_blocked`; that field is set on n53.

## IPSWs

| File | Use | SHA-256 |
| --- | --- | --- |
| `iPhone_4.0_64bit_12.5.8_16H88_Restore.ipsw` | base (n53) | `65bb7235c1c8c76c951a37c76746c3e7015fdbe9f05850e1a4705103c1f00238` |
| `iPad_64bit_TouchID_13.7_17H35_Restore.ipsw` | kernel (j96) and volume table (j97) | `a99f42f2c99b599b3b9357b2d45813dfe909604a78d6fc66c3d8b5f478f4f9d1` |

The A7 drivers come from the iPad Air 12.5.8 kernel; refract fetches just that one file, not the whole IPSW.

## Device values for `devices/n53.py` (read from DeviceTree.n53ap)

- product `iPhone6,2` · model `n53ap` · product_id `2b39375b336c27517af4d033b22b5aade4b76148`
- pmu `d2045` · codec `cs42l67` · amp `cs35l19` · charger `n88`
- touch `multi-touch,n51`
- rootfs_entry `038-87199-058.dmg` · memory: base `0x800000000`, 1 GB
- Pending: `cl_platform` (CoreLocation enum, lives in `locationd`) and confirm partitions with `slots identify`

## 5s drivers vs the iPad Air

| Hardware | Driver | In the j96 13.7 kernel? | In refract |
| --- | --- | --- | --- |
| PMU d2045 | AppleD2045PMU | No | **To port**; models exist in D2089 (j72) and D2186 (n56). Critical to boot |
| Panel | ApplePinotLCD | No | Ported for n56 |
| Display power | AppleChestnutDisplayPMU | No | Ported for n56 |
| MIPI DSI bus | AppleSamsungMIPIDSI | No | Already in j72's list, unused there (its panel is eDP) |
| Backlight lm3534 | AppleLMBacklight | Yes | Verify |
| Touch | AppleMultitouchSPIC1F57 (parameters) | No | Take them from the n53 kernel, as j85 does |
| Audio | AppleCS42L67Audio | No | Ported for n56 |
| Amp | AppleCS35L19Amp | Yes | Same as j85 |
| Touch ID | AppleMesaSEPDriver + sensor | Yes | SEP bridge needs adapting |
| Wi-Fi | BCM43342 (`cabernet`) | — | j72 uses BCM4324: firmware and `4324b5` paths change |

### The big item: kernel port config

The 5s 12.5.8 kernel is `kernelcache.release.iphone6`, **different** from the iPad A7's
`kernelcache.release.ipad4`. The addresses in `patches/shared/impl/carry/native13.py` are for the iPad
kernel and do **not** apply. They must be re-derived with refract's epitaxy matcher against the iphone6
kernel. j85 could reuse j72's config only because it shares the same ipad4 kernel; n53 cannot.

## Work order

1. `devices/n53.py`, `ports/n53.py` (experimental, `default_placement: new`) and `donor_whitelist`. *(done)*
2. Re-derive the kernel port config for the iphone6 kernel; add the 5s-only drivers.
3. First boot: look for display, touch and console.
4. j96 userland bring-up: GPU, Wi-Fi, Bluetooth, sensors.
5. Audio, baseband, camera. Touch ID last.

## Rules

- IPSWs on the USB drive; checkout and build on the internal SSD (APFS).
- Full backup before writing to any device. Boot always tethered. Log every attempt.
