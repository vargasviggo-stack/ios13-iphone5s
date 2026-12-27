"""Donor whitelist to snapshot from the device's SystemA (grouped by version; the union is the snapshot set).

Same rule as device/j72 and device/j85 donor_whitelist: list only paths unique to the device that cannot be
re-derived from the IPSW. Before overwriting the System volume, the full union must be snapshotted; a missing
source refuses the overwrite. So this list may contain ONLY paths verified to exist on a real s1
(12.5.8 / 16H88). The list below was adapted from J72's and is **not yet verified on real N53 hardware** —
confirm each path on the first ramdisk entry before allowing an overwrite.

Two iPhone-vs-iPad differences (see PORTING-NOTES.md):
  1. Model files use the iPhone name (N53), not J72.
  2. RegulatoryImages are split by model A/B (N51/N53) on iPhones; the iPad has a single image. The existing
     device/s5l8960x rootfs/model_files.py is written for the iPad's single image and must change for iPhone.
     This is an N53 open item.
"""

WHITELIST = {
    "ios13": (
        # version check: the device version must be readable before overwriting, to validate the snapshot source
        "System/Library/CoreServices/SystemVersion.plist",
        # Wi-Fi (BCM43342, cabernet) and touch (N51/N53 .mtprops) firmware, whole directory
        "usr/share/firmware",
        # Bluetooth tools
        "usr/sbin/BlueTool",
        "usr/sbin/bluetoothd",
        # model files (N53)
        "System/Library/LaunchDaemons/com.apple.jetsamproperties.N53.plist",
        "System/Library/Frameworks/MediaToolbox.framework/N53",
        "System/Library/PrivateFrameworks/ACTFramework.framework/N53",
        "System/Library/ProductDocuments/RegulatoryImages",
        "System/Library/Watchdog/ThermalMonitor.bundle/N53AP.bundle/Info.plist",
        "Library/Audio/Tunings/N53",
        # Mav7Mav8 baseband firmware and this device's tickets (bbticket.der, personalized sbl1.mbn)
        "usr/local/standalone/firmware/Baseband/Mav7Mav8",
        # this device's personalized SEP firmware (the ramdisk loads SEP; encrypted Data and systembag depend on it)
        "usr/standalone/firmware/sep-firmware.img4",
    ),
}
