"""n53 (iPhone 5s) iOS 13 kernel port config — WORK IN PROGRESS.

The automatic function matcher stage already works against the iphone6 12.5.8 kernel: reusing J72's kext
plan but pointing K12 at the 5s kernel, epitaxy matched 37,248 functions and 45,915 data objects against
the J96 13.7 kernel in ~21 s (see LOG.md 2026-12-27).

What this config still needs before it can build a working kernelcache (all iphone6-specific, J72's values
are for the ipad4 kernel and do NOT apply):
  - the manual fact tables: CTOR12/PURE12 ranges, kernel12.py address map, SITE_SEEDS, FACTS, KEPT_VSLOTS,
    VIRTUAL lo/hi code ranges — re-derive against the iphone6 kernel;
  - device-specific drivers absent from the iPad: AppleD2045PMU, ApplePinotLCD, AppleChestnutDisplayPMU,
    AppleCS42L67Audio, AppleMultitouchSPIC1F57 parameters;
  - ORDER/FAMILIES reviewed for the 5s driver set.
"""
from patches.shared.impl.carry.native13 import *  # noqa: F401,F403

NAME = "n53-ios13"
K12_PATH = "n53-16H88/kernel.raw"   # iphone6 12.5.8 (J72 is ipad4)
# K13_PATH stays J96 13.7
# TODO: replace the imported ipad4 fact tables with iphone6-derived ones.
