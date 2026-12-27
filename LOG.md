# Build log

One entry per attempt. No device data (IMEI/serial/ECID).

Format:

```
## YYYY-MM-DD — <short title>
- Goal:
- Build / command:
- Result:
- Error (exact text / log):
- Change applied:
- Next step:
```

---

## 2026-12-27 — Project kickoff
- Goal: assess the n53 port against refract 1.0.1.
- Result: viable, with driver work. The 5s baseband uses the same firmware as the cellular iPad Air (`Mav7Mav8-10.80.02`).
- Next step: build the n53 profile (no device needed).

## 2026-12-27 — n53 profile created and validated (no device touched)
- Done: `devices/n53.py`, `ports/n53.py`, `patches/device/n53/donor_whitelist.py` (overlay in `refract-overlay/`).
- 5s values read from the real DeviceTree.n53ap: pmu d2045, codec cs42l67, amp cs35l19, charger n88, touch multi-touch,n51.
- Validation: the profile imports and refract selects the `n53-ios13` patch chain (5 groups; no baseband, no factorydata).
- Main open item: the kernel port config (the 5s uses kernelcache.release.iphone6, not the iPad's; addresses to re-derive).

## 2026-12-27 — First kernel-derivation step: matcher runs on the iphone6 kernel
- Done (offline, no device): extracted the 5s 12.5.8 kernel (kernelcache.release.iphone6) and ran refract's
  epitaxy global matcher against the J96 13.7 kernel.
- Result: 37,248 function pairs + 45,915 data objects matched in ~21 s, ~34 reversals on recheck. The
  automatic correspondence works; artifacts: all.json / data.json.
- Config seed added: refract-overlay/.../carry/native13_n53.py (repoints K12 at the 5s kernel).
- Still open (the hard, iterative part): the manual iphone6 fact tables (CTOR/SITE_SEEDS/FACTS/VIRTUAL),
  the 5s-only drivers (D2045 PMU, Pinot, Chestnut, CS42L67), then an offline kernelcache build.
- Reminder: a bootable kernel still needs device-side steps on the Mac, and a *usable* desktop still
  depends on clearing Activation Lock via Apple's official process first.
