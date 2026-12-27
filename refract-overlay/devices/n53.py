"""iPhone 5s Global (N53AP, iPhone6,2, A7/S5L8960X): the device itself, independent of which OS is installed.

native  Last official OS for this device: iOS 12.5.8 (16H88). It is what sits on s1/s2; iBSS/iBEC, the SEP
        firmware, the boot logo and the donor snapshot are all taken from it. The iPhone's 12.5.8 kernel is
        kernelcache.release.iphone6, a different binary from the A7 iPads' kernelcache.release.ipad4: the A7
        driver port config (patches/shared/impl/carry/native13.py) has addresses hardcoded for the iPad kernel,
        so N53 cannot reuse it directly — it must be re-derived against the iphone6 kernel. See docs/n53.
slices  Stock partitions: system, data. Whether a separate baseband volume exists must be confirmed with
        `slots identify` (the A7 iPad 12.5.8 has none; an iPhone may). The first target does not enable the
        baseband feature, so it does not depend on this yet.

All hardware identifiers are taken from this device's 12.5.8 (16H88) IPSW DeviceTree.n53ap (verified against
the extracted DT):
  arm-io,s5l8960x / pmu,d2045 / multi-touch,n51 / audio-control,cs42l67 + amp cs35l19 / charger,n88
  biosensor,mesa (Touch ID) / lcd,pinot / display-pmu,chestnut / mipi-dsim-1,samsung / backlight,lm3534
  Bluetooth bluetooth,n88 (product-id a0120000, same as J72), Wi-Fi over HSIC (BCM43342, firmware prefix
  cabernet), baseband,n41 (Mav7, firmware Mav7Mav8-10.80.02, the same file as the cellular iPad Air).
"""

DEVICE = {
    "id": "n53",
    "name": "iPhone 5s",
    "soc": "s5l8960x",
    "kernel_chip": "s5l8960x",      # the iOS 13 kernel base is the A8 T7000; the version string must say S5L8960X
    "model": "n53ap",
    "product": "iPhone6,2",
    "product_id": "2b39375b336c27517af4d033b22b5aade4b76148",      # device tree /product product-id (iPhone6,2 generic)
    # "cl_platform": TBD,           # CoreLocation hardware enum: read from N53's locationd. Motion is off for now; fill in once confirmed.
    "pmu": "d2045",
    "touch": "multi-touch,n51",
    "codec": "cs42l67",
    "amp": "cs35l19",               # the 13.7 kernel already ships AppleCS35L19Amp (like J85); kept when stripping drivers, per the device def
    "charger": "n88",
    "memory": {"base": 0x800000000, "size": 0x40000000},        # 1 GB

    "native": {
        "version": "12",
        "profile": "n53",
        "build": "16H88",
        "ipsw": "iPhone_4.0_64bit_12.5.8_16H88_Restore.ipsw",
        "rootfs_entry": "038-87199-058.dmg",
    },
    "slices": {"system": 1, "data": 2},     # baseband volume pending `slots identify`
    # files to snapshot from the stock system before overwriting s1
    "donor_whitelist": "patches.device.n53.donor_whitelist",

    # No A7 may be set to boot into DFU by default (see devices/j85.py): afterwards iBEC will not come up,
    # the ramdisk cannot be entered either, and the stock LLB cannot be written back.
    "llb_dfu_blocked": "after the change iBEC will not start, the ramdisk is unreachable, stock LLB cannot be restored",

    "ramdisk": {"version": "12.5.8", "password": "alpine", "port": 2225},
}
