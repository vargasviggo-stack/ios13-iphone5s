"""iPhone 5s Global（N53AP，iPhone6,2，A7/S5L8960X）：机型自身，与装哪个系统无关。

native  原机最后一个官方系统 iOS 12.5.8（16H88）。s1/s2 上的就是它；iBSS/iBEC、SEP 固件、开机 logo
        与 donor 快照都从这里取。iPhone 的 12.5.8 内核是 kernelcache.release.iphone6，和 J72 的
        kernelcache.release.ipad4 不是同一份二进制：A7 驱动移植配置（patches/shared/impl/carry/native13.py）
        里写死的地址按 J72 的内核来，N53 不能直接复用，必须对 iphone6 内核重新派生，见 docs/n53。
slices  原机分区：system、data。是否另有独立 baseband 卷要用 `slots identify` 确认（A7 iPad 的 12.5.8 没有，
        iPhone 可能有）；首个目标不启用 baseband 功能，先不依赖它。

硬件标识全部取自本机 12.5.8（16H88）IPSW 里的 DeviceTree.n53ap（已用提取的 DT 核对）：
  arm-io,s5l8960x / pmu,d2045 / multi-touch,n51 / audio-control,cs42l67 + 功放 cs35l19 / charger,n88
  biosensor,mesa（Touch ID）/ lcd,pinot / display-pmu,chestnut / mipi-dsim-1,samsung / backlight,lm3534
  蓝牙 bluetooth,n88（product-id a0120000，与 J72 相同）、Wi-Fi 经 HSIC（BCM43342，固件前缀 cabernet）、
  baseband,n41（Mav7，固件 Mav7Mav8-10.80.02，和 J72 celular 同一份）。
"""

DEVICE = {
    "id": "n53",
    "name": "iPhone 5s",
    "soc": "s5l8960x",
    "kernel_chip": "s5l8960x",      # 13 的内核底子是 A8 的 T7000，版本串里要写回 S5L8960X
    "model": "n53ap",
    "product": "iPhone6,2",
    "product_id": "2b39375b336c27517af4d033b22b5aade4b76148",      # 设备树 /product 的 product-id（iPhone6,2 通用）
    # "cl_platform": 待定,          # CoreLocation 硬件枚举：从 N53 的 locationd 取；运动传感器目前不启用，确认后再填
    "pmu": "d2045",
    "touch": "multi-touch,n51",
    "codec": "cs42l67",
    "amp": "cs35l19",               # 13.7 内核自带 AppleCS35L19Amp（同 J85）；剥驱动时按机型定义留下
    "charger": "n88",
    "memory": {"base": 0x800000000, "size": 0x40000000},        # 1 GB

    "native": {
        "version": "12",
        "profile": "n53",
        "build": "16H88",
        "ipsw": "iPhone_4.0_64bit_12.5.8_16H88_Restore.ipsw",
        "rootfs_entry": "038-87199-058.dmg",
    },
    "slices": {"system": 1, "data": 2},     # baseband 卷待 `slots identify` 确认
    # 覆盖 s1 前要快照下来的原机文件
    "donor_whitelist": "patches.device.n53.donor_whitelist",

    # A7 都不能默认进 DFU（见 devices/j85.py）：改完后 iBEC 起不来，ramdisk 也进不去，无法写回原版 LLB
    "llb_dfu_blocked": "改完后 iBEC 起不来，ramdisk 也进不去，无法写回原版 LLB",

    "ramdisk": {"version": "12.5.8", "password": "alpine", "port": 2225},
}
