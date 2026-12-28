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

## 2026-12-27 — Driver-set delta mapped; kernel-port plan documented
- Activation Lock: cleared by the owner through Apple's official process. Fallback iOS 12 kept.
- Listed the real iphone6 kernel kext set and mapped the 5s driver delta vs the iPad (D2045, Pinot+Chestnut,
  CS42L67, SPIC1F57, real S5L8960XWatchDogTimer). Applied to the n53 ORDER.
- prepare stops at per-kext inference because FAMILIES/VIRTUAL and the 12-side fact tables are still J72's
  (ipad4). Documented the remaining loop in KERNEL-PORT.md.
- Host confirmed: macOS Monterey + Xcode (offline build supported).

## 2026-12-27 — step 1 of the kernel: inference almost clean on iphone6
- Found iphone6 CTOR12 (0xfffffff007bd8aac) by reversing the matched pair to CTOR13.
- Fixed ORDER/FAMILIES to the 5s driver set; blanked the ipad4 address-keyed tables.
- `infer` now passes for 19/20 transplant bundles automatically. Sole blocker: AppleH6ADBE0, an anonymous
  class (plain@0xfffffff0074f6a08) in its signature inference. Documented in KERNEL-PORT.md.

## 2026-12-27 (b) — prepare completes (19 drivers), receivers.json generated
- Deferred H6ADBE0 (display); prepare now runs clean end-to-end on the iphone6 kernel.
- Noted 3 minor leave-one-out inference mismatches to seed later (WLAN x2, IOAccel x1).
- Next: the offline kernelcache build (family_port/native_build) to surface the remaining facts in audit/ledger.

## 2026-12-27 (c) — offline build reaches code rewriting
- Derived + enabled the virtual AppleARMWatchDogTimer base (lo/hi span 0x1430); added as D2045 family member.
- Trimmed a stray trailing Mach-O from the J96 base kernel so kc_expand's preconditions pass (kernel.base.raw).
- family_port now synthesizes all families, strips A8 originals, expands the KC and rewrites code (0 failures so far).
- Next concrete fact: AppleCLPCSampler vtable slots (16->17, 17->18) need a GRAFTS/slot decision. See KERNEL-PORT.md.

## 2026-12-27 (d) — PURE12 + WLAN CODE_EDITS derived; build reaches the GPU driver
- Derived iphone6 PURE12 = 0xfffffff007c0340c (confirmed: __cxa_pure_virtual panic stub; ipad4 - 0x4000,
  same delta as CTOR12). This cleared the AppleCLPCSampler false-positive and the whole vtable-surgery stage.
- Re-derived CODE_EDITS for the 5s: dropped J72's DPTX entry (5s uses SamsungMIPIDSI), re-found the 14
  AppleBCMWLANCoreLegacy apple80211req ioctl-length sites at iphone6 addresses (same count/pattern as J72).
- Build now rewrites pmgr/CLPC/PMU/audio/wlan/baseband with 0 failures and reaches com.apple.AGXG3 (GPU),
  which needs ~34 LOAD_SEEDS (per-site base-type data-flow). GPU is the heaviest driver; next decision is
  whether to defer the AGX stack to get a complete headless kernelcache first.

## 2026-12-27 (e) — all non-GPU drivers rewrite; two documented blockers
- With GPU deferred, build rewrites every other driver with 0 failures, stops at _check_slot_maps.
- Blocker A: AGXG3 needs ~34 LOAD_SEEDS (per-site data-flow). Blocker B: virtual watchdog vtable slot
  count 178 vs 182 (base IOWatchDogTimer reconciliation; device-critical). Both need hardware validation.
- Full status + resume path in KERNEL-PORT.md.

## 2026-12-27 (f) — watchdog root cause: abstract virtual base
- Fixed VIRTUAL lo to the C++ constructor (0x7d52158); this stops the vtable mis-resolving to AppleARMPWM.
- Revealed the real blocker: AppleARMWatchDogTimer is abstract (null alloc), so the engine's virtual-class
  path (vtable via alloc->ctor) can't bind its vtable. J96 ships AppleS5L8960XWatchDogTimer (flattened) but
  not AppleARMWatchDogTimer. Engine/design-level fix needed. Full chain in KERNEL-PORT.md.

