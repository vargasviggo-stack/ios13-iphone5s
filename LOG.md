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
