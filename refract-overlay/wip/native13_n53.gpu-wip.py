# =============================================================================
# WORK IN PROGRESS — GPU (AGXG3 / IOAcceleratorFamily) seed-port. NOT WIRED IN.
#
# J72's entire AGX seed set, translated to the iphone6 (n53) kernel by each
# kext's constant slide and verified byte-identical per code seed:
#   AGXG3 -0x5668 | IOAcceleratorFamily -0x6320 | AGXFirmwareKextG3 -0x6e30
#   IOAcceleratorFamily2 -0x5668 (base-shared, NOT transplanted; hosts EXT_RET sites)
# Translated+verified: 20 RECEIVER_SEEDS, 14 SITE_SEEDS, 1 CALL_SEEDS, 11 LOAD_SEEDS,
# 4 EXT_RET, 70 SETTLED_CALLS, 3 MANUAL arg:. Verbatim (class-keyed, device-indep.):
# 32 FIELD_SEEDS, 4 SETTLED_FIELDS, 7 SLOT_RET. DROPPED 1 SLOT_RET
# ('AGXAccelerator',0x968 -> plain@0x7592c38) + its SETTLED_PLAIN, because 0x7592c38
# is a KERNEL vtable whose 12->12 address does not translate by a constant kext slide.
#
# RESULT: with these, AGXG3's rewrite LEDGER IS CLEAN (5710 rewrites, 113 guessed,
# 0 undecided, 0 type-contradiction open items). But the BUILD does not finish: the
# GPU hits a *sequence* of base-dependent blockers, because j96-13 is an A8 kernel
# (AGXG4P) and the A7 AGXG3 classes have no base twin. Diagnosed so far:
#
# Blocker 1 (rewrite phase) — "new offset 0x20098 can't be encoded" at AGXG3
#   0x8769338. ROOT-CAUSED: that site is a HARDWARE-REGISTER dump —
#   `ldp x8,x0,[x19,#0x10]; mov w9,#0x20000; ldr w20,[x8,x9]` — reading MMIO at a
#   fixed 0x20000 (128 KB) aperture off x8. x8 IS correctly typed AGXAccelerator,
#   whose real size12 is only 0x1b40, so 0x20000 is far beyond the object and must
#   NOT be field-shifted. But layouts.table() always appends a final interval
#   (size12, INF, size13-size12) — the +0x98 base growth of IOGraphicsAccelerator2
#   extended to INFINITY — so every offset above the class's last field, 0x1fff8 and
#   0x20000 included, gets a bogus +0x98. Only these 2 offsets (one aperture) are
#   affected. CONFIRMED FIX (tested): in rewrite.region(), return no-shift when
#   off >= reg.info12[cls]["size"]. That is a ~2-line *engine* change in rewrite.py
#   (not expressible as PORT config), after which AGXG3 reaches 0 failures.
#
# Blocker 2 (data phase, revealed after fix 1) — "0x717acf0 不是虚成员函数指针项":
#   a transplanted AGXG3 data object holds what the engine treats as a PTMF (pointer-
#   to-member-function) table, but an entry is a direct kernel code pointer the A8
#   base lays out differently; it needs a METHOD_TABLES / DATA_EDITS registration
#   (family_build.py ~953-964). Not yet resolved; more may follow.
#
# So GPU is the mountain: the mechanical seed-port is done, the ledger is clean, but
# finishing it needs refract ENGINE patches (region-tail cap, METHOD_TABLES) that the
# config-only overlay does not currently carry — an architectural decision. See
# KERNEL-PORT.md Updates (v)/(x). Generator: session scratchpad gen_gpu.py.
# =============================================================================

