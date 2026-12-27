"""Systems installable on N53 (iPhone 5s). Follows J72 (ports/j72.py): the kernel base is the iPad mini 4
(J96) 13.7, the missing A7 drivers are transplanted from this device's 12.5.8 kernel, and userland is J96.

Status: experimental, never built, never run on a device. Every stage except `list` needs `--allow-experimental`.

Key differences from J72 (all open work, not drop-in):
  1. Not the same kernel. N53's 12.5.8 is kernelcache.release.iphone6; J72's is kernelcache.release.ipad4.
     Every address, vtable slot and fact table in patches/shared/impl/carry/native13.py is for the ipad4
     kernel; N53 must be re-matched and re-verified against the iphone6 kernel with epitaxy (this is the
     main effort for this device). J85 could reuse J72's config only because it shares the ipad4 kernel.
  2. iPhone model files are named for N53, and RegulatoryImages are split by model A/B (N51/N53); the
     existing device/s5l8960x rootfs/model_files.py is written for the iPad's single image and must change.
  3. The first target does not enable baseband (the modem path is the most uncertain, and the no-baseband
     route is simplest, as with J85). The modem firmware matches J72 (Mav7Mav8-10.80.02); once the module
     is known healthy, add "baseband" back to features and provide a baseband volume.
  4. 4" screen (1136x640): the device tree must be tuned for N53; J72 is a 2048x1536 iPad.
  5. userland is J96 (iPad mini 4) to bring up the boot path first; it can later switch to the iPhone SE
     (N69) 13.7 userland (also 4"), but that touches the device/s5l8960x patches that are written for J96
     (GPU, camera, motion, trustcache), so it is a later optimization, not part of the first target.
"""

PORTS = {
    "ios13": {
        "experimental": True,           # never built, never run on a device
        "default_placement": "new",     # do not overwrite stock iOS 12 (the only fallback system)
        "patch_groups": ["shared", "system/ios13", "device/s5l8960x", "device/s5l8960x/ios13"],
        "userland": "j96",
        "ramdisk_port": 2222,
        "trustcache_builder": "patches.device.s5l8960x.ios13.impl.rootfs.trustcache",
        "source_profiles": {
            "j96": {"build": "17H35", "rootfs_entry": "038-68261-036.dmg",
                    "ipsw": "iPad_64bit_TouchID_13.7_17H35_Restore.ipsw"},
            "j97": {"build": "17H35", "ipsw": "iPad_64bit_TouchID_13.7_17H35_Restore.ipsw"},
        },
        "derived": {
            "j96_kernel": "j96-17H35/KernelCache",
            "trustcache": "j96-17H35/StaticTrustCache",
            "j97_dt": "j97-17H35/DeviceTree.jsonc",
            "native_dt": "n53-16H88/DeviceTree.jsonc",
            "n53_kernel12": "n53-16H88/kernel.raw",
        },
        "donors": {"apfs14": "projects/dualra1n-bin/apfsios14"},   # iOS 14 fsck + apfs.fs
        "bases": {"dt": "dt.base", "kc": "kc.j96_clean"},
        "patches": [],
        # factorydata: only A8 devices have it; this one does not
        "exclude": ["rootfs.factorydata"],
        # first target has no baseband: bring up boot, display, touch, Wi-Fi, Bluetooth first
        "features": ["core", "wifi", "bluetooth", "checkra1n"],
    },
}
