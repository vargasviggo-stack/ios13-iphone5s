# =============================================================================
# WORK IN PROGRESS — Wi-Fi (BCMWLAN HSIC stack) seed-port. NOT WIRED INTO BUILD.
#
# This is J72's entire BCMWLAN seed set, translated to the iphone6 (n53) kernel
# by each kext's constant slide and verified byte-identical per seed:
#   AppleBCMWLANCoreLegacy / BusInterfaceHSIC / BusInterfaceHSICShim / IO80211Family : +0x5968
#   AppleBCMWLANHSICDevice : -0x23260
# Every address-keyed seed below was checked: the instruction word at the
# translated iphone6 address equals the word at J72's ipad4 address (0 mismatches
# across 13 RECEIVER + 67 SITE + 1 CALL + 8 LOAD + 3 MANUAL + 35 SETTLED_CALLS).
# (class,offset) FIELD_SEEDS are device-independent and copied verbatim, plus one
# new one found for n53: ("AppleBCMWLANCore",0xa78) -> AppleBCMWLANIO80211APSTAInterface
# (the object in Core+0xa78 whose 0x2ac/0x2a8 flags word two leaf fns touch).
#
# RESULT: with these, the whole wlan family rewrites with a FULLY CLEAN ledger
# (0 undecided, was 119). It then stops at the cross-kernel correspondence phase:
#   "19 old-kernel addresses have no 12->13 mapping"
# 15 are in IO80211Family (several are `ldr x0,[x0,#0x160]; ret` thunks), 4 are
# kernel text. The matcher's verdict on them:
#   code-sig unique (verify): 0x7ae4364->0x74ee10c, 0x7fc1eb8->0x7500510, 0x7fcc1ec->0x717886c
#   ambiguous (2..171 identical masked candidates): 0x7fb9db8, 0x7fb9ef0, 0x7fb9f04,
#       0x7fb9fbc, 0x7fc0da0, 0x7fcc330
#   xref not unique: 0x7857734, 0x7857750, 0x785b750, 0x7fb9d70, 0x7fb9d94,
#       0x7fb9df0, 0x7fba0d8, 0x7fba0f8, 0x7fc2958, 0x7fc2990
# This is the SAME risky blocker as ADBE0's 3 IOMFG maps — a wrong address is a
# device data-abort — so wlan is NOT shipped. The 3 code-sig candidates are the
# only safe-ish leads and still need per-instruction verification. See KERNEL-PORT.md
# "Update (u)". The generator lives in the session scratchpad (wlan_seed_port.py).
# =============================================================================

