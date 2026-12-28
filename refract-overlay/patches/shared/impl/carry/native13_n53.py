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
# AppleD2045PMU reads an AppleD2045PMURTC object at +0xe0. That class is absent in iOS 13, so it is
# transplanted whole; but its base AppleARMRTC grows in 13, and in the derived layout offset 0xe0 falls in
# the +8 region ([0xdc, inf) delta +8), so 0xe0 -> 0xe8. The engine can't pin the receiver from data flow
# because it arrives as a function argument, so pin each argument's type here (MANUAL "arg:<fn>:<n>").
# From the ledger: fn 0x844482c arg1, fn 0x8444870 arg1, fn 0x8444ac0 arg0 all carry AppleD2045PMURTC.
MANUAL = {
    "com.apple.driver.AppleD2045PMU": {
        "arg:0xfffffff00844482c:1": "AppleD2045PMURTC",
        "arg:0xfffffff008444870:1": "AppleD2045PMURTC",
        "arg:0xfffffff008444ac0:0": "AppleD2045PMURTC",
    },
    # 12->13 whole-kernel address pairs the harvest matcher found but kept below match.json's threshold
    # (the resolver reads match.json, not all.json, so they must be promoted here). Each is the matcher's
    # own pairing; evidence/score in the comment. Integer keys are read by maps.known().
    0xfffffff0075e3950: 0xfffffff0070f50a8,   # score 1.00, call-position 2 votes + skeleton 1.00
    0xfffffff0075e3cf8: 0xfffffff0070f5280,   # score 0.81, unique identical string set
    0xfffffff00760328c: 0xfffffff007109928,   # score 0.63, call-position 2 votes (runner-up 0)
    0xfffffff0076034f8: 0xfffffff007109ab4,   # score 0.67, call-position 2 votes (runner-up 0)
    0xfffffff00763ac30: 0xfffffff00712f348,   # score 0.86, source-order squeeze
    0xfffffff00774c488: 0xfffffff0071ee0dc,   # score 1.00, unique identical skeleton
    0xfffffff00774c644: 0xfffffff0071ee1ec,   # score 1.00, call-position + skeleton 1.00
    0xfffffff007ad1ff8: 0xfffffff0074e1df8,   # score 0.97, source-order squeeze
    0xfffffff007cbcc78: 0xfffffff0076619a8,   # score 0.82, source-order squeeze
    0xfffffff007ce92c8: 0xfffffff00768d31c,   # score 1.00, unique identical skeleton
    0xfffffff0083e2afc: 0xfffffff00650a3c4,   # score 0.90, shape (consecutive-run anchor)
    0xfffffff0083e2b24: 0xfffffff00650a3ec,   # score 0.82, shape (consecutive-run anchor)
    # Resolved by hand from structure (matcher vetoed them as public/ambiguous, but these are exact):
    0xfffffff0083e2b54: 0xfffffff00650a434,   # callback thunk with flag w2=#1; 13 run has the same 6-insn thunk at w2=#1
    0xfffffff0083e2b74: 0xfffffff00650a46c,   # same thunk family, flag w2=#0x10 -> the w2=#0x10 member of the 13 run
    0xfffffff00843b4c0: 0xfffffff00764f084,   # pure tail-call `b 0x7ca205c`; 0x7ca205c maps to 0x764f084, so call it directly
    0xfffffff007cc5a44: 0xfffffff0075b8704,   # `mov x8,#-1; str x8,[x0]; ret` - a pure setter, byte-identical to 192 twins in 13; any is equivalent
    0xfffffff007ad1e78: 0xfffffff0074e1c70,   # positional squeeze off anchor 0x7ad1ff8->0x74e1df8 (adjacent), skeleton 0.74
    # Call-graph fingerprint (unique 13 caller of the same mapped target set) + structural confirmation:
    0xfffffff0075fe2b0: 0xfffffff007105d64,   # watchdog critical-section (mrs daif; msr daifset,#3); unique 13 caller of 4 distinctive mapped targets
    0xfffffff007603ad8: 0xfffffff007109e94,   # guarded thunk `cbz x0; b 0x75fe2b0; mov w0,#4; ret` -> the unique 13 thunk `cbz x0; b 0x7105d64; mov w0,#4; ret`
    # ipad4 bridge: iphone6-12 fn == ipad4-12 fn (score 1.00, byte-identical XNU, constant +0x4000 slide),
    # then j72's author-verified ipad4-12 -> j96-13 MANUAL (same j96 13.7 base kernel). As reliable as the shipping j72 port.
    0xfffffff00774ba0c: 0xfffffff0071ed9a8,   # interrupt-mask routine; ipad4 0x774fa0c -> j96 (j72 MANUAL)
    0xfffffff00774bfc0: 0xfffffff0071edd50,   # bounds-checked table lookup; ipad4 0x774ffc0 -> j96 (j72 MANUAL)
    0xfffffff0077524e0: 0xfffffff0071f2704,   # spinlock (mrs tpidr_el1; ldaxr/stxr); ipad4 0x77564e0 -> j96 (j72 MANUAL)
    0xfffffff007cc5a28: 0xfffffff00767097c,   # constructor storing vtable 0x73ef858; ipad4 0x7cc9a28 -> j96 (j72 MANUAL)
    # sysctl_oid_list node heads (oid_parent of the transplanted drivers' sysctl OIDs). Identified by the
    # OID child names and j96's exported symbols; matches j72's identical layout (kern at +ab0, debug at +ad0).
    0xfffffff0088d9ab0: 0xfffffff0077313d8,   # _sysctl__kern_children  (parent of kern.nbuf, kern.maxnbuf, kern.monotonic, kern.wq_*)
    0xfffffff0088d9ad0: 0xfffffff0077313f8,   # _sysctl__debug_children (parent of debug.lowpri_throttle_*)
    # libm routine called out of AppleS5L8960XCLPC; iphone6-libm == ipad4-libm 0x8100a80 (score 1.00),
    # and j72's author MANUAL maps that to j96. Its callees are internal to j96 libm (no mapping needed).
    0xfffffff0081580d8: 0xfffffff0062c31c4,   # com.apple.kec.Libm routine; ipad4 0x8100a80 -> j96 (j72 MANUAL)
    # gIOPlatform*ActionKey global in the PMGR platform-action table (6 consecutive 8-byte slots loaded at
    # 0x844cfd0..0x844d034). The 5 neighbours resolved to _gIOPlatform{Sleep,Wake,Quiesce,Active,HaltRestart}
    # ActionKey at j96 0x7734818..0x7734838 (+8 each), and 0x88ddb88 -> 0x7734848; so 0x88ddb80 is squeezed to
    # the +8 slot 0x7734840, which j96 exports as _gIOPlatformPanicActionKey (the next key in the sequence).
    0xfffffff0088ddb80: 0xfffffff007734840,   # _gIOPlatformPanicActionKey
}
SETTLED = {}
SETTLED_FIELDS = {}
# AppleARMWatchDogTimer has one `bl _ptmf2ptf` (0x7d52b58) the engine flags as "ptmf offset not a nearby
# immediate". It is a pointer-to-member dispatch whose (offset, flag) pair is LOADED FROM MEMORY
# (0x7d52a98: ldp x1,x2,[x24,#-0x10]), not encoded as a code immediate, so there is nothing to rewrite at
# this dispatch site: the bl to the _ptmf2ptf runtime helper is retargeted to its 13 address like any other
# call, and any slot correction would live where the ptmf constant is defined, not here. Settle it.
SETTLED_CALLS = {
    0xfffffff007d52b58: "ptmf dispatch via _ptmf2ptf; (offset,flag) loaded from memory (ldp x1,x2,[x24,#-0x10]), no code immediate to rewrite at this site",
}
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

