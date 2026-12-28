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
# FINAL (Update y): the 5 remaining items were chased to ground and all 5 are
# DEVICE-GATED — each receiver is an object created/registered at RUNTIME, so its class
# is not in the file image and cannot be typed statically without guessing (data-abort
# risk):
#   * slot 0x5d8 (0x86362f4, 0x863ecf0): receiver = return of the AppleEmbeddedAudio
#     registry lookup 0x7f088d4, keyed by the bss chained ptr [0x74603e8]; the returned
#     class depends on what was registered at boot. Candidate shifts differ ([188,191]).
#   * slot 0x5a0 (0x863d9c4): receiver = (global [0x7466140])->slot0x60(); [0x7466140]
#     holds a bss singleton at 0x88e2fd8 (not file-backed).
#   * slot 0x208 (0x863df54, conditional vs IOHIDElementPrivate): receiver x21 =
#     (global [0x73e1ea8])->slot0x60(); [0x73e1ea8] holds a bss singleton at 0x88dd098.
#   * slot 0x9e8 (0x8635864, conditional vs AppleEmbeddedAudio): the enclosing function
#     is a bss-global-driven C helper (0x890e1a0/0x88df9a0); its x19/x22 are runtime
#     objects, not a static `this`.
# No writer stores a static `new <Class>` into those globals (checked), so the singleton
# classes are only knowable from a booting device. Resolving these needs on-device serial
# observation — the same wall as the cross-kernel maps for GPU/Wi-Fi/ADBE0/baseband.
# Unlike those, audio has NO J72 twin (iPad Air used MAX98711, the 5s uses CS42L67), so
# there is no seed-port shortcut either. See KERNEL-PORT.md "Update (s)"/"Update (y)".
# =============================================================================
# ORDER: green + "com.apple.driver.AppleCS42L67Audio"
# FIELD_SEEDS additions (device-local private classes, verified via their vtables):
#   ("AppleCS42L67Audio", 0x238): "AppleCS42L67MikeyBus"   # vtable 0x7570338
#   ("AppleCS42L67Audio", 0x250): "AppleCS42L67Mikey"      # vtable 0x756f9f8