## 2026-12-27 (g) — WATCHDOG SOLVED
- Correct VIRTUAL range: lo=0x7d52158 (ctor), hi=0x7d53590 (before AppleARMPWM's ctor). Watchdog vtable now
  resolves to 0x7410810/177 and the build passes _check_slot_maps. Pure config fix.
- Next: Wi-Fi HSIC stack virtual-call seeds (deferrable for a first headless build).

## 2026-12-27 (h) — code rewrite 100% clean
- Deferred Wi-Fi/baseband/audio/video codec; seeded last open-items (D2045PMU RTC +0xe0->0xe8 via MANUAL
  arg-pins; watchdog ptmf via SETTLED_CALLS). All kept drivers rewrite 0 unknown / 0 failures.
- New blocker: 26 iOS-12 kernel addresses unresolved to iOS-13 (family_build Unresolved) — map via MANUAL
  integer keys by symbol. Next task.

## 2026-12-27 (i) — 12->13 matching: 26 -> 14
- Regenerated harvest match.json (2317->2379). Built the whole-kernel Matcher in-process and promoted its
  strong pairings (unique skeleton / unique string set / call-position / source-order squeeze, score 0.63-1.0)
  into MANUAL as integer 12->13 keys. 12 addresses resolved; 14 remain (tiny identical leaf functions,
  a consecutive run, and 3 global data objects).

## 2026-12-27 (j) — 12->13 matching 26 -> 10
- Added 4 more hand-verified mappings (callback thunks by flag, pure tail-call to target, pure setter twin).
- Verified remaining 10 have WRONG brute-force candidates (diverged/ambiguous); not guessed. They are XNU
  core primitives (locks, interrupt mask, CLPC float) + dependent globals/vtables. Characterised in
  KERNEL-PORT.md for the next session (XNU-source cross-reference is the likely path).

## 2026-12-27 (k) — 12->13 matching 26 -> 9 (17 resolved)
- Seeded the Matcher with the 16 anchors and re-propagated: positional squeeze resolved 0x7ad1e78 ->
  0x74e1c70 (adjacent to anchor 0x7ad1ff8). 17/26 now in MANUAL.
- Remaining 9: six diverged XNU-core/driver functions (spinlock 0x77524e0, interrupt-mask 0x774ba0c,
  CLPC float 0x81580d8, table-lookup 0x774bfc0, thunk 0x7603ad8, ctor 0x7cc5a28) + three BSS globals
  (0x88d9ab0, 0x88d9ad0, 0x88ddb80, all zero-init __DATA, matched by usage). Exhausted automated structural
  levers; these need XNU-source cross-reference / usage analysis. Not guessed.

### 2026-12-27 — ipad4 cross-port bridge: 12→13 resolution 17→22/26
- Decompressed iPad mini 2 (j72) 12.5.8 KernelCache (IMG4+complzss) to kernel.raw via a Python LZSS impl
  (img4 tool absent). Built Matcher(iphone6-12 ↔ ipad4-12): base kernels byte-identical, +0x4000 slide.
- Bridged 4 diverged XNU primitives (interrupt-mask, spinlock, table-lookup, a constructor) through j72's
  243 author-verified ipad4→j96 MANUAL pairs — score 1.00 on the 12↔12 leg; as reliable as shipping j72.
- Also resolved watchdog critical-section + its guarded thunk by call-graph fingerprint.
- Build now raises exactly 4 unresolved: libm 0x81580d8 (called by CLPC), and 3 kernel bss globals in
  PMGR/D2045PMU/watchdog (object-field / fixup-obscured refs). Essential kexts → can't defer to emit.
- Zero wrong guesses throughout. native13_n53.py MANUAL mirrored to refract-overlay.

### 2026-12-27 (cont.) — 26/26: kernelcache A7 kexts emit
- Final 2 resolved by identification: libm 0x81580d8 -> j96 0x62c31c4 (ipad4 0x8100a80 bridge + j72 MANUAL);
  PMGR 0x88ddb80 -> 0x7734840 _gIOPlatformPanicActionKey (consecutive IOPlatform action-key slots squeeze).
- Plus 2 sysctl node heads: 0x88d9ab0 -> _sysctl__kern_children, 0x88d9ad0 -> _sysctl__debug_children.
- family_port completes clean (exit 0, 0 unresolved, 0 failures); 10 essential A7 kexts synthesized ->
  kernelcache.a7_kexts.raw (~36 MB). GPU/WLAN/audio/video/display-backend deferred (headless first boot).
- Offline kernel symbol-resolution stage COMPLETE, zero wrong guesses. Next phase needs the device.

### 2026-12-27 (cont.) — polish: 5 rewrite "unknown" residues verified safe
- Watchdog ptmf 0x7d52b58 (off=0, loaded from memory; identical to shipping j72's unknown 1).
- D2045PMU x4 vcalls: functor field-pointer dispatches (off 0x28/0x48) on 5s-specific D2045 classes that
  are synthesized wholesale with iOS-12 layout preserved -> offsets unchanged -> original dispatch correct.
- No byte changes; build already emitted them safely. Kernelcache confirmed sound.

### 2026-12-27 (cont.) — reproducibility confirmed; INSTALL.md updated
- Cleared derived caches, rebuilt via standard ensure(): byte-identical kernelcache, clean audit. Build is
  deterministic and self-contained (no dependency on hand-seeded caches).
- INSTALL.md: added native13_n53.py to the copy list (was missing), the exact reproducible build command,
  and the real status (26/26, emits kernelcache; bring-up is the device phase).

### 2026-12-27 (cont.) — boot-set pre-extraction (offline, from public IPSWs)
- Pulled only the needed small components via HTTP range reads of the public IPSW ZIPs (no full 3-4 GB
  downloads): n53 DeviceTree (iPhone6,2/N53AP) from the 12.5.8 IPSW; j96 StaticTrustCache and j97
  DeviceTree (iPad5,2/J97AP) from the 13.7 iPad IPSW.
- Built khanhduytran0/devicetree-parse for Linux (clang -fblocks + a behavior-neutral BlocksRuntime shim +
  a getprogname define; upstream Makefile is macOS-only) to convert the device trees to refract's .jsonc.
- Vendored all three under refract-overlay/firmware-cache/ with a README; verified no device-specific data
  (identity fields are syscfg refs or zero). INSTALL.md updated (copy step + open item #3 done).
- Remaining large/device-coupled input: the j96 rootfs DMG (userland + dynamic trustcache), which is a Mac
  build step.

### 2026-12-28 — first-boot (serial) validation path
- Added SERIAL-BOOT.md: honest end-to-end procedure to validate the headless kernel boots over the serial
  console (USB-UART cable required; no screen yet). Grounded in refract's real stages (init/extract-im4m/
  ramdisk/volumes/rootfs/patch-rootfs/build/boot) and its UART capture (tools/capture_serial.py).
- n53kit bring-up: added serial-cable detection + capture (option S), extract-im4m (m), and verbose serial
  boot-args on the boot stage (-v serial=3 …). No llb dfu, iOS 12 preserved.
- Rationale: validate the base boots before investing in the display back-end (ADBE0) RE grind.

### 2026-12-28 — fix: overlay copy on macOS (install -D)
- Bug (found via a user run on macOS): `_apply_overlay` used `install -D -m644` (GNU-only). macOS BSD
  install has no -D → "install: illegal option -- D" ×4; the 4 overlay files were NOT copied, yet the
  step reported "copied". The build would then fail for lack of devices/ports/native13_n53/donor files.
- Fix: portable `_overlay_copy` (mkdir -p + cp) with per-file existence/copy checks; the step now aborts
  loudly (return 1) if any file is missing or can't be copied. Bundle bumped to v0.0.3.

### 2026-12-28 — fix: build requested a non-existent firmware maker
- _build_kc called firmware.get("j96-17H35/kernel.base.raw"), not a refract MAKER -> KeyError.
- Fix: fetch valid j96+n53 kernel.raw, then derive kernel.base.raw by trimming the stray trailing
  Mach-O at max(seg fileoff+filesize) (= end of __PRELINK_INFO). Verified: base md5==known-good,
  family_port clean (verify_problems [], 10 kexts, 35,995,648 bytes). Bundle v0.0.4.

### 2026-12-28 — fix: build needs img4 built + n53 in FAMILY
- Fresh-clone build hit two blockers the cached container masked:
  (1) tools/img4lib/img4 not compiled -> FileNotFoundError when firmware.get unpacks the KernelCache.
  (2) firmware.get("n53-16H88/kernel.raw") -> KeyError: n53, because ports.ipsw_sources.FAMILY had no
      "n53" mapping (patch_ipsw_source added the IPSW to SOURCES but not the board->family entry).
- Fix: ensure_img4() builds img4 (submodules + lzfse + make; COMMONCRYPTO=1 on macOS, plain on Linux),
  called before the kernel fetch; patch_ipsw_source now also adds FAMILY["n53"]="iPhone_4.0_64bit"
  (idempotent, independent of the IPSW check). Verified end-to-end from a cleared kernel cache: img4
  built, both kernels derived, family_port clean (verify_problems [], 10 kexts, 35,995,648 bytes,
  md5 e717165f == known-good). Bundle v0.0.5.

### 2026-12-28 — fix: refract needs Python >= 3.10 (numpy/capstone)
- macOS python3 is 3.9 (Xcode CLT); refract pins numpy 2.2.6 (needs >=3.10) -> ModuleNotFoundError: numpy.
- Fix: ensure_refract_env() resolves a REFRACT_PY: reuse refract/.venv if it imports numpy+capstone;
  else make a .venv from any system python >= 3.10 and pip install -r requirements.txt; else fall back
  to refract's own tools/bootstrap.sh --deps-only (uv Python 3.12). Build + device stages now run via
  REFRACT_PY, not the system python3. (My own stdlib scripts — extract_firmware.py, patcher, audit,
  capture_serial — still use python3.)
- Validated in-container: a clean venv with ONLY requirements.txt builds byte-identical known-good
  (verify_problems [], 10 kexts, 35,995,648 bytes, md5 e717165f), and the menu build path uses the venv.
  The no-system-3.10 bootstrap fallback is refract's official macOS setup (not exercised here). v0.0.6.

### 2026-12-28 — MILESTONE: first clean end-to-end build on the user\x27s Mac
- v0.0.6 "Do everything" on macOS: clone + overlay + FAMILY + firmware + img4 + venv (user had Python
  3.15.3) + family_port, all hands-off. Result: verify_problems [], guessed_slots {}, members 10,
  kernelcache 35,995,648 bytes. Matches the in-container known-good exactly.
- Increment 1 (headless kernel) now reproducible by a normal user from the release bundle. Next: serial
  boot validation on-device (needs USB-UART cable).

### 2026-12-28 — audit: device bring-up + portability pass
- Audited n53kit for macOS (bash 3.2 / BSD coreutils) and fresh-env bugs beyond the build path.
- REAL bug: menu 6 offered i/m/r/v/f/p/b/o but omitted rootfs-finalize (a real refract stage between
  patch-rootfs and build). A manual run in menu order would fail the install. Fixed: added z) finalize
  AND A) all (the full guided flow init->ramdisk->im4m->install[incl rootfs-finalize]->build->boot,
  re-signed with the IM4M) as the recommended, can-not-skip-a-step path.
- check_env: img4 lives at refract tools/img4lib/img4, not on PATH; check its real location instead.
- SERIAL-BOOT.md: recommend menu 6 -> A (all); manual stages marked debug-only, in order.
- No bash-4 features, no GNU-only coreutils, all dir vars quoted (space-safe), .command launcher quoted,
  extract_firmware.py stdlib-only (works on system python 3.9). Bundle v0.0.7.