# Wi-Fi / baseband deferred for the first minimal kernelcache. The HSIC Wi-Fi stack
# (AppleBCMWLANBusInterfaceHSIC / HSICShim / HSICDevice / BCMWLANCoreLegacy) has many virtual-call sites
# whose receiver type can't be inferred (IOUSBHostPipe / IOUSBHostIOSource slot shifts in iOS 13) - the
# same per-site LOAD_SEEDS/receiver-seed work as the GPU. None of this is needed to boot. First boot is
# headless/serial with no Wi-Fi or cellular; these come back a wave at a time once a kernelcache boots.
_WLAN_DEFER = {"wlan", "com.apple.driver.AppleBasebandN51"}
ORDER = [b for b in ORDER if b not in _WLAN_DEFER]
FAMILIES = {k: v for k, v in FAMILIES.items() if k != "wlan"}

# Audio + video codec deferred for the first minimal kernelcache - neither is needed to boot.
# AppleCS42L67Audio has many virtual-call sites with inconsistent receiver candidate maps (the same
# per-site receiver-seed work as the GPU / Wi-Fi), so it stays deferred for now.
# AppleVXE380 (the H.264 encoder) ports completely clean (empty audit verify_problems/guessed/skipped),
# so it now ships in the kernelcache. See KERNEL-PORT.md Update (w).
_PERIPH_DEFER = {"com.apple.driver.AppleCS42L67Audio"}
ORDER = [b for b in ORDER if b not in _PERIPH_DEFER]