from patches.shared.impl.carry.native13_n53 import *   # noqa
from patches.shared.impl.carry import native13_n53 as _b
from patches.shared.impl.carry import native13 as _j72
ORDER = _b.ORDER + ["wlan"]
FAMILIES = {**_b.FAMILIES, "wlan": _j72.FAMILIES["wlan"]}
RECEIVER_SEEDS = {
    "com.apple.driver.AppleBCMWLANCoreLegacy": {
        0xfffffff00806c910: {0: 'AppleBCMWLANProximityInterface'},
        0xfffffff00801ba8c: {0: 'AppleBCMWLANCore'},
        0xfffffff00801ca94: {0: 'AppleBCMWLANCore'},
        0xfffffff00802aea8: {0: 'AppleBCMWLANCore'},
        0xfffffff0080584e4: {1: 'AppleBCMWLANCore'},
        0xfffffff00805b220: {1: 'AppleBCMWLANCore'},
        0xfffffff00805b2e0: {1: 'AppleBCMWLANCore'},
        0xfffffff00805c930: {1: 'AppleBCMWLANCore'},
        0xfffffff008007c6c: {0: 'AppleBCMWLANCore'},
        0xfffffff00801c418: {0: 'AppleBCMWLANCore'},
        0xfffffff007ffa048: {3: 'AppleBCMWLANIO80211VirtualInterface'},
        0xfffffff007ffaa0c: {3: 'AppleBCMWLANIO80211VirtualInterface'},
        0xfffffff007ff9778: {2: 'AppleBCMWLANIO80211VirtualInterface'},
    },
}
SITE_SEEDS = { **_b.SITE_SEEDS, 0xfffffff0084455d8: 'IOUSBHostDevice', 0xfffffff00801fe24: 'AppleBCMWLANIO80211VirtualInterface', 0xfffffff008062c98: 'AppleBCMWLANIO80211VirtualInterface', 0xfffffff00806d174: 'AppleBCMWLANProximityInterface', 0xfffffff00806f314: 'AppleBCMWLANCore', 0xfffffff0080b4214: 'AppleBCMWLANCore', 0xfffffff00807369c: 'AppleBCMWLANCore', 0xfffffff0080756e4: 'AppleBCMWLANCore', 0xfffffff0080758ec: 'AppleBCMWLANCore', 0xfffffff007fef218: 'AppleBCMWLANBusInterface', 0xfffffff007ff9b10: 'AppleBCMWLANBusInterface', 0xfffffff007ff9b28: 'AppleBCMWLANBusInterface', 0xfffffff007ff9b48: 'AppleBCMWLANBusInterface', 0xfffffff007ff9b50: 'AppleBCMWLANBusInterface', 0xfffffff007ff9b78: 'AppleBCMWLANBusInterface', 0xfffffff007ff9b90: 'AppleBCMWLANBusInterface', 0xfffffff007ff9bb0: 'AppleBCMWLANBusInterface', 0xfffffff007ff9bb8: 'AppleBCMWLANBusInterface', 0xfffffff008001a7c: 'AppleBCMWLANBusInterface', 0xfffffff008001a94: 'AppleBCMWLANBusInterface', 0xfffffff008001ab4: 'AppleBCMWLANBusInterface', 0xfffffff008001abc: 'AppleBCMWLANBusInterface', 0xfffffff00805cabc: 'AppleBCMWLANBusInterface', 0xfffffff0080137a8: 'AppleBCMWLANBusInterface', 0xfffffff0080137e0: 'AppleBCMWLANBusInterface', 0xfffffff00801a77c: 'AppleBCMWLANBusInterface', 0xfffffff00801a7a0: 'AppleBCMWLANBusInterface', 0xfffffff00801a7f4: 'AppleBCMWLANBusInterface', 0xfffffff00801a820: 'AppleBCMWLANBusInterface', 0xfffffff00801a854: 'AppleBCMWLANBusInterface', 0xfffffff00802d6e0: 'AppleBCMWLANBusInterface', 0xfffffff00802d6f8: 'AppleBCMWLANBusInterface', 0xfffffff00802d718: 'AppleBCMWLANBusInterface', 0xfffffff00802d720: 'AppleBCMWLANBusInterface', 0xfffffff008032c44: 'AppleBCMWLANBusInterface', 0xfffffff008032c58: 'AppleBCMWLANBusInterface', 0xfffffff008032ce0: 'AppleBCMWLANBusInterface', 0xfffffff008033f8c: 'AppleBCMWLANBusInterface', 0xfffffff008057554: 'AppleBCMWLANBusInterface', 0xfffffff008057628: 'AppleBCMWLANBusInterface', 0xfffffff008057650: 'AppleBCMWLANBusInterface', 0xfffffff008057678: 'AppleBCMWLANBusInterface', 0xfffffff0080577a8: 'AppleBCMWLANBusInterface', 0xfffffff008057820: 'AppleBCMWLANBusInterface', 0xfffffff0080620d0: 'AppleBCMWLANBusInterface', 0xfffffff0080620e8: 'AppleBCMWLANBusInterface', 0xfffffff008062108: 'AppleBCMWLANBusInterface', 0xfffffff008062110: 'AppleBCMWLANBusInterface', 0xfffffff008062448: 'AppleBCMWLANBusInterface', 0xfffffff008062460: 'AppleBCMWLANBusInterface', 0xfffffff008062480: 'AppleBCMWLANBusInterface', 0xfffffff008062488: 'AppleBCMWLANBusInterface', 0xfffffff00806c704: 'AppleBCMWLANBusInterface', 0xfffffff00806c7e4: 'AppleBCMWLANBusInterface', 0xfffffff008071728: 'AppleBCMWLANBusInterface', 0xfffffff008071744: 'AppleBCMWLANBusInterface', 0xfffffff008073d70: 'AppleBCMWLANBusInterface', 0xfffffff008073dac: 'AppleBCMWLANBusInterface', 0xfffffff008073df0: 'AppleBCMWLANBusInterface', 0xfffffff008073e2c: 'AppleBCMWLANBusInterface', 0xfffffff008073efc: 'AppleBCMWLANBusInterface', 0xfffffff008073f38: 'AppleBCMWLANBusInterface', 0xfffffff008073fc4: 'AppleBCMWLANBusInterface', 0xfffffff008074000: 'AppleBCMWLANBusInterface', 0xfffffff0080af4d4: 'IOUSBHostPipe', 0xfffffff0080af4e8: 'IOUSBHostPipe', 0xfffffff0080af71c: 'IOBufferMemoryDescriptor' }
FIELD_SEEDS = { **_b.FIELD_SEEDS, ('AppleBCMWLANCore', 7064): 'IO80211Interface', ('AppleBCMWLANCore', 7072): 'AppleBCMWLANProximityInterface', ('AppleBCMWLANProximityInterface', 2536): 'AppleBCMWLANCore', ('AppleBCMWLANBusInterfaceHSICShim', 208): 'IOUSBHostPipe', ('AppleBCMWLANBusInterfaceHSICShim', 216): 'IOUSBHostPipe', ('AppleBCMWLANBusInterfaceHSICShim', 224): 'IOUSBHostPipe', ('AppleBCMWLANCore', 0xa78): 'AppleBCMWLANIO80211APSTAInterface' }
CALL_SEEDS = { **_b.CALL_SEEDS, 0xfffffff00800144c: 'AppleBCMWLANIO80211VirtualInterface' }
LOAD_SEEDS = { **_b.LOAD_SEEDS, 0xfffffff00803b574: 'AppleBCMWLANCore', 0xfffffff00803c950: 'AppleBCMWLANCore', 0xfffffff00803ec20: 'AppleBCMWLANCore', 0xfffffff008044e1c: 'AppleBCMWLANCore', 0xfffffff008051af0: 'AppleBCMWLANCore', 0xfffffff0080523b8: 'AppleBCMWLANCore', 0xfffffff008068458: 'AppleBCMWLANCore', 0xfffffff0080333c4: 'AppleBCMWLANCore' }
MANUAL = { **_b.MANUAL }
MANUAL["com.apple.driver.AppleBCMWLANCoreLegacy"] = { **MANUAL.get("com.apple.driver.AppleBCMWLANCoreLegacy", {}), 'load:0xfffffff008072774': 'AppleBCMWLANCore', 'load:0xfffffff00802fecc': 'AppleBCMWLANCore', 'load:0xfffffff007ff1d14': 'AppleBCMWLANCore' }
SETTLED_CALLS = { **_b.SETTLED_CALLS,
    0xfffffff0080ae3f0: 'IOCommandGate::commandSleep/commandWakeup（事件, [期限,] 0）',
    0xfffffff0080ae490: 'IOCommandGate::commandSleep/commandWakeup（事件, [期限,] 0）',
    0xfffffff0080ae52c: 'IOCommandGate::commandSleep/commandWakeup（事件, [期限,] 0）',
    0xfffffff0080ae5c0: 'IOCommandGate::commandSleep/commandWakeup（事件, [期限,] 0）',
    0xfffffff0080ae64c: 'IOCommandGate::commandSleep/commandWakeup（事件, [期限,] 0）',
    0xfffffff0080aeb9c: 'IOCommandGate::commandSleep/commandWakeup（事件, [期限,] 0）',
    0xfffffff0080af334: 'IOCommandGate::commandSleep/commandWakeup（事件, [期限,] 0）',
    0xfffffff0080b30b0: 'HSIC 自己不碰 USB 管道（都在 Shim 里）：命令门的 sleep/wakeup、字典 setObject、数组 getObject、总线包对象',
    0xfffffff0080bae14: 'HSIC 自己不碰 USB 管道（都在 Shim 里）：命令门的 sleep/wakeup、字典 setObject、数组 getObject、总线包对象',
    0xfffffff0080baffc: 'HSIC 自己不碰 USB 管道（都在 Shim 里）：命令门的 sleep/wakeup、字典 setObject、数组 getObject、总线包对象',
    0xfffffff0080bae3c: 'HSIC 自己不碰 USB 管道（都在 Shim 里）：命令门的 sleep/wakeup、字典 setObject、数组 getObject、总线包对象',
    0xfffffff0080b4970: 'HSIC 自己不碰 USB 管道（都在 Shim 里）：命令门的 sleep/wakeup、字典 setObject、数组 getObject、总线包对象',
    0xfffffff0080bae64: 'HSIC 自己不碰 USB 管道（都在 Shim 里）：命令门的 sleep/wakeup、字典 setObject、数组 getObject、总线包对象',
    0xfffffff0080b3cf4: 'HSIC 自己不碰 USB 管道（都在 Shim 里）：命令门的 sleep/wakeup、字典 setObject、数组 getObject、总线包对象',
    0xfffffff0080b3d10: 'HSIC 自己不碰 USB 管道（都在 Shim 里）：命令门的 sleep/wakeup、字典 setObject、数组 getObject、总线包对象',
    0xfffffff0080b3d30: 'HSIC 自己不碰 USB 管道（都在 Shim 里）：命令门的 sleep/wakeup、字典 setObject、数组 getObject、总线包对象',
    0xfffffff0080b3d4c: 'HSIC 自己不碰 USB 管道（都在 Shim 里）：命令门的 sleep/wakeup、字典 setObject、数组 getObject、总线包对象',
    0xfffffff0080b3c70: 'HSIC 自己不碰 USB 管道（都在 Shim 里）：命令门的 sleep/wakeup、字典 setObject、数组 getObject、总线包对象',
    0xfffffff0080b3cac: 'HSIC 自己不碰 USB 管道（都在 Shim 里）：命令门的 sleep/wakeup、字典 setObject、数组 getObject、总线包对象',
    0xfffffff0080b6b30: 'HSIC 自己不碰 USB 管道（都在 Shim 里）：命令门的 sleep/wakeup、字典 setObject、数组 getObject、总线包对象',
    0xfffffff0080ba910: 'HSIC 自己不碰 USB 管道（都在 Shim 里）：命令门的 sleep/wakeup、字典 setObject、数组 getObject、总线包对象',
    0xfffffff0080c2bcc: 'HSIC 自己不碰 USB 管道（都在 Shim 里）：命令门的 sleep/wakeup、字典 setObject、数组 getObject、总线包对象',
    0xfffffff0080baaf8: 'HSIC 自己不碰 USB 管道（都在 Shim 里）：命令门的 sleep/wakeup、字典 setObject、数组 getObject、总线包对象',
    0xfffffff0080bab80: 'HSIC 自己不碰 USB 管道（都在 Shim 里）：命令门的 sleep/wakeup、字典 setObject、数组 getObject、总线包对象',
    0xfffffff0080baba0: 'HSIC 自己不碰 USB 管道（都在 Shim 里）：命令门的 sleep/wakeup、字典 setObject、数组 getObject、总线包对象',
    0xfffffff0080bac84: 'HSIC 自己不碰 USB 管道（都在 Shim 里）：命令门的 sleep/wakeup、字典 setObject、数组 getObject、总线包对象',
    0xfffffff0080bd500: 'HSIC 自己不碰 USB 管道（都在 Shim 里）：命令门的 sleep/wakeup、字典 setObject、数组 getObject、总线包对象',
    0xfffffff0080bd760: 'HSIC 自己不碰 USB 管道（都在 Shim 里）：命令门的 sleep/wakeup、字典 setObject、数组 getObject、总线包对象',
    0xfffffff0080bd7b4: 'HSIC 自己不碰 USB 管道（都在 Shim 里）：命令门的 sleep/wakeup、字典 setObject、数组 getObject、总线包对象',
    0xfffffff0080c1cf8: 'HSIC 自己不碰 USB 管道（都在 Shim 里）：命令门的 sleep/wakeup、字典 setObject、数组 getObject、总线包对象',
    0xfffffff0080c1fe0: 'HSIC 自己不碰 USB 管道（都在 Shim 里）：命令门的 sleep/wakeup、字典 setObject、数组 getObject、总线包对象',
    0xfffffff0080c2068: 'HSIC 自己不碰 USB 管道（都在 Shim 里）：命令门的 sleep/wakeup、字典 setObject、数组 getObject、总线包对象',
    0xfffffff0080c2df4: 'HSIC 自己不碰 USB 管道（都在 Shim 里）：命令门的 sleep/wakeup、字典 setObject、数组 getObject、总线包对象',
    0xfffffff0080c2e44: 'HSIC 自己不碰 USB 管道（都在 Shim 里）：命令门的 sleep/wakeup、字典 setObject、数组 getObject、总线包对象',
    0xfffffff0080c3180: 'HSIC 自己不碰 USB 管道（都在 Shim 里）：命令门的 sleep/wakeup、字典 setObject、数组 getObject、总线包对象',
}
