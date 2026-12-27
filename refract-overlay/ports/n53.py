"""N53（iPhone 5s）能装的系统。做法照 J72（ports/j72.py）：内核底子用 iPad mini 4（J96）13.7，
缺的 A7 驱动从本机 12.5.8 内核搬进来，userland 用 J96。

状态：实验性，从未构建、未上机。除 `list` 外各阶段都要 `--allow-experimental`。

与 J72 的关键差异（都是待办，不是照抄就能跑）：
  1. 内核不是同一份。N53 的 12.5.8 是 kernelcache.release.iphone6，J72 是 kernelcache.release.ipad4；
     patches/shared/impl/carry/native13.py 里的地址、槽号、事实表全部按 ipad4 内核，N53 要对 iphone6 内核
     用 epitaxy 重新匹配、重新核实（这是本设备的主要工作量）。J85 能直接复用是因为它和 J72 是同一份 ipad4 内核。
  2. iPhone 机型文件按 N53 命名，RegulatoryImages 按型号分 A/B（N51/N53）；device/s5l8960x 现有的
     rootfs/model_files.py 是按 iPad 单张图写的，用在 iPhone 上要改。
  3. 首个目标不启用 baseband（设备疑似 baseband 损坏，且同 J85 的无基带路线最简单）。模组固件与 J72 相同
     （Mav7Mav8-10.80.02），确认模块健康后再把 "baseband" 加回 features 并补 baseband 卷。
  4. 屏幕 4"（1136x640）：device tree 要按 N53 调，J72 是 2048x1536 的 iPad。
  5. userland 暂用 J96（iPad mini 4）跑通启动主线；之后可换成 iPhone SE（N69）13.7 的 userland（同为 4"），
     但那会牵动 device/s5l8960x 里按 J96 写的 GPU、相机、运动、trustcache 等补丁，属于后续优化，不在首个目标里。
"""

PORTS = {
    "ios13": {
        "experimental": True,           # 从未构建、未上机
        "default_placement": "new",     # 不覆盖原机 iOS 12（它是唯一的保底系统，尤其在 Activation Lock 未解时）
        "patch_groups": ["shared", "system/ios13", "device/s5l8960x", "device/s5l8960x/ios13"],
        "userland": "j96",
        "ramdisk_port": 2222,
        "trustcache_builder": "patches.device.s5l8960x.ios13.impl.rootfs.trustcache",
        "source_profiles": {
            "j96": {"build": "17H35", "rootfs_entry": "038-68261-036.dmg",
                    "ipsw": "iPad_64bit_TouchID_13.7_17H35_Restore.ipsw"},
            "j97": {"build": "17H35", "ipsw": "iPad_64bit_TouchID_13.7_17H35_Restore.ipsw"},
        },
        "derived": {
            "j96_kernel": "j96-17H35/KernelCache",
            "trustcache": "j96-17H35/StaticTrustCache",
            "j97_dt": "j97-17H35/DeviceTree.jsonc",
            "native_dt": "n53-16H88/DeviceTree.jsonc",
            "n53_kernel12": "n53-16H88/kernel.raw",
        },
        "donors": {"apfs14": "projects/dualra1n-bin/apfsios14"},   # iOS 14 的 fsck + apfs.fs
        "bases": {"dt": "dt.base", "kc": "kc.j96_clean"},
        "patches": [],
        # factorydata：A8 机型才有，这台没有
        "exclude": ["rootfs.factorydata"],
        # 首个目标不含 baseband：先跑通启动、显示、触摸、Wi-Fi、蓝牙
        "features": ["core", "wifi", "bluetooth", "checkra1n"],
    },
}
