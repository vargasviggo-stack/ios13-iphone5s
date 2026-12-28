# =============================================================================
# WORK IN PROGRESS — AppleCS42L67Audio (codec) bring-up. NOT WIRED INTO THE BUILD.
# Layer these over the green native13_n53.py (add CS42L67Audio back to ORDER and
# merge the FIELD_SEEDS). Progress: the two FIELD_SEEDS below type the driver's
# private "Mikey" jack/accessory helper objects and resolve 5 of the ~9 ambiguous
# vcalls + 1 conditional. family_port then stops with 5 undecided vcalls left,
# all on AppleEmbeddedAudio-family objects obtained indirectly:
#   0x86362f4, 0x863ecf0  slot 0x5d8  — receiver = return of AppleEmbeddedAudio
#                                        fn 0xfffffff007f088d4 (a key lookup +
#                                        tailcall) -> needs RET_SEEDS / class id
#   0x863d9c4             slot 0x5a0  — receiver = object reached via global
#                                        [0x7466140] -> slot-0x60 vcall -> this
#   0x8635864            slot 0x9e8   — conditional "if receiver is AppleEmbeddedAudio
#                                        it's wrong" (x22); settle or type it
#   0x863df54            slot 0x208   — conditional "if receiver is IOHIDElementPrivate
#                                        it's wrong" (x21)
# Next pass: identify what AppleEmbeddedAudio 0x7f088d4 returns (its lookup key is a
# chained ptr at [0x74603e8] -> 0x88e2b98) and the global [0x7466140] object's class,
# then RECEIVER_SEEDS/RET_SEEDS those. Pure receiver-typing (safe, no cross-kernel
# address guesses). See KERNEL-PORT.md "Update (s)".
# =============================================================================
# ORDER: green + "com.apple.driver.AppleCS42L67Audio"
# FIELD_SEEDS additions (device-local private classes, verified via their vtables):
#   ("AppleCS42L67Audio", 0x238): "AppleCS42L67MikeyBus"   # vtable 0x7570338
#   ("AppleCS42L67Audio", 0x250): "AppleCS42L67Mikey"      # vtable 0x756f9f8
