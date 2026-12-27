"""需要从设备 SystemA 快照下来的 donor 白名单（按版本分组，合并后即为快照范围）。

规则同 device/j72、device/j85 的 donor_whitelist：只放设备独有、无法从 ipsw 重新派生的路径；覆盖 System 卷
之前必须按并集完整快照，来源缺任何一项都会拒绝覆盖。所以这里**只能**写已在实机 s1（12.5.8 / 16H88）上核对过存在
的路径——下面的清单由 J72 的清单改写而来，**尚未在 N53 实机上核对**，第一次进 ramdisk 后要逐条确认再放行。

iPhone 与 iPad 的两点不同（见 PROMPT-macOS-n53.txt 第 6 节）：
  1. 机型文件用 iPhone 名（N53），不是 J72。
  2. RegulatoryImages 在 iPhone 上按型号分 A/B（N51/N53），iPad 只有一张；device/s5l8960x 现有的
     rootfs/model_files.py 是按 iPad 单张图写的，用在 iPhone 上要改，属于 N53 待办。
"""

WHITELIST = {
    "ios13": (
        # 版本确认：覆盖前必须能读到本机版本，用于校验快照来源
        "System/Library/CoreServices/SystemVersion.plist",
        # Wi-Fi（BCM43342，cabernet）与触摸（N51/N53 的 .mtprops）等固件，整目录
        "usr/share/firmware",
        # 蓝牙工具
        "usr/sbin/BlueTool",
        "usr/sbin/bluetoothd",
        # 机型文件（N53）
        "System/Library/LaunchDaemons/com.apple.jetsamproperties.N53.plist",
        "System/Library/Frameworks/MediaToolbox.framework/N53",
        "System/Library/PrivateFrameworks/ACTFramework.framework/N53",
        "System/Library/ProductDocuments/RegulatoryImages",
        "System/Library/Watchdog/ThermalMonitor.bundle/N53AP.bundle/Info.plist",
        "Library/Audio/Tunings/N53",
        # 基带 Mav7Mav8 固件与本机票据（bbticket.der、个性化的 sbl1.mbn）
        "usr/local/standalone/firmware/Baseband/Mav7Mav8",
        # 本机个性化的 SEP 固件（ramdisk 加载 SEP，加密 Data 与 systembag 依赖）
        "usr/standalone/firmware/sep-firmware.img4",
    ),
}