from patches.shared.impl.carry.native13_n53 import *   # noqa
from patches.shared.impl.carry import native13_n53 as _b
from patches.shared.impl.carry import native13 as _j72
ORDER = ["com.apple.iokit.IOAcceleratorFamily","com.apple.AGXFirmwareKextG3","com.apple.AGXG3"] + list(_b.ORDER)
RECEIVER_SEEDS = {
    "com.apple.AGXG3": {
        0xfffffff008745570: {0: 'AGXAccelerator'},
        0xfffffff008745614: {0: 'AGXAccelerator'},
        0xfffffff008745680: {0: 'AGXAccelerator'},
        0xfffffff008745b14: {0: 'AGXAccelerator'},
        0xfffffff008745c60: {0: 'AGXAccelerator'},
        0xfffffff008754664: {1: 'AGXAccelerator'},
        0xfffffff0087528f8: {1: 'AGXMemoryMap'},
        0xfffffff008752a78: {1: 'AGXMemoryMap'},
        0xfffffff008749af4: {0: 'AGXAllocation'},
        0xfffffff0087458c8: {0: 'AGXAccelerator'},
        0xfffffff008745e20: {0: 'AGXAccelerator'},
        0xfffffff008745770: {0: 'AGXAccelerator'},
        0xfffffff008748110: {0: 'AGXAccelerator'},
        0xfffffff008757e04: {1: 'AGXChannel'},
        0xfffffff0087652cc: {0: 'AGXGLContext'},
        0xfffffff008778d98: {0: 'AGXShared'},
        0xfffffff008765150: {0: 'AGXGLContext'},
        0xfffffff00876f5d4: {1: 'AGXAccelerator'},
        0xfffffff00874b320: {0: 'AGXChannel'},
        0xfffffff00874b3f0: {0: 'AGXChannel'},
    },
}
SITE_SEEDS = { **_b.SITE_SEEDS, 0xfffffff008740d90: 'AGXInvalidChannel', 0xfffffff00874e644: 'AGXTAChannelG3_B0', 0xfffffff008750a84: 'AGXTAChannelG3_B0', 0xfffffff008750a98: 'AGXTAChannelG3_B0', 0xfffffff00874e678: 'AGX3DChannelG3_B0', 0xfffffff008750acc: 'AGX3DChannelG3_B0', 0xfffffff008750ae0: 'AGX3DChannelG3_B0', 0xfffffff00874e6ac: 'AGXCLChannelG3_B0', 0xfffffff008750b14: 'AGXCLChannelG3_B0', 0xfffffff008750b28: 'AGXCLChannelG3_B0', 0xfffffff0087726e4: 'IOSurface', 0xfffffff00870b95c: 'IOGraphicsAccelerator', 0xfffffff00870c434: 'IOGraphicsAccelerator', 0xfffffff00870f708: 'IOGraphicsAccelerator' }
CALL_SEEDS = { **_b.CALL_SEEDS, 0xfffffff00873ef00: 'AGXShared' }
LOAD_SEEDS = { **_b.LOAD_SEEDS, 0xfffffff0087733c8: 'AGXAccelerator', 0xfffffff0087734c8: 'AGXAccelerator', 0xfffffff0087734e4: 'AGXAccelerator', 0xfffffff008751e40: 'AGXAllocation', 0xfffffff008757d48: 'AGXAllocation', 0xfffffff008778f20: 'AGXShared', 0xfffffff008778aa8: 'AGXShared', 0xfffffff00877365c: 'AGXResource', 0xfffffff00874e90c: 'AGXTAChannelG3_B0', 0xfffffff00874ea58: 'AGX3DChannelG3_B0', 0xfffffff008750784: 'AGXCLChannelG3_B0' }
EXT_RET = { **_b.EXT_RET, 0xfffffff008739910: 'AGXAllocation', 0xfffffff0087259f0: 'AGXResource', 0xfffffff0087243ac: 'AGXResource', 0xfffffff008721560: 'IOAccelFIFOChannel2' }
FIELD_SEEDS = { **_b.FIELD_SEEDS, ('IOAccelTask', 16): 'AGXAccelerator', ('AGXEventMachine', 16): 'AGXAccelerator', ('AGXCommandQueue', 1744): 'AGXTAChannelG3_B0', ('AGXCommandQueue', 1752): 'AGX3DChannelG3_B0', ('AGXCommandQueue', 1760): 'AGXCLChannelG3_B0', ('AGXAccelerator', 768): 'AGXEventMachine', ('AGXAccelerator', 336): 'AGXGartG3ThruG9', ('AGXMemoryMap', 136): 'AGXGartG3ThruG9', ('AGXMemoryMap', 128): 'AGXAccelerator', ('AGXAccelerator', 4704): 'AGXPerfCtrSamplerPreG10', ('AGXAllocation', 192): 'IOBufferMemoryDescriptor', ('AGXParameterBufferBlock', 48): 'IOBufferMemoryDescriptor', ('IOAccelDevice2', 264): 'AGXAccelerator', ('IOAccelChannel2', 24): 'AGXAccelerator', ('IOAccelContext2', 1384): 'AGXAccelerator', ('IOAccelContext2', 1376): 'AGXShared', ('IOAccelCommandQueue2', 1416): 'AGXAccelerator', ('IOAccelCommandQueue2', 1408): 'AGXShared', ('IOAccelShared2', 72): 'AGXAccelerator', ('IOAccelResource2', 24): 'AGXAccelerator', ('IOAccelStatistics2', 16): 'AGXAccelerator', ('IOAccelEventFence', 16): 'AGXAccelerator', ('AGXPerfCtrSampler', 16): 'AGXAccelerator', ('_AGXIOFenceData', 16): 'AGXAccelerator', ('IOAccelResource2', 136): 'AGXAllocation', ('IOAccelResource2', 128): 'AGXAllocation', ('IOAccelMemoryMap', 24): 'AGXAllocation', ('AGXCommandQueue', 1704): 'AGXCommandBuffer', ('AGXGLContext', 4336): 'AGXCommandBuffer', ('AGXParameterManagement', 40): 'AGXResource', ('AGXParameterManagement', 48): 'AGXResource', ('AGXParameterManagement', 56): 'AGXResource' }
SETTLED_FIELDS = { **_b.SETTLED_FIELDS, ('AGXAccelerator', 752): '取出后按字符串键调槽 34；存进去的是 safeMetaCast 的结果（0x8733304），不是 channel；13 的 AGXG4P 同处 16 处都是 +1', ('AGXRenderTargetMemory', 256): '资源：调槽 28/29 时 channel 是参数', ('AGXRenderTargetMemory', 272): '同上', ('AGXParameterManagement', 64): '同上' }
SLOT_RET = { **_b.SLOT_RET, ('IOAccelMemory', 144): 'AGXMemoryMap', ('AGXAccelerator', 2320): 'AGXTAChannelG3_B0', ('AGXAccelerator', 2328): 'AGX3DChannelG3_B0', ('AGXAccelerator', 2336): 'AGXCLChannelG3_B0', ('AGXAccelerator', 2368): 'AGXRenderTargetMemoryG3_B0', ('AGXAccelerator', 2376): 'AGXParameterManagementPhysical', ('AGXAccelerator', 2400): 'AGXMetaFirmware' }
MANUAL = { **_b.MANUAL }
MANUAL["com.apple.AGXG3"] = { 'arg:0xfffffff008774f60:1': 'IOAccelFIFOChannel2', 'arg:0xfffffff008744d40:0': 'AGXAccelerator', 'arg:0xfffffff00873aa1c:1': 'plain@0xfffffff00758ee68' }
SETTLED_CALLS = { **_b.SETTLED_CALLS,
    0xfffffff00877a26c: 'OSDictionary::setObject(名字, 值)',
    0xfffffff00877a2b0: 'OSDictionary::setObject(名字, 值)',
    0xfffffff00877a2f0: 'OSDictionary::setObject(名字, 值)',
    0xfffffff00877a330: 'OSDictionary::setObject(名字, 值)',
    0xfffffff00877a378: 'OSDictionary::setObject(名字, 值)',
    0xfffffff00877a3c0: 'OSDictionary::setObject(名字, 值)',
    0xfffffff00877a474: 'OSDictionary::setObject(名字, 值)',
    0xfffffff0087591a4: 'OSDictionary::setObject(名字, 值)',
    0xfffffff008777904: 'OSDictionary::setObject(名字, 值)',
    0xfffffff00873ca98: '0x8761bf0 返回它用 OSDictionary::withCapacity 建的字典',
    0xfffffff0087780ac: 'new 0x88 = IOService 大小：槽 65 是 IORegistryEntry 的，槽 83 是 attach 之后的 IOService 方法',
    0xfffffff0087780e4: 'new 0x88 = IOService 大小：槽 65 是 IORegistryEntry 的，槽 83 是 attach 之后的 IOService 方法',
    0xfffffff008747490: 'GART 表（加速器 +0x1708）里的 GART：存表的 0x874c4a0 刚读过它的 +0x2d0，channel 没这么大',
    0xfffffff008751ce8: 'GART 表（加速器 +0x1708）里的 GART：存表的 0x874c4a0 刚读过它的 +0x2d0，channel 没这么大',
    0xfffffff008751d10: 'GART 表（加速器 +0x1708）里的 GART：存表的 0x874c4a0 刚读过它的 +0x2d0，channel 没这么大',
    0xfffffff008751d28: 'GART 表（加速器 +0x1708）里的 GART：存表的 0x874c4a0 刚读过它的 +0x2d0，channel 没这么大',
    0xfffffff008751dc0: 'GART 表（加速器 +0x1708）里的 GART：存表的 0x874c4a0 刚读过它的 +0x2d0，channel 没这么大',
    0xfffffff008751ec0: 'GART 表（加速器 +0x1708）里的 GART：存表的 0x874c4a0 刚读过它的 +0x2d0，channel 没这么大',
    0xfffffff0087449b8: 'GART 表（加速器 +0x1708）里的 GART：存表的 0x874c4a0 刚读过它的 +0x2d0，channel 没这么大',
    0xfffffff008779f9c: '事件机：与 0x877ebf8 同一形式',
    0xfffffff008779fd8: '事件机：与 0x877ebf8 同一形式',
    0xfffffff008744100: '13 的 AGXG4P 同一处是 +1',
    0xfffffff008748628: '带三个 0 参数；channel 的槽 30 没有参数',
    0xfffffff00875a220: '带三个 0 参数；channel 的槽 30 没有参数',
    0xfffffff00875d8d8: '带三个 0 参数；channel 的槽 30 没有参数',
    0xfffffff00874f270: '资源（IOAccelResource2）：调槽 28/29 时 channel 是参数',
    0xfffffff00874f2a0: '资源（IOAccelResource2）：调槽 28/29 时 channel 是参数',
    0xfffffff00874f310: '资源（IOAccelResource2）：调槽 28/29 时 channel 是参数',
    0xfffffff00874f32c: '资源（IOAccelResource2）：调槽 28/29 时 channel 是参数',
    0xfffffff00874f360: '资源（IOAccelResource2）：调槽 28/29 时 channel 是参数',
    0xfffffff00874f378: '资源（IOAccelResource2）：调槽 28/29 时 channel 是参数',
    0xfffffff00874f3e4: '资源（IOAccelResource2）：调槽 28/29 时 channel 是参数',
    0xfffffff00874f408: '资源（IOAccelResource2）：调槽 28/29 时 channel 是参数',
    0xfffffff00874fafc: '资源（IOAccelResource2）：调槽 28/29 时 channel 是参数',
    0xfffffff00874fb2c: '资源（IOAccelResource2）：调槽 28/29 时 channel 是参数',
    0xfffffff00874fbd8: '资源（IOAccelResource2）：调槽 28/29 时 channel 是参数',
    0xfffffff00874fbf0: '资源（IOAccelResource2）：调槽 28/29 时 channel 是参数',
    0xfffffff00874fc48: '资源（IOAccelResource2）：调槽 28/29 时 channel 是参数',
    0xfffffff00874fc60: '资源（IOAccelResource2）：调槽 28/29 时 channel 是参数',
    0xfffffff00874ff38: '资源（IOAccelResource2）：调槽 28/29 时 channel 是参数',
    0xfffffff008750008: '资源（IOAccelResource2）：调槽 28/29 时 channel 是参数',
    0xfffffff008750040: '资源（IOAccelResource2）：调槽 28/29 时 channel 是参数',
    0xfffffff008750090: '资源（IOAccelResource2）：调槽 28/29 时 channel 是参数',
    0xfffffff00875057c: '资源（IOAccelResource2）：调槽 28/29 时 channel 是参数',
    0xfffffff0087505ac: '资源（IOAccelResource2）：调槽 28/29 时 channel 是参数',
    0xfffffff008750668: '资源（IOAccelResource2）：调槽 28/29 时 channel 是参数',
    0xfffffff008750680: '资源（IOAccelResource2）：调槽 28/29 时 channel 是参数',
    0xfffffff008763d78: '资源（IOAccelResource2）：调槽 28/29 时 channel 是参数',
    0xfffffff008763e08: '资源（IOAccelResource2）：调槽 28/29 时 channel 是参数',
    0xfffffff008763fa0: '资源（IOAccelResource2）：调槽 28/29 时 channel 是参数',
    0xfffffff008764058: '资源（IOAccelResource2）：调槽 28/29 时 channel 是参数',
    0xfffffff0087641c4: '资源（IOAccelResource2）：调槽 28/29 时 channel 是参数',
    0xfffffff008764224: '资源（IOAccelResource2）：调槽 28/29 时 channel 是参数',
    0xfffffff0087642b4: '资源（IOAccelResource2）：调槽 28/29 时 channel 是参数',
    0xfffffff0087647b8: '资源（IOAccelResource2）：调槽 28/29 时 channel 是参数',
    0xfffffff0087647ec: '资源（IOAccelResource2）：调槽 28/29 时 channel 是参数',
    0xfffffff008764828: '资源（IOAccelResource2）：调槽 28/29 时 channel 是参数',
    0xfffffff008764970: '资源（IOAccelResource2）：调槽 28/29 时 channel 是参数',
    0xfffffff008764a00: '资源（IOAccelResource2）：调槽 28/29 时 channel 是参数',
    0xfffffff008764c28: '资源（IOAccelResource2）：调槽 28/29 时 channel 是参数',
    0xfffffff008764c80: '资源（IOAccelResource2）：调槽 28/29 时 channel 是参数',
    0xfffffff008764ce0: '资源（IOAccelResource2）：调槽 28/29 时 channel 是参数',
    0xfffffff0087535ac: 'GART 页表的 IOBufferMemoryDescriptor：complete(0) 之后 release',
    0xfffffff008753630: 'GART 页表的 IOBufferMemoryDescriptor：complete(0) 之后 release',
    0xfffffff00875440c: 'GART 页表的 IOBufferMemoryDescriptor：complete(0) 之后 release',
    0xfffffff00870cc8c: '旧加速器家族，12 里没有 kext 派生它，不会执行',
    0xfffffff00870eb40: '旧加速器家族，12 里没有 kext 派生它，不会执行',
    0xfffffff008773a4c: '刚读过它的 +0x1f8，channel 没这么大',
    0xfffffff008747e1c: '命令队列 / GL 上下文（IOAccelSubmitter2）取 pid，返回值随后交给 proc_name；加速器同槽返回常数 0x80',
    0xfffffff00874844c: '命令队列 / GL 上下文（IOAccelSubmitter2）取 pid，返回值随后交给 proc_name；加速器同槽返回常数 0x80',
}
