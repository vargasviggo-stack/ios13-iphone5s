# =============================================================================
# WORK IN PROGRESS — GPU (AGXG3 / IOAcceleratorFamily) full port. NOT WIRED IN.
#
# This is the complete, generated n53 GPU config (generator: scratchpad gen_gpu.py).
# It ports J72's (iPad Air, A7) GPU seeds to iphone6 (5s, A7) mechanically: address-
# keyed seeds translated by each kext's constant slide and verified to land on the
# byte-identical instruction word in iphone6-12; class/(class,offset)-keyed seeds carry
# over verbatim. Both devices are A7 with the identical AGXG3 GPU.
#
# STATUS (2026-12-28): with this config AND the refract engine patch (see below) the
# AGXG3 rewrite LEDGER IS FULLY CLEAN — 5701 rewrites, 0 undecided, 0 open type
# items — and every GPU-specific blocker is resolved:
#   * region-tail cap (ENGINE PATCH, now shipped via refract-overlay/engine-patches/
#     apply_engine_patches.py): layouts.table() ends each class layout with an open
#     (size12, INF) interval; for the A7-only AGXAccelerator (size 0x1b40), with no twin
#     in the A8 j96-13 base, that tail wrongly field-shifted a 0x20000 MMIO aperture
#     (the register dump at 0x8769338) and made the immediate unencodable. The cap
#     ("off >= class size -> no shift") fixes it and leaves the 11-kext shipping
#     kernelcache byte-identical (same md5).
#   * METHOD_TABLES / DATA_EDITS: green inherited J72's UNTRANSLATED ipad4 address for
#     the AGXDevice PTMF table (latent, never exercised while GPU was deferred). The
#     iphone6-12 table sits at +0x560 (same fn signature 0x5e8/0x5f0/0x5f8/0x608/0x600);
#     the DATA_EDITS count word tracks it.
#   * SETTLED_PLAIN + SLOT_RET plain@: the two AGXG3 private-class vtables (25-slot
#     accelerator factory, 16-slot cmd-queue/GL object) live in __DATA_CONST and slide
#     by -0x59b8 (verified: 0x7592c38->0x758d280, 0x758ee68->0x75894b0; their fn pointers
#     slide by the AGXG3 code delta -0x5668).
#   * FIELD_SEEDS: ('plain@0x758d280', 24) -> AGXAccelerator (J72's seed, addr translated;
#     confirmed by disasm ldp x8,x0,[x19,#0x10] -> x0=[x19+0x18] used at +0x1690), and
#     ('AGXAcceleratorG3_B0', 0x1258) -> AGXShared (engine's sole candidate; disasm
#     ldr x20,[x19,#0x1258]; str wzr,[x20,#0x120]).
#
# REMAINING BLOCKER — device-gated, same class as Wi-Fi/ADBE0: 10 cross-kernel 12->13
# references FROM AGXG3 code into functions the A8 base has no byte-compatible twin for
# (kernel proper + the A7 IOAcceleratorFamily2). The iphone6-12 kernelcache carries NO
# symbol table, and a masked 20-word code-signature search finds 0 unique matches in
# j96-13 (the A8 base genuinely differs). These need loose xref/vtable-slot matching
# against the base's A8 IOAcceleratorFamily2 plus on-device serial verification:
#     0xfffffff0075e47fc  0xfffffff0075e9c5c  0xfffffff007c243e0   (kernel proper)
#     0xfffffff0087207c4  0xfffffff008720934  0xfffffff008720b88   (IOAccel2-A7 helpers)
#     0xfffffff008720b94  0xfffffff0087243ac  0xfffffff008731d34  0xfffffff008736ed8
#
# So the GPU is reduced from "the mountain" to a clean ledger + 10 precisely identified
# device-gated references. See KERNEL-PORT.md "Update (x)".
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
FIELD_SEEDS = { **_b.FIELD_SEEDS, ('IOAccelTask', 16): 'AGXAccelerator', ('AGXEventMachine', 16): 'AGXAccelerator', ('AGXCommandQueue', 1744): 'AGXTAChannelG3_B0', ('AGXCommandQueue', 1752): 'AGX3DChannelG3_B0', ('AGXCommandQueue', 1760): 'AGXCLChannelG3_B0', ('AGXAccelerator', 768): 'AGXEventMachine', ('AGXAccelerator', 336): 'AGXGartG3ThruG9', ('AGXMemoryMap', 136): 'AGXGartG3ThruG9', ('AGXMemoryMap', 128): 'AGXAccelerator', ('AGXAccelerator', 4704): 'AGXPerfCtrSamplerPreG10', ('AGXAllocation', 192): 'IOBufferMemoryDescriptor', ('AGXParameterBufferBlock', 48): 'IOBufferMemoryDescriptor', ('IOAccelDevice2', 264): 'AGXAccelerator', ('IOAccelChannel2', 24): 'AGXAccelerator', ('IOAccelContext2', 1384): 'AGXAccelerator', ('IOAccelContext2', 1376): 'AGXShared', ('IOAccelCommandQueue2', 1416): 'AGXAccelerator', ('IOAccelCommandQueue2', 1408): 'AGXShared', ('IOAccelShared2', 72): 'AGXAccelerator', ('IOAccelResource2', 24): 'AGXAccelerator', ('IOAccelStatistics2', 16): 'AGXAccelerator', ('IOAccelEventFence', 16): 'AGXAccelerator', ('AGXPerfCtrSampler', 16): 'AGXAccelerator', ('_AGXIOFenceData', 16): 'AGXAccelerator', ('IOAccelResource2', 136): 'AGXAllocation', ('IOAccelResource2', 128): 'AGXAllocation', ('IOAccelMemoryMap', 24): 'AGXAllocation', ('AGXCommandQueue', 1704): 'AGXCommandBuffer', ('AGXGLContext', 4336): 'AGXCommandBuffer', ('AGXParameterManagement', 40): 'AGXResource', ('AGXParameterManagement', 48): 'AGXResource', ('AGXParameterManagement', 56): 'AGXResource', ('plain@0xfffffff00758d280', 24): 'AGXAccelerator', ('AGXAcceleratorG3_B0', 4696): 'AGXShared' }
SETTLED_FIELDS = { **_b.SETTLED_FIELDS, ('AGXAccelerator', 752): '取出后按字符串键调槽 34；存进去的是 safeMetaCast 的结果（0x8733304），不是 channel；13 的 AGXG4P 同处 16 处都是 +1', ('AGXRenderTargetMemory', 256): '资源：调槽 28/29 时 channel 是参数', ('AGXRenderTargetMemory', 272): '同上', ('AGXParameterManagement', 64): '同上' }
SLOT_RET = { **_b.SLOT_RET, ('IOAccelMemory', 144): 'AGXMemoryMap', ('AGXAccelerator', 2320): 'AGXTAChannelG3_B0', ('AGXAccelerator', 2328): 'AGX3DChannelG3_B0', ('AGXAccelerator', 2336): 'AGXCLChannelG3_B0', ('AGXAccelerator', 2408): 'plain@0xfffffff00758d280', ('AGXAccelerator', 2368): 'AGXRenderTargetMemoryG3_B0', ('AGXAccelerator', 2376): 'AGXParameterManagementPhysical', ('AGXAccelerator', 2400): 'AGXMetaFirmware' }
# AGXG3 private-class vtables (25-slot accelerator factory, 16-slot cmd-queue/GL object),
# green inherited J72's ipad4 addresses; translated -0x59b8 (fn pointers slide -0x5668).
SETTLED_PLAIN = { **_b.SETTLED_PLAIN, 0xfffffff0075894b0: '16 槽；只内嵌在命令队列 +0x9a0、GL 上下文 +0x13a0，取地址后交给 3D channel 槽 31（0x8740084 参数 1）', 0xfffffff00758d280: '25 槽；只由加速器工厂虚槽 0x968 创建（唯一调用 0x8759dd4），存进 [AGXFirmware+0x160]' }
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
# AGXDevice PTMF table: green inherited J72's untranslated ipad4 address; the iphone6-12
# table (same fn signature 0x5e8/0x5f0/0x5f8/0x608/0x600) sits at +0x560.
METHOD_TABLES = { 0xfffffff00717b250: ("AGXDevice", 5) }
# Same +0x560 translation for the inherited DATA_EDITS (verified: iphone6 value is 0x38).
DATA_EDITS = { 0xfffffff00717b278: (0x38, 0xffffffff) }
