"""n53 (iPhone 5s) iOS 13 kernel port config — WORK IN PROGRESS.

Reuses J72's engine config and overrides what differs on the iphone6 kernel. See KERNEL-PORT.md for status.

Verified working so far (offline, no device):
  - the epitaxy global matcher runs against the iphone6 12.5.8 kernel: 37,248 function pairs +
    45,915 data objects vs the J96 13.7 kernel (~21 s);
  - the prepare pipeline reaches pairs.json, match.json (2317/3168 externals), datamap.json, layouts.json.

Driver-set delta vs J72 (from the real iphone6 kernel kext list), applied to ORDER below:
  - PMU:      AppleD2089PMU        → AppleD2045PMU
  - Display:  SamsungDPTX (eDP)    → ApplePinotLCD + AppleChestnutDisplayPMU (MIPI panel; both ported for N56)
  - Audio:    MAX98711Amp          → AppleCS42L67Audio (codec). CS35L19 amp already ships in J96 13.7,
                                      so it is kept from the donor (like J85), not transplanted.
  - Touch:    SPIC1F15             → SPIC1F57 (personality only; matched from N53's own kernel)
  - Watchdog: AppleARMWatchDogTimer (virtual in J72) → the 5s has a real AppleS5L8960XWatchDogTimer kext.
"""
from patches.shared.impl.carry.native13 import *  # noqa: F401,F403

NAME = "n53-ios13"
K12_PATH = "n53-16H88/kernel.raw"               # iphone6 12.5.8 (J72 is ipad4)
PERSONALITY_SOURCE = "n53-16H88/kernel.raw"     # touch SPIC1F57 parameters come from the 5s kernel
# K13_PATH stays J96 13.7

# The A7 kexts to transplant, iphone6 driver set. Base classes first (families kept contiguous).
ORDER = [
    "pmgr",
    "com.apple.driver.AppleS5L8960XCLPC",
    "com.apple.driver.AppleS5L8960XSmartIO",
    "com.apple.driver.AppleD2045PMU",                 # 5s PMU (was D2089 on the iPad)
    "com.apple.driver.AppleSamsungMIPIDSI",
    "com.apple.driver.ApplePinotLCD",                 # 5s MIPI panel (iPad used DPTX/eDP)
    "com.apple.driver.AppleChestnutDisplayPMU",
    "com.apple.driver.AppleH6ADBE0",
    "com.apple.driver.AppleCS42L67Audio",             # 5s codec (was MAX98711); CS35L19 amp kept from donor
    "com.apple.driver.AppleVXE380",
    "wlan",
    "com.apple.driver.AppleBasebandN51",
    "com.apple.iokit.IOAcceleratorFamily",
    "com.apple.AGXFirmwareKextG3",
    "com.apple.AGXG3",
]

# TODO (iphone6-specific, J72's values do NOT apply — see KERNEL-PORT.md):
#   - FAMILIES: redefine the PMU family for D2045; the 5s watchdog is a real kext
#     (AppleS5L8960XWatchDogTimer, ModuleIndex 154), not the virtual AppleARMWatchDogTimer J72 used.
#   - VIRTUAL: J72's AppleARMWatchDogTimer lo/hi are ipad4 addresses; drop/replace for the 5s.
#   - The 12-side manual tables (CTOR12, PURE12, kernel12 map, SITE_SEEDS, FACTS, KEPT_VSLOTS) are all
#     ipad4 addresses and must be re-derived against the iphone6 kernel as the build surfaces them.
# Until these are done this config does NOT build a usable kernelcache.
FAMILIES = {}        # placeholder: define D2045 + watchdog grouping before building
VIRTUAL = {}         # placeholder: J72's ipad4 watchdog range removed
