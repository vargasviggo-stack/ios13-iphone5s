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
CTOR12 = 0xfffffff007bd8aac                     # iphone6 OSMetaClass ctor (matched to CTOR13)
PURE12 = 0xfffffff007c0340c                     # iphone6 __cxa_pure_virtual stub (ipad4 0x7c0740c - 0x4000)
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

# Keep the SoC-shared families from J72 (pmgr, wlan — same on the 5s); drop the iPad's D2089 family and
# add a minimal D2045 one. The 5s watchdog is a separate real kext (AppleS5L8960XWatchDogTimer), so unlike
# J72 it does not ride inside the PMU family and J72's virtual AppleARMWatchDogTimer is dropped.
FAMILIES = {k: v for k, v in FAMILIES.items() if k != "com.apple.driver.AppleD2089PMU"}  # noqa: F405
FAMILIES["com.apple.driver.AppleD2045PMU"] = dict(
    # The virtual AppleARMWatchDogTimer (base of AppleD2045PMUWatchDogTimer) must be a family member so it
    # is synthesized and provides the base vtable; base class first.
    members=["com.apple.driver.AppleARMWatchDogTimer", "com.apple.driver.AppleD2045PMU"],
    rename_classes=[], rename_bundles={}, depends={}, suffix="A7",
)
VIRTUAL = {
    # AppleD2045PMU contains AppleD2045PMUWatchDogTimer : AppleARMWatchDogTimer, and AppleARMWatchDogTimer
    # (size 0x500, super IOWatchDogTimer) is NOT a class in the J96 13.7 base kernel. Synthesize it as a
    # virtual kext carved from the iphone6 12.5.8 kernel, exactly as J72 does for the iPad. Range derived
    # from the 5s kernel: lo = the class's first own vtable-slot function, hi = the first neighbour-class
    # (AppleARMPWM) function after its metaclass constructor; span 0x1430 (J72's is 0x1438). f7 (slot 7)
    # and the metaclass ctor both fall inside, no neighbour functions intrude. parent = owning 12 bundle.
    "com.apple.driver.AppleARMWatchDogTimer": dict(
        parent="com.apple.driver.AppleARMPlatform",
        lo=0xfffffff007d52158, hi=0xfffffff007d53590,
        note="iphone6 AppleARMWatchDogTimer (0x500); AppleD2045PMUWatchDogTimer inherits it. Range = ctor "
             "to last own metaclass fn; AppleARMPWM's block starts at hi. UNVERIFIED on hardware.",
    ),
}

# --- iphone6 pass: blank the tables keyed by absolute iOS-12 addresses (J72's are ipad4 and do not exist
# here). Automatic inference re-discovers the real iphone6 accesses; genuinely unresolved ones surface in
# ledger.json and get re-seeded against the iphone6 kernel from there. Name/slot/13-side tables are kept.
NOOP_ADDRESSES = frozenset()
KNOWN_META = {}
SITE_SEEDS = {}
RECEIVER_SEEDS = {}
RET_SEEDS = {}
FIELD_PRIOR = {}
FIELD_SEEDS = {}
CALL_SEEDS = {}
LOAD_SEEDS = {}
EXT_RET = {}
SLOT_RET = {}
MANUAL = {}
SETTLED = {}
ACCEPTED = {}

# H6ADBE0 (display back-end) deferred: iphone6 signature inference pins 6 of its functions' params to an
# unnamed private class (vtable 0xfffffff0074f6a08) that needs a registered size or re-derived IOSurface
# site-seeds (J72 pinned ADBE0 receivers to IOSurface). Drop it from the transplant so the rest of the
# pipeline advances; display back-end bring-up is a dedicated later task (see KERNEL-PORT.md).
ORDER = [b for b in ORDER if b != "com.apple.driver.AppleH6ADBE0"]

# CODE_EDITS re-derived for iphone6. J72's AppleSamsungDPTX entry is dropped (the 5s uses SamsungMIPIDSI,
# not DPTX). The AppleBCMWLANCoreLegacy entry is kept and re-derived: iOS 13's apple80211req grew from
# 0x28 to 0x30 and the length is encoded in the ioctl command number, so every movk that builds a command
# (#0x8028 -> #0x8030, i.e. instruction word + 0x100) must be bumped, or the driver rejects every request
# (Wi-Fi gets no MAC and scans nothing). Found the same 14 sites as J72, at the 5s kernel's addresses.
CODE_EDITS = {
    "com.apple.driver.AppleBCMWLANCoreLegacy": {
        0xfffffff007ff97d4: (0x72b00508, 0x72b00608),
        0xfffffff007ff97e4: (0x72b80508, 0x72b80608),
        0xfffffff007ff9960: (0x72b80508, 0x72b80608),
        0xfffffff007ff9a1c: (0x72b00508, 0x72b00608),
        0xfffffff007ff9a2c: (0x72b80508, 0x72b80608),
        0xfffffff007ff9a88: (0x72b00508, 0x72b00608),
        0xfffffff007ff9a98: (0x72b80508, 0x72b80608),
        0xfffffff007ff9e24: (0x72b0050a, 0x72b0060a),
        0xfffffff007ff9ea8: (0x72b0050b, 0x72b0060b),
        0xfffffff007ff9ef4: (0x72b0050b, 0x72b0060b),
        0xfffffff007ffa0b8: (0x72b00508, 0x72b00608),
        0xfffffff007ffa0c8: (0x72b80508, 0x72b80608),
        0xfffffff007ffaa88: (0x72b00508, 0x72b00608),
        0xfffffff007ffaa98: (0x72b80508, 0x72b80608),
    },
}

# GPU stack deferred for the first (headless) build. The AGX G3 drivers need ~34 LOAD_SEEDS (per-site
# base-pointer type data-flow), the heaviest remaining reverse-engineering. Dropping them (with H6ADBE0,
# the display back-end, already deferred) lets family_port complete a kernelcache for the core + PMU +
# display-panel + audio + WLAN + baseband set, so the pipeline produces a real output artifact. GPU accel
# and on-screen graphics are a dedicated later task; first boot is expected to be headless / serial.
_GPU_DEFER = {"com.apple.AGXG3", "com.apple.AGXFirmwareKextG3", "com.apple.iokit.IOAcceleratorFamily"}
ORDER = [b for b in ORDER if b not in _GPU_DEFER]
