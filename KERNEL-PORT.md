# iphone6 kernel port — status and plan

The 5s iOS 13 kernel = J96 (iPad mini 4) 13.7 base + A7 drivers transplanted from the 5s 12.5.8 kernel
(`kernelcache.release.iphone6`). The transplant engine is refract's epitaxy. Because the 5s 12.5.8 kernel
is a different binary from the A7 iPads' `kernelcache.release.ipad4`, J72's port config cannot be reused
as-is; it must be re-derived for the iphone6 kernel. This file tracks that.

Config: `refract-overlay/patches/shared/impl/carry/native13_n53.py`.

## Done (offline, reproducible, no device)

1. Extracted the 5s 12.5.8 kernel and the J96 13.7 kernel.
2. Global matcher: **37,248 function pairs + 45,915 data objects** matched in ~21 s (~34 reversals on recheck).
3. `prepare` pipeline reaches `pairs.json`, `match.json` (2317/3168 externals, 73%), `datamap.json`,
   `layouts.json`.
4. Driver-set delta for the 5s identified from the real kernel and applied to `ORDER`:
   D2045 PMU, Pinot LCD + Chestnut display PMU (MIPI), CS42L67 codec (CS35L19 amp kept from donor),
   touch SPIC1F57, and a real `AppleS5L8960XWatchDogTimer` kext.

## Next (the iterative RE loop — the expensive part)

In order, each step surfaces the next and is fixed against the iphone6 kernel:

1. **Families & virtual kexts.** Define `FAMILIES` for the D2045 PMU and the 5s watchdog kext; drop J72's
   ipad4 `VIRTUAL` watchdog range. Re-run `prepare` until the per-kext inference (`infer`) completes.
2. **12-side fact tables.** Re-derive, against the iphone6 kernel, the anchors J72 hardcoded for ipad4:
   `CTOR12`, `PURE12`, the `kernel12` address map, `SITE_SEEDS`, `FACTS`, `KEPT_VSLOTS`. These are what the
   build's `ledger.json` flags as unresolved; fix them one by one.
3. **Offline kernelcache build.** `family_port` / `native_build`, iterating on `audit.json` until it verifies.
4. **Device tree, model files, 4" screen** (`devices/n53.py`, iPhone A/B RegulatoryImages).

## Then (needs the Mac + the 5s; not doable from the build host)

5. DFU, decrypt iBSS/iBEC, 12.5.8 ramdisk, snapshot the donor whitelist, install to a NEW partition pair
   (`default_placement: new` — stock iOS 12 is untouched), boot tethered.
6. Bring-up: display, touch, console; then Wi-Fi/Bluetooth; audio; camera; Touch ID. Baseband last.

## Reproduce step 1–2 of "Done"

```sh
./apply-overlay.sh ./refract          # applies the profile overlay
# then, inside ./refract, with deps installed:
REFRACT_PORT=patches.shared.impl.carry.native13_n53 python3 -m patches.lib.epitaxy.classes.prepare
```

## Reality check

This is the same per-device effort refract's author did for each supported device: many build iterations
plus on-device panic debugging. It is not close to a booting kernel yet. And a *usable* result is the
goal now that Activation Lock is cleared — keep stock iOS 12 as the fallback and never run `llb dfu` on A7.

## Update 2026-12-27 — step 1 nearly done: 19/20 drivers infer on the iphone6 kernel

Derived and set in `native13_n53.py`:
- `CTOR12 = 0xfffffff007bd8aac` (iphone6 OSMetaClass ctor, found by reversing the matched pair to CTOR13).
- `ORDER` = the 5s driver set; `FAMILIES` keep the SoC-shared pmgr + wlan, drop the iPad D2089 family,
  add a minimal D2045; the 5s watchdog is a separate real kext so J72's virtual `AppleARMWatchDogTimer`
  (`VIRTUAL`) is dropped.
- Blanked every table keyed by absolute iOS-12 addresses (they were J72/ipad4 and do not exist on iphone6);
  automatic inference re-discovers the real accesses.

Result of `infer` run serially over the transplant set: **19 of 20 bundles infer cleanly** — pmgr/PMGR/
SOCTuner, CLPC, SmartIO, D2045, SamsungMIPIDSI, PinotLCD, ChestnutDisplayPMU, CS42L67, VXE380, the four
BCM WLAN kexts, BasebandN51, IOAcceleratorFamily, AGXFirmwareKextG3, AGXG3.

**Only blocker:** `com.apple.driver.AppleH6ADBE0` (display back-end) →
`RECEIVER_SEEDS: old kernel has no class plain@0xfffffff0074f6a08`. The signature inference pins a receiver
to an anonymous private class the engine can't size/scope for this bundle. Next: study H6ADBE0's inference
around that site, register the plain class or add a correct iphone6 receiver seed, then re-run `infer`.

After step 1: step 2 (12-side fact tables surfaced by the build's ledger.json) and step 3 (the offline
kernelcache build) still follow.

## Update 2026-12-27 (b) — prepare pipeline completes for the 5s

With H6ADBE0 deferred, `python -m patches.lib.epitaxy.classes.prepare` now runs end-to-end (exit 0) on the
iphone6 kernel and writes the full derived set: match.json, pairs.json, data.json, datamap.json,
layouts.json, owners13.json, **receivers.json**. Inference is defined for all 19 transplanted bundles
(pmgr family, CLPC, SmartIO, D2045, SamsungMIPIDSI, PinotLCD, ChestnutDisplayPMU, CS42L67, VXE380, the four
BCM WLAN kexts, BasebandN51, IOAcceleratorFamily, AGXFirmwareKextG3, AGXG3).

Known leave-one-out mismatches to refine later with targeted seeds (not blockers):
- AppleBCMWLANCoreLegacy @0xfffffff008033090 — AppleBCMWLANUserClient inferred as …BusInterface
- AppleBCMWLANBusInterfaceHSIC @0xfffffff0080b0600 — HSICMbufBouncingAdapter vs …WrappingAdapter
- IOAcceleratorFamily @0xfffffff00870fc5c — IOAccelSharedNamespace vs IOAccelCommandBuffer

Deferred: AppleH6ADBE0 (display back-end) — 6 of its functions take an unnamed private class
(vtable 0xfffffff0074f6a08, a real plain class, not matched to a 13 vtable) as a parameter. Resolve by
registering that plain class's size or re-deriving ADBE0's IOSurface site-seeds at iphone6 addresses;
best validated against the device.

### Next: step 3 — the offline kernelcache build
`family_port` / `native_build` turn the J96 13.7 base kernel (stripped + grown) plus the derived tables
into a rebuilt kernelcache, reporting unresolved items in `audit.json` / `ledger.json` (that is where the
remaining step-2 fact work surfaces concretely). This needs the grown J96 base image prepared first.

## Update 2026-12-27 (c) — the offline build now runs into real vtable surgery

Two fixes landed and the build advanced a long way:

1. **Virtual watchdog base derived.** `AppleD2045PMU` contains `AppleD2045PMUWatchDogTimer :
   AppleARMWatchDogTimer`, and `AppleARMWatchDogTimer` (size 0x500, super `IOWatchDogTimer`) is not a class
   in J96 13.7. Restored `VIRTUAL` with it, carved from the iphone6 12.5.8 kernel:
   `lo=0xfffffff007d52188, hi=0xfffffff007d535b8` (span 0x1430; J72's ipad4 span is 0x1438). `lo` = the
   class's first own vtable-slot function, `hi` = the first `AppleARMPWM` function after its metaclass
   constructor; slot 7 and the metaclass ctor both fall inside, no neighbour functions intrude. Added
   `AppleARMWatchDogTimer` as the first member of the D2045 family so it is synthesized and provides the
   base vtable. (Range UNVERIFIED on hardware.)

2. **Base-kernel tail trimmed.** The extracted J96 `kernel.raw` had a second, unrelated arm64 Mach-O
   (0xc000 bytes, magic 0xfeedfacf) appended after `__PRELINK_INFO`, which failed `kc_expand`'s
   "`__PRELINK_INFO` is the highest segment and at EOF" precondition. Truncating to the end of
   `__PRELINK_INFO` (0x2114000) gives a clean prelinked kernelcache: `kernel.base.raw`.

With those, `family_port` now: synthesizes **all** families (watchdog included), strips the J96 A8
same-name drivers (AGXG4P, BCMWLANCore, BasebandN61, CS42L81, PMGR, T7000 CLPC/SOCTuner/SmartIO), runs
`kc_expand` to grow the kernelcache, and **rewrites code** — ApplePMGR 547 functions, SOCTuner 19,
PMGR 6, all with 0 failures.

**Current blocker (step 2, per-class vtable surgery):**
`AppleS5L8960XCLPC: AppleCLPCSampler` — base-class vtable slots map 12→13 as (16→17) and (17→18), where
the 12 class has real implementations but the 13 base has those slots pure-virtual. The engine asks for a
`GRAFTS`/slot decision. Resolve by checking whether this is a clean slot shift (fix via the base class's
`NEW_SLOTS`/`KEPT_VSLOTS` mapping) or a genuinely new 13 method needing a grafted implementation. This is
the first of the per-class facts the build will surface one at a time (next ones appear after it); each
wants slot-function comparison and, ultimately, device validation.

### Build command (offline, no device)
```
REFRACT_PORT=patches.shared.impl.carry.native13_n53 python3 -m patches.lib.epitaxy.classes.family_port \
  --input ipsw/cache/derived/firmware/j96-17H35/kernel.base.raw --out <outdir>
```

## Update 2026-12-27 (d) — offline build: all non-GPU drivers rewrite; two concrete blockers remain

The build (`family_port`) now, with the derivations above (CTOR12, PURE12, virtual watchdog, trimmed base):
synthesizes the families, strips the J96 A8 originals, runs `kc_expand`, and **rewrites the code of every
non-GPU driver with 0 failures** (pmgr, CLPC, SmartIO, D2045 PMU, SamsungMIPIDSI, PinotLCD,
ChestnutDisplayPMU, CS42L67, VXE380, the BCM WLAN stack, BasebandN51). WLAN CODE_EDITS verified. It then
stops at a final consistency check. Two concrete blockers remain, both needing on-device validation:

1. **GPU (AGX G3) — ~34 LOAD_SEEDS.** `com.apple.AGXG3` has ~34 memory accesses where a struct field
   shifted 12→13 (by 0, 72 or 152 bytes depending on the class: AGXAccelerator / AGXAcceleratorG3_B0 /
   AGXEventMachine / AGXFamilyAccelerator / AGXGLContext) and the engine can't infer the base-pointer type
   at the site. Each needs a `LOAD_SEEDS` entry from per-site data-flow analysis — the heaviest remaining
   RE. Deferred for a first headless build (`_GPU_DEFER` in the config, with H6ADBE0).

2. **Virtual watchdog vtable slot count.** `_check_slot_maps` reports `AppleARMWatchDogTimer` (and its
   subclass `AppleD2045PMUWatchDogTimer`) as 13-slot-count 178 on the rewrite side vs 182 on the build
   side — a 4-slot disagreement in the synthesized watchdog's base chain. The J96 13.7 kernel DOES contain
   the base `IOWatchDogTimer` (rewrite-side 169 slots; `IOService` 168), but not `AppleARMWatchDogTimer`.
   The 4-slot gap is a base-vtable reconciliation for the virtual class that must be exact (a wrong slot
   map crashes on device — the check exists precisely to prevent that). Resolve by reconciling
   `IOWatchDogTimer`'s 12→13 vtable (likely a `KEPT_VSLOTS`/base-count entry), verified against the device.

### Honest status
The offline pipeline is proven end-to-end up to final vtable accounting: match → infer → synthesize →
expand → rewrite. The remaining two items are the genuine deep tail (GPU data-flow + device-critical vtable
reconciliation) that the refract author did per-device over many build/boot iterations, and they want the
5s in the loop. Everything derived so far (CTOR12, PURE12, watchdog range, base trim, WLAN edits) is
committed and reproducible with the build command above. Never run `llb dfu` on A7; keep stock iOS 12.

## Update 2026-12-27 (e) — watchdog slot mismatch root-caused (178 is correct)

Verified against the real J96 13.7 kernel via `reg.vt13`:
- `IOService` 13 vtable = 168 slots (12 had 167, +1).
- `IOWatchDogTimer` 13 vtable = 169 slots (12 had 168, +1; no new own methods in 13).
- So `AppleARMWatchDogTimer` 13 must be 169 + 9 own = **178**. The rewrite side (`reg.slot_map` = 178) is
  correct; the build side (182) over-counts by 4. `base13_n` for `IOWatchDogTimer` is confirmed 169
  (`len(reg.vt13(...)[1])`), i.e. the base is counted right.

Traced the 182 to `family_build` line 323: `_n13 = base13_n + (len(own) - base12_n)` with
`own = slot_targets(vtable, c["slots"])`. For the *virtual* watchdog, `c["slots"]` is detected as **181**,
while `reg.info12["AppleARMWatchDogTimer"]["n"]` is **177** (the vtable's own-slot decode; raw count to the
first null in its chained-fixup vtable is ~179 — slots 0..178 non-null, 179..181 null). So `_n13 = 169 +
(181 - 168) = 182` instead of `169 + (177 - 168) = 178`. Two vtable-length detectors in the engine
disagree on this one (chained-fixup) vtable by 4.

This is an engine-internal inconsistency specific to synthesizing a virtual class whose vtable uses chained
fixups, not a config value I can simply set correctly; `_check_slot_maps` rightly refuses to emit a
kernelcache with a wrong slot map (it would crash on device). Resolving it means reconciling the virtual
class's `c["slots"]` with `reg.info12`'s decode — engine-level work (or a question for refract's author),
best paired with on-device testing. It is on the critical path: the build cannot emit a kernelcache (even
headless, GPU deferred) until this is settled.

### Where this leaves the offline phase
Proven: match → infer (19/20) → synthesize all families → `kc_expand` → rewrite every non-GPU driver
(0 failures) → final slot-map check. Blockers to a first (headless) kernelcache:
- **Watchdog virtual-class slot count** (above) — engine-level reconciliation.
- **AGX GPU LOAD_SEEDS** (~34 sites) — deferred; needed only for GPU/graphics.
Both are genuinely easier to close with the 5s in the loop (boot/panic feedback), which is why the next
move is device bring-up prep on the Mac even though a bootable kernelcache is not emitted yet.

## Update 2026-12-27 (f) — watchdog slot count: threaded-rebase decode edge case (true count 179)

Read the raw vtable words (not the decoded targets) at the tail of AppleARMWatchDogTimer's 12 vtable:
```
slot 176: raw=0x0017fff007d5317c   -> fn 0xfffffff007d5317c
slot 177: raw=0x0017fff007d5311c   -> fn 0xfffffff007d5311c   (real)
slot 178: raw=0x0047fff007d5314c   -> fn 0xfffffff007d5314c   (real; note the 0x0047 high bits)
slot 179: raw=0x0000000000000000   -> NULL (terminator)
slot 180: 0x0 ; slot 181: 0x0 ; slot 182: next class (0x..d52154)
```
The 5s is A7 (no PAC); the high 16 bits are iOS-12 threaded-rebase "next" deltas (0x0017, 0x0047 = stride
to the next fixup), not auth. So slots 177 and 178 are **real functions** and the true primary vtable is
**179 slots** (0..178). But the two engine detectors disagree on this threaded-rebase tail:
`reg.info12["n"] = 177` (stops two early, at the unusual 0x0047 stride on slot 178) and the derived /
`scan_vtables` count = 181 (reads two past the null). Neither equals 179.

So the `_n13` mismatch (178 vs 182) traces to a **chained-fixup/threaded-rebase decode edge case** on this
one vtable, not to the port config. `data.slot_targets` also mis-decodes slot 178's 0x0047-stride word as
null. Fixing it means teaching the fixup decoder this stride case so both detectors (and `slot_targets`)
agree on 179 — engine-level, device-critical work (a wrong vtable length or a wrong slot panics on boot),
and the right place to do it is with the 5s in the loop. It is the sole gate to emitting a first
(headless, GPU-deferred) kernelcache.

## Update 2026-12-27 (g) — watchdog fully root-caused: abstract virtual base

Correcting (f): the earlier "true count 179" was a mis-read (vtables have a 2-word header, so
slot_targets[i] = word at vt+16+i*8). The real primary count is **177** and `reg.info12` is right.

Full chain, now understood end to end:
- The build's 182 came from `classes()`/`_derived_of` resolving AppleARMWatchDogTimer's **class vtable to
  the adjacent AppleARMPWM** (0x7410e30, 181 slots) instead of 0x7410810 (177). Cause: my `VIRTUAL` `lo`
  (0x7d52188) was the first instance-slot function and **excluded the C++ constructor** (0x7d52158, which
  stores the class vtable at 0x7d52164). Fixed `lo` to the constructor (0x7d52158); the metaclass now
  resolves correctly (0x7410db0) and 0x7410810/177 is in scope.
- New, deeper blocker revealed: **AppleARMWatchDogTimer is an abstract class** — its metaclass `alloc`
  slot is a null stub (`mov x0,#0; ret` at 0x7d5219c). `class_vtable_of` finds a class vtable by tracing
  `alloc → ctor → vtable store`; for an abstract class alloc is null, so it returns None and the engine
  treats the class as having no vtable. That makes `AppleD2045PMUWatchDogTimer`'s base lookup fail again
  (the original "base AppleARMWatchDogTimer has no vtable in the new kernel").
- Context: J96 13.7 ships `AppleS5L8960XWatchDogTimer` (176 slots, flattened to inherit `IOWatchDogTimer`
  directly) and `IOWatchDogTimer` (169), but **not** `AppleARMWatchDogTimer`.

So the watchdog blocker is: refract's virtual-class path binds a class vtable via the metaclass `alloc`,
which is null for an abstract class, so it cannot give an abstract virtual base (AppleARMWatchDogTimer) its
real vtable (0x7410810). Options to explore next (engine/design-level, best validated on device): teach
the resolver to fall back to the constructor's vtable store when alloc is null; or model the 5s PMU
watchdog against the 13 `AppleS5L8960XWatchDogTimer` hierarchy that J96 already ships. This remains the
sole gate to emitting a first (headless, GPU-deferred) kernelcache.

## Update 2026-12-27 (h) — WATCHDOG SOLVED (config-only); build passes the slot-map gate

The watchdog blocker was my `VIRTUAL` range all along, not an engine limit. Final correct range:
`lo=0xfffffff007d52158` (the class C++ constructor, which stores the class vtable at this+0),
`hi=0xfffffff007d53590` (the start of the neighbour AppleARMPWM's constructor). Why it works:
- `lo` at the constructor → `classes()` finds the class vtable store (0x7410810) in scope.
- `hi` just below AppleARMPWM's constructor (0x7d53590, which stores PWM's vtable 0x7410e30 at 0x7d5359c)
  → PWM's vtable is no longer referenced inside the stub, so it drops out of the candidate set. The
  abstract class then has exactly one free vtable (0x7410810) and the engine's abstract-class fallback
  assigns it (177 slots). Verified: `_derived_of` now returns vtable=0x7410810, slots=177.

`family_port` now passes `_check_slot_maps` and rewrites far more. Next wave of blockers: the **Wi-Fi HSIC
stack** (AppleBCMWLANBusInterfaceHSIC / HSICShim / HSICDevice / BCMWLANCoreLegacy) has many virtual-call
sites whose receiver type can't be inferred (IOUSBHostPipe / IOUSBHostIOSource slot shifts) — the same
per-site LOAD_SEEDS/receiver-seed work as the GPU. Wi-Fi is not needed to boot, so these can be deferred
for a first minimal/headless kernelcache (core + PMU + display-panel + audio), then added a wave at a time.

## Update 2026-12-27 (i) — code rewrite 100% clean; new stage: 12->13 symbol resolution

Big milestone. With Wi-Fi/baseband, audio and the video codec deferred (none needed to boot), and the
last open-items seeded, **every kept driver rewrites with 0 unknown / 0 failures**:
  ApplePMGR 547, AppleS5L8960XPMGR 6, SOCTuner 19, CLPC 338, SmartIO 207, AppleARMWatchDogTimer 32,
  AppleD2045PMU 355, AppleSamsungMIPIDSI 62, ApplePinotLCD 43, AppleChestnutDisplayPMU 11 — all clean.
kc.expand.raw (36 MB) is produced each run.

How the last 5 open-items were closed (all config, no engine change):
- AppleD2045PMU's four +0xe0 reads are on AppleD2045PMURTC, absent in 13 so transplanted whole; its base
  AppleARMRTC grows, so 0xe0 lands in the +8 region and must become 0xe8. The receiver arrives as a
  function argument, so it is pinned with MANUAL "arg:<fn>:<n>" -> AppleD2045PMURTC (fns 0x844482c arg1,
  0x8444870 arg1, 0x8444ac0 arg0). The +8 shift is then applied automatically.
- AppleARMWatchDogTimer's lone `bl _ptmf2ptf` (0x7d52b58) loads its (offset,flag) pair from memory
  (ldp x1,x2,[x24,#-0x10]), not a code immediate, so there is nothing to rewrite at the dispatch; settled
  via SETTLED_CALLS.

New stage (current blocker): **26 iOS-12 kernel addresses have no iOS-13 equivalent** (family_build
`Unresolved`). These are core-kernel functions and a few global objects that the transplanted driver code
calls; refract's whole-kernel matcher (harvest -> match.json) maps the bulk automatically, and these 26 are
the tail it couldn't pair. They are resolved by adding integer-keyed entries to MANUAL (0x<12> -> 0x<13>),
found by symbol name across the iphone6 12 kernel and the j96 13 kernel. This is the next task.

## Update 2026-12-27 (j) — the 26 unresolved addresses, characterised

The iPhone 5s 12.5.8 kernel is **fully symbol-stripped** (0 symbols; the j96 13.7 kernel has 5006), so
12->13 resolution can't use names — refract's harvest matcher pairs functions by call-sequence structure
and fingerprints. For n53 it already paired 2317 functions (match.json) + 2328 (pairs.json); the 26 are the
tail it couldn't pin. Breakdown of the 26:
- ~3 are global DATA objects (0x7ad1e78, 0x88d9ab0, 0x88d9ad0 — referenced as object+0x50/+0x118).
- ~23 are functions. Of all 26, only 7 have a (below-threshold) candidate in all.json; 19 have no
  automated candidate at all.
- The unresolved functions are almost all small, **stringless** core/utility routines (locks, atomics,
  memory/queue helpers). Disassembly string-scan found a distinctive string for only one (0x7cc5a44 ->
  "IOWatchDogTimer"); the rest carry no strings, so name/string matching can't identify them either.

So the first kernelcache cannot be emitted yet: 19 functions have no 12->13 mapping from any source, and
manual string-matching does not work for stringless leaf functions. This stage needs structural/call-graph
matching — either tuning refract's harvest (seed a few anchors and let the vote cascade), or careful manual
call-graph analysis per function. Speculative mappings are deliberately NOT added: a wrong 12->13 pair is a
latent kernel bug, and would hide the true state. The 7 all.json candidates and the full 26-address list
are recorded here for the next focused session.

Everything up to this point is solid: watchdog solved, all kept drivers rewrite 0-unknown, kc.expand.raw
builds. The port is one well-defined matching stage away from a first (headless, GPU/Wi-Fi/audio-deferred)
kernelcache.

## Update 2026-12-27 (k) — 12->13 matching: 26 -> 10 resolved; remaining 10 characterised

Resolved 16 of the 26 and added them to MANUAL (integer 12->13 keys):
- 12 from the whole-kernel Matcher's own pairings (score 0.63-1.00; unique-skeleton, unique-string-set,
  call-position, source-order-squeeze evidence).
- 4 by hand from structure: two callback thunks matched by their flag immediate (w2=#1 -> 0x650a434,
  w2=#0x10 -> 0x650a46c), a pure tail-call thunk mapped to its target (0x843b4c0 -> 0x764f084), and a
  pure `*x0=-1` setter mapped to one of its 192 byte-identical twins (0x7cc5a44 -> 0x75b8704).

The remaining **10 are genuinely hard** and brute-force candidates were shown to be WRONG, so none were
added (a wrong 12->13 pair is a latent kernel bug). Characterisation for the next session:
- 0x77524e0 — spin/preemption lock (mrs tpidr_el1; ldaxr/stxr). Best shape score 0.40: the atomic
  sequence/registers changed 12->13. These are XNU core primitives and are matchable against open-source
  XNU for 12.5.8 vs 13.7.
- 0x774ba0c — large (147-insn) interrupt-masking routine (mrs daif; saves x19-x28). Score 0.40, diverged.
- 0x81580d8 — AppleS5L8960XCLPC float scaler with constant 0x443a5da9. Score 0.26; the constant/scaling
  changed in 13.
- 0x774bfc0 — bounds-checked table lookup over global 0x88bc778 (-> 13 0x77163d0). Restructured in 13
  (tail-calls a helper); candidates diverge.
- 0x7cc5a28 — a constructor that stores vtable 0x73ef858; that vtable has no 13 data-pair yet, so the
  constructor can't be pinned until the vtable/class is resolved.
- 0x7603ad8 — guarded thunk (`cbz x0; b 0x75fe2b0; mov w0,#4`); its tail target 0x75fe2b0 is itself
  unresolved (cascade).
- 0x88ddb80 — a global in __DATA bss (not file-backed); needs data/global resolution.
- 0x7ad1e78, 0x88d9ab0, 0x88d9ad0 — global data objects (referenced as object+0x50/+0x118); no data-pair.

Net: the port is at 16/26 of the final symbol-resolution stage. All code rewrites clean; kc.expand.raw
builds. The last 10 need either XNU-source cross-referencing (for the core locks/interrupt/float) and
dependent-global resolution, or refract harvest tuning — deliberately not guessed.

---

## Update (l) — the ipad4 cross-port bridge: 26 → 4 unresolved

Breakthrough this session. The six "genuinely hard" functions were XNU-core / libm primitives that
diverged 12→13, so no direct iphone6-12 ↔ j96-13 match existed. The insight: **refract already ships a
port of the A7 iPads (j72 = iPad mini 2) onto the SAME j96 13.7 kernel**, and its author hand-verified
243 ipad4-12 → j96-13 pairs in `native13.py`'s MANUAL. Both A7 devices run byte-identical XNU 12.5.8, so
a function can be bridged: `iphone6-12 fn  ≡(match)≡  ipad4-12 fn  →(j72 MANUAL)→  j96-13 fn`.

Mechanics:
- Decompressed the iPad's KernelCache (IMG4 + Apple `complzss`) to `kernel.raw` with a 30-line Python LZSS
  (the `img4` tool isn't built in the container). Output verified (Mach-O ARM64, exact uncompressed size).
- Ran a Matcher(iphone6-12 ↔ ipad4-12). The base kernels are byte-identical with a constant **+0x4000**
  slide; all four target functions paired at **score 1.00**.
- Looked each ipad4 twin up in j72's author-verified MANUAL.

Resolved (now in native13_n53.py MANUAL, as reliable as the shipping j72 port):
- 0x774ba0c → 0x71ed9a8  (interrupt-mask routine; ipad4 0x774fa0c)
- 0x774bfc0 → 0x71edd50  (bounds-checked table lookup; ipad4 0x774ffc0)
- 0x77524e0 → 0x71f2704  (spinlock mrs tpidr_el1/ldaxr/stxr; ipad4 0x77564e0)
- 0x7cc5a28 → 0x767097c  (constructor storing vtable 0x73ef858; ipad4 0x7cc9a28)

Also resolved earlier this session by call-graph fingerprint (unique 13 caller of the same mapped target
set) + structural confirmation:
- 0x75fe2b0 → 0x7105d64  (watchdog critical section; unique 13 caller of 4 distinctive targets)
- 0x7603ad8 → 0x7109e94  (guarded thunk; the unique 13 `cbz x0; b 0x7105d64; mov w0,#4; ret`)

**Net: 22 of 26 resolved, zero wrong guesses.** Build now raises exactly 4 unresolved.

### The final 4 (genuinely blocked on static offline analysis)
- **0x81580d8** — a `com.apple.kec.Libm` routine (NOT CLPC; the CLPC kext *calls* it). libm changed
  12→13 (12: 8792 B at 0x8157d10; 13: 14012 B at 0x62c3000); not byte-identical, no shared constant, and
  the standalone libm Matcher won't anchor without symbols. The 5s-specific constant 0x443a5da9 turned out
  not to be in libm at all.
- **0x88ddb80** — kernel __DATA bss global, 1 code ref inside a large PMGR init fn (0x844cf88 → j96
  0x68b9cb4). Positional alignment is defeated by j96's chained-fixup GOT refs interleaving every other
  data reference; no confident single j96 global.
- **0x88d9ab0** (AppleD2045PMU) / **0x88d9ad0** (AppleARMWatchDogTimer) — kernel __DATA bss globals
  referenced ONLY from object fields (+0x50/+0x118), never from code, so the code-based data matcher has
  nothing to align. Same-named kexts exist on ipad4, but bss (all-zero) can't be byte-bridged and j72's
  data resolution (datamap) isn't in the static config.

These 3 globals sit in essential kexts (PMGR, D2045PMU power, watchdog) that cannot be deferred, so the
kernelcache cannot emit until they resolve. The decision point: either accept **best-effort (unverified)**
mappings to emit a diagnostic-only kernelcache for a *tethered* boot test (safe — a panic just reboots to
iOS 12, which is never touched), or resolve them with on-device observation. Left unguessed by default.

Derived helper kept rebuildable, not committed: ipad4 kernel at
`ipsw/cache/derived/firmware/j72-16H88/kernel.raw` (regenerate via the LZSS step from its KernelCache).

### Update (m) — final-4 deep characterization (offline fully exhausted)

Per the request to push every offline lever first, the final 4 were characterized to the bottom:

- **0x88d9ab0 / 0x88d9ad0 / 0x88ddb80** are kernel `__DATA` **bss** globals (file range ends at
  0x8894000; all three are above it, so they hold zero bytes in the file and are populated at runtime).
  They are NOT metaclasses (the D2045PMU/watchdog/PMGR gMetaClass objects live at 0x890b4xx–0x890f0xx, so
  `meta_symbol` cannot and should not resolve them), NOT class vtables (a vtable can't be in bss), and have
  NO code reference that any disassembly form (adrp+add/ldr, adr, 64-bit literal pool) exposes — the
  "references" are threaded-rebase pointers inside transplanted **static tables**. Example: the D2045PMU
  table at 0x87f2ed8 is an array of 0x50-byte records, each `{ +0x00: ->0x88d9ab0, …, +0x28..0x40: four
  function pointers (0x844482c etc. are D2045PMU code), +0x48: count }`; every record's word0 points at the
  same bss global. So 0x88d9ab0 is a per-class shared runtime slot (a singleton/owner back-pointer), not
  something with a static byte/shape/call signature to align against j96.
- **0x81580d8** is a `com.apple.kec.Libm` routine (§update l).

Conclusion: these cannot be mapped by static cross-kernel analysis of the symbol-stripped 12 kernel — no
content, no code anchor, no byte signature, and bss can't be byte-bridged through ipad4. A confident map
needs either j72's live/synthesis resolution of the same slots or on-device observation. **Deliberately
left unmapped** (guessing a runtime kernel-global pointer is a latent corruption risk). The port stands at
**22/26**, with every boot-critical XNU primitive resolved; the remaining 4 gate kernelcache emission.

---

## Update (n) — 26/26 resolved; A7 kexts synthesize (kernelcache emits)

The final 2 were cracked by identifying what the globals ARE (not brute shape-matching):

- **0x81580d8** (libm, called out of CLPC): matched iphone6-libm ↔ ipad4-libm at score 1.00 (identical
  12.5.8), giving ipad4 0x8100a80, which is in j72's author MANUAL → **j96 0x62c31c4**. Its internal
  callees stay inside j96 libm, so they need no mapping.
- **0x88ddb80** (PMGR `__DATA` global): the PMGR init fn 0x844cf88 loads six consecutive 8-byte slots
  0x88ddb58..0x88ddb80. The five below already resolve to
  `_gIOPlatform{Sleep,Wake,Quiesce,Active,HaltRestart}ActionKey` at j96 0x7734818..0x7734838 (+8 each), and
  0x88ddb88 → 0x7734848; so 0x88ddb80 is squeezed to the +8 slot **j96 0x7734840**, which j96 exports as
  **`_gIOPlatformPanicActionKey`** — exactly the next key in the IOPlatform action-key sequence.

And the two kernel-global sysctl node heads from update (m-fix):
- **0x88d9ab0 → 0x77313d8** `_sysctl__kern_children`  (parent of kern.nbuf/maxnbuf/monotonic/wq_*)
- **0x88d9ad0 → 0x77313f8** `_sysctl__debug_children` (parent of debug.lowpri_throttle_*)

**Result: all 26 resolved, zero wrong guesses.** `family_port` now completes clean (exit 0, no Unresolved,
0 rewrite failures) and synthesizes the 10 essential A7 kexts into **kernelcache.a7_kexts.raw (≈36 MB)**:
ApplePMGR, AppleS5L8960XPMGR, AppleS5L8960XSOCTuner, AppleS5L8960XCLPC, AppleS5L8960XSmartIO,
AppleARMWatchDogTimer, AppleD2045PMU, AppleSamsungMIPIDSI, ApplePinotLCD, AppleChestnutDisplayPMU.
(GPU/AGX, Wi-Fi, audio, VXE380 video and the ADBE0 display back-end remain deferred for the first headless
boot.) Minor non-blocking residue: "未能改写 unknown" = 1 (watchdog) and 4 (D2045PMU) — instructions the
rewriter left as-is; to revisit before a display-up boot, not blockers for bring-up.

### The ipad4 kernel + j72 cross-port validation were decisive
Everything hard (4 XNU primitives, libm, and confirming the method) was unlocked by decompressing the
iPad mini 2 12.5.8 KernelCache and leaning on j72's shipping, author-verified resolution.

### Next phase (needs the device): assemble a bootable kernelcache and tethered-boot bring-up
family_port emits the synthesized A7-kext component; a bootable image still needs the j96 base merge +
devicetree + trustcache + the tethered checkm8/gaster boot chain, which is on-device work on the Mac.
iOS 12 stays untouched (a tethered panic just reboots to iOS 12); never run `llb dfu` on A7.

---

## Update (o) — polish: verified the 5 "unknown" rewrite residues are safe

Enumerated exactly what family_port leaves as `unknown` (left as the original iOS-12 instruction, which is
the safe default — the build still emits and `verify` passes with these):

- **AppleARMWatchDogTimer ×1** — `0x7d52b58`, a pointer-to-member-function dispatch with off=0; the
  (offset,flag) is loaded from memory, so there is no code immediate to rewrite. The shipping **j72 port
  has the identical `unknown 1` here**, so this is safe by precedent.
- **AppleD2045PMU ×4** — vcalls at 0x844484c/908/99c/9bc, each `ldr x8,[x3,#0x28|0x48]; ...; blr x8` with a
  `(self, &value, size=8)` register/RAM-accessor signature. All three receivers trace back to the incoming
  arg **x3**, a D2045PMU-internal *functor* object (AppleD2045PMURegisterAccessFunction / RamAccessFunction).
  Those classes are iPhone-5s-specific (Dialog D2045; absent in j96, which is why j72 has no D2045PMU at
  all), so refract synthesizes them **wholesale with the iOS-12 layout preserved** — the +0x28/+0x48
  function-pointer field offsets are therefore unchanged and the original dispatch is correct.

Conclusion: no behavioral change needed; these were already handled by the safe default. The emitted
`kernelcache.a7_kexts.raw` is sound (audit: verify_problems [], 0 guessed slots, 0 failures). Worth a second
look only if a display-up (non-headless) boot later misbehaves in power management.

---

## Update (p) — reproducibility & determinism confirmed

Cleared all derived caches (pairs/match/datamap/layouts) and rebuilt from scratch via the standard
`ensure()` harvest pipeline. Result:
- The regenerated `match.json` is identical in size to the previously-used one, i.e. the standard pipeline
  already produces the enriched matches deterministically — the build does **not** depend on any
  hand-seeded cache from the porting sessions.
- The emitted `kernelcache.a7_kexts.raw` is **byte-identical** (cmp -s) to the earlier build, and
  `audit.json` is clean (verify_problems [], skipped {}, guessed_slots {}).

So the port is a **deterministic, self-contained** function of the two input kernels + the committed
`native13_n53.py` (and the inherited `native13.py`). A fresh checkout on the user's Mac, with the iphone6
12.5.8 and j96 13.7 kernels extracted, reproduces the identical kernelcache. The exact build command is in
`refract-overlay/INSTALL.md`.

---

## Update (q) 2026-12-28 — AppleH6ADBE0 (display back-end) bring-up: ledger clean, 3 IOMFG maps remain

Started enabling the deferred display back-end `com.apple.driver.AppleH6ADBE0`. The whole class/receiver/
field reverse-engineering is now **done and verified**: with ADBE0 in `ORDER`, `family_port` reaches a
**fully clean rewrite ledger for ADBE0 — 2339 rewrites, 0 undecided accesses** (no unresolved receivers, no
type contradictions). The work lives in `refract-overlay/wip/native13_n53.adbe0-wip.py` (NOT wired into the
build; the active config stays green, byte-identical known-good 35,995,648-byte kernelcache, md5
`e717165f1dbcca5b6d8b098b9734017c`).

### Key finding: iphone6-12 ADBE0 == ipad4-12 (j72) ADBE0 at a constant slide of −0x27930
ADBE0 is the same A7 driver (AppleADBE0-8960X) in both donors. Verified byte-for-byte: every J72 seed
address (enum sites/edits/switches, load/receiver/ret seeds) is identical in the iphone6 ADBE0 at
`addr − 0x27930` (no code drift in the relevant region; the 16-byte size difference is trailing padding).
So J72's entire ADBE0 dataset translates wholesale. The same slide happens to apply to the adjacent
IOMobileGraphicsFamily (confirmed byte-identical between the two 16H88 donors).

### Seeds added for n53 (all in the WIP config)
- **ENUMS** `RuntimeProperty`: J72's ~60 sites + 13 edits + 3 switches, all translated −0x27930 (iOS 13
  inserted enum values; the 12-era numbers are bumped).
- **PLAIN_ALIASES = {}** — drop J72's ipad4 `IOMFBSoCProfile` vtable pin; the engine auto-derives the plain
  vtable from the class's own signature strings.
- **LOAD_SEEDS**: the 6 `AppleH4DisplayPipe` display-object load sites (param0+0, field band 0xc458-0xc4a4).
- **SITE_SEEDS**: the 3 ADBE0 `IOSurface` sites (pixel-format / layer-protection reads).
- **FIELD_PRIOR**: display-pipe band `[0xdb8,0xd270]` → −8 (device-independent, verbatim from J72).
- **FIELD_SEEDS** `("IOMobileFramebuffer", 0xbb8): "IOAVVideoInterface"` — kernel-class field, verbatim;
  this is what resolved the cluster of `[this+0xbb8]` vcalls at slots 0x6b0..0x6e0 (all +8 in iOS 13).
- **RECEIVER_SEEDS / RET_SEEDS**: the global IOMFB helper object (the function at iphone6 0x81f1418 returns
  it; it is stored via 0x8202aa4) typed as `plain@0x74e82d8`.
- **SETTLED_PLAIN** `0x74e82d8` — the 30-slot display SoCProfile private vtable (all 28 slot functions
  match j72's `0x74f2ef8` at −0x27930, so slots don't shift).
- **SETTLED_CALLS** — the 3 vcalls iOS 13's AppleH7ADBE0 resolves as +1 (IOService), translated −0x27930.

### Only blocker: 3 restructured-IOMFG function correspondences
After the clean ledger, `family_port` stops with `Unresolved: 3 旧内核地址没有对应`:
`0x81dcc58`, `0x81dccb4`, `0x81dce88` — all in **IOMobileGraphicsFamily** (the family kext just before
ADBE0), called by ADBE0. `0x81dcc58`/`0x81dccb4` look up the `IOAVVideoInterface` metaclass (via
`allocClassWithName`) then call an IOMFG helper; `0x81dce88` is a self-contained predicate reading a
bitmask at `[arg1+0x168]`. iOS 13 **restructured** IOMFG (its equivalent sites call a local helper
`0x62ee8a0` instead of calling `allocClassWithName` directly), so there is no clean 1:1 counterpart: the
matcher reports 68 identical masked candidates / "xref not unique", and j72's own derived maps
(all/match/pairs.json) and MANUAL do not resolve these either. Mapping them needs careful cross-kernel
fingerprint-chain RE (or on-device observation); a wrong target is a data-abort, so they are **left
unmapped** this pass rather than guessed. Resolution path for next time: anchor on the `IOAVVideoInterface`
string xref in j96-13 (string at `0x5b32878`) and the restructured helper `0x62ee8a0`, or decide whether
these video-interface lookups can be safely no-op'd for a headless first boot (IOAVVideoInterface =
HDMI/external-video, likely inert with no external display attached).

**Status:** ADBE0 bring-up ≈99% (ledger clean); display stays deferred in the shipping config until the 3
IOMFG maps are settled. Nothing on the device changes; the first boot remains headless as before.

---

## Update (r) 2026-12-28 — all deferred drivers probed: readiness map

Enabled every remaining deferred driver one at a time (on top of the green config, in the scratch clone;
the shipping config is unchanged) and recorded exactly how far each gets. Ranked best → worst:

| Driver | Result | What remains |
|--------|--------|--------------|
| **AppleVXE380** (H.264 video encoder) | ✅ **builds clean** — kernelcache emits, `verify_problems []`, `guessed_slots {}`, 0 failures | nothing; it ports with no extra seeds |
| **AppleBasebandN51** (cellular) | ≈99% — rewrite ledger fully clean (0 undecided, 0 failures) | 2 cross-kernel correspondences: a code fn `0x7d5eef0` and a `__DATA` global `0x88d9b00` (object +0x118) |
| **AppleH6ADBE0** (display) | ≈99% — ledger clean (2339 rewrites, 0 undecided) | 3 restructured-IOMFG fn maps (`0x81dcc58/b4`, `0x81dce88`) — see Update (q) |
| **AppleCS42L67Audio** (codec) | close — 658 rewrites | ~9 undecided vcalls (slots 0x5a0–0x898, "candidate maps inconsistent") + 3 conditional + 9 `unknown`; likely 1–2 FIELD_SEEDS on the audio sub-object (same shape as the ADBE0 IOAVVideoInterface fix) |
| **wlan** (BCMWLAN HSIC stack) | moderate | HSICShim: ~12 vcalls needing `IOUSBHostPipe`/`IOUSBHostIOSource` typing (USB-host slot shifts in iOS 13); HSICDevice: 2 vcalls at slot 0x5e0 whose candidate classes lack the slot |
| **com.apple.AGXG3** (GPU) | far — 4865 rewrites, **502 guessed**, 34 LOAD_SEEDS failures, 447 field + 17 type-contradiction ledger items | the heavy per-site base-pointer data-flow RE (AGXAccelerator/channel/event-machine field typing); as long documented, the deepest remaining tail |

Headline: **VXE380 ports completely clean** — it can be moved out of `_PERIPH_DEFER` and shipped in the
kernelcache whenever wanted (it only changes the known-good md5; the build stays valid). Baseband and ADBE0
are each one small cross-kernel-address pass from done; audio is a short receiver-seed pass; Wi-Fi is a
medium USB-pipe-typing pass; the GPU is the real mountain. The shipping config is still the minimal headless
set (byte-identical known-good kernelcache); none of this changed what runs on the device.

---

## Update (s) 2026-12-28 — audio (CS42L67) receiver-typing: 5 of ~9 ambiguous vcalls resolved

Safe, analysis-based progress on `AppleCS42L67Audio` (no cross-kernel address guessing). The driver keeps
two private helper objects — the "Mikey" jack/accessory-detection bus — in fields `[this+0x238]` and
`[this+0x250]`. Identified their classes from the vtables the driver writes into them
(`str x8,[x0]` with x8 = vtable+0x10): `0x7570338` → **AppleCS42L67MikeyBus**, `0x756f9f8` →
**AppleCS42L67Mikey**. Adding

    FIELD_SEEDS: ("AppleCS42L67Audio", 0x238): "AppleCS42L67MikeyBus"
                 ("AppleCS42L67Audio", 0x250): "AppleCS42L67Mikey"

resolves 5 of the ~9 undecided vcalls plus one conditional. **5 remain**, all on AppleEmbeddedAudio-family
objects reached indirectly (so they need RET_SEEDS / RECEIVER_SEEDS, not a field prior):
- `0x86362f4`, `0x863ecf0` (slot 0x5d8) — receiver = return of AppleEmbeddedAudio fn `0x7f088d4` (a key
  lookup + tail-call; its key is a chained pointer at `[0x74603e8]`).
- `0x863d9c4` (slot 0x5a0) — receiver reached via the global at `[0x7466140]`.
- `0x8635864` (slot 0x9e8) — conditional "if receiver is AppleEmbeddedAudio it's wrong" (x22).
- `0x863df54` (slot 0x208) — conditional "if receiver is IOHIDElementPrivate it's wrong" (x21).

Next pass: identify what `0x7f088d4` returns and the `[0x7466140]` global's class, then seed those four.
The work-in-progress is recorded in `refract-overlay/wip/native13_n53.audio-wip.py`. Shipping config still
green/minimal; nothing on the device changed.

Caveat found while seeding: those 4 receivers are reached through a **bss / runtime-initialized** lookup
(the key at `[0x74603e8]` points into zero-fill `__DATA`, so it has no static value), so they can't be
typed by reading the key statically — they need either a `RET_SEEDS` on `0x7f088d4` (once its return class
is known from AppleEmbeddedAudio's own structure) or on-device observation.

---

## Update (t) 2026-12-28 — Wi-Fi reassessed: HSIC shim is tractable, but Core is a big seed-port

Probing the full `wlan` family (CoreLegacy + HSIC + HSICShim + HSICDevice) corrected the earlier
"moderate" rating. The HSIC bus/shim/device parts are small and mostly type with verbatim, device-
independent FIELD_SEEDS — e.g. `("AppleBCMWLANBusInterfaceHSICShim", 0xd0/0xd8/0xe0): "IOUSBHostPipe"`
carries over from J72 unchanged, and J72's two HSICShim `IOUSBHostPipe` SITE_SEEDS translate to the iphone6
shim at **+0x5968** (`0x80a9b6c/0x80a9b80` → `0x80af4d4/0x80af4e8`, two of the exact failing sites). The
remaining HSICShim sites are the "if receiver is IOUSBHostPipe/IOUSBHostIOSource it's wrong" conditionals,
and HSICDevice has 2 vcalls at slot 0x5e0 whose candidates lack the slot — all the same shape J72 already
solved.

**The real wall is `AppleBCMWLANCoreLegacy`:** with the family enabled it shows **119 undecided vcalls +
72 field items**. J72 resolves these with a large RECEIVER_SEEDS / SITE_SEEDS / FIELD_SEEDS set for the
BCMWLAN stack; n53 zeroed all of it. The fix is the same proven method as ADBE0 — translate J72's whole
BCMWLAN seed set by the per-kext slide — but it is big and needs care:
- CoreLegacy slide ipad4→iphone6 = **+0x5968**; sizes are identical (no net drift), but there is a genuine
  **125-instruction divergent block** at `~0x8050444` (and smaller ones) where n53's Core differs from
  ipad4's (different Wi-Fi-firmware revision / the n53 CODE_EDITS region). So each translated seed must be
  verified to land on the same instruction (word-match at the slide); seeds inside a divergent block need
  separate handling. HSICDevice uses a different slide (−0x23260).
- The volume (≈30+ address-keyed seeds to translate+verify, plus whatever of the 119 are n53-specific) makes
  this a focused multi-pass job with real crash risk if a seed lands wrong — on the order of the ADBE0
  effort or larger.

So the realistic remaining ladder, easiest → hardest: **VXE380 (done)** → audio's last 4 (need a return-type
or device obs) → **Wi-Fi HSIC shim** (small, J72-verbatim) → **ADBE0 / baseband** cross-kernel address maps
(few but risky) → **Wi-Fi Core** (big seed-port) → **AGX GPU** (biggest, 502 guessed). Shipping config
unchanged; nothing on the device changed.

---

## Update (u) 2026-12-28 — Wi-Fi seed-port DONE (ledger clean); the real wall is the same as ADBE0

Ported J72's **entire** BCMWLAN seed set to n53 and the wlan family now rewrites with a **fully clean
ledger (0 undecided, down from 119)**. Method, same as ADBE0 but at scale: the A7 wlan kexts are the same
code in both 16H88 donors, at a constant per-kext slide (CoreLegacy / HSIC / HSICShim / IO80211Family
**+0x5968**, HSICDevice **−0x23260**), so every one of J72's address-keyed seeds translates by the slide —
and **all 124 verified byte-identical** (0 mismatches): 13 RECEIVER_SEEDS, 67 SITE_SEEDS, 1 CALL_SEEDS,
8 LOAD_SEEDS, 3 MANUAL `load:`, **35 SETTLED_CALLS** (these were the key — the 7 "USB pipe" vcalls the
engine couldn't place are actually `IOCommandGate::commandSleep/commandWakeup`), plus 6 verbatim
(class,offset) FIELD_SEEDS and **one new** n53 field seed found by hand:
`("AppleBCMWLANCore", 0xa78) → AppleBCMWLANIO80211APSTAInterface` (the object in Core+0xa78 whose 0x2ac/0x2a8
flags word two leaf functions read/write). The full verified port is saved at
`refract-overlay/wip/native13_n53.wlan-wip.py`; the generator is in the session scratchpad.

Then it stops exactly where ADBE0 does — the **cross-kernel correspondence** phase: **19 old-kernel (iphone6
12) addresses have no 12→13 mapping** into the j96-13 base. 15 are in IO80211Family (several are tiny
`ldr x0,[x0,#0x160]; ret` thunks), 4 are kernel text. The matcher's own verdict: only **3** have a unique
code-sig match (`0x7ae4364→0x74ee10c`, `0x7fc1eb8→0x7500510`, `0x7fcc1ec→0x717886c`, all "short signature:
verify" — low exact-word overlap, plausibly right but not certain); the other **16** are ambiguous
(2–171 identical masked candidates) or xref-not-unique. A wrong address is a device data-abort, so wlan is
**not shipped** and the 19 are left unmapped — the same risky blocker as ADBE0's 3 IOMFG maps.

**Strategic takeaway:** the per-driver "receiver RE" that looked huge is mostly a *mechanical* J72-seed
translation (the A7 kexts are byte-identical between the two 16H88 donors at a per-kext slide), which is safe
and verifiable. The one blocker that recurs on **every** non-trivial driver is the 12→13 cross-kernel
address correspondence for restructured/boilerplate helper functions — and that is the thing best resolved
with a booting kernelcache + serial observation, not by guessing. So the sensible order is: finish the
mechanical seed-ports (GPU/AGX next — expect it to go ledger-clean the same way), ship VXE380 and validate a
boot, then resolve the cross-kernel maps per-driver against a live device. Shipping config still green;
nothing on the device changed.

---

## Update (v) 2026-12-28 — GPU (AGXG3) seed-port done; it is the one that the A8 base fights

Applied the same mechanical method to the GPU stack (AGXG3 / AGXFirmwareKextG3 / IOAcceleratorFamily, plus
the base-shared IOAcceleratorFamily2 for its EXT_RET sites). Per-kext slides: AGXG3 −0x5668,
IOAcceleratorFamily −0x6320, AGXFirmwareKextG3 −0x6e30, IOAcceleratorFamily2 −0x5668. Translated and verified
byte-identical: **20 RECEIVER_SEEDS, 14 SITE_SEEDS, 1 CALL, 11 LOAD, 4 EXT_RET, 70 SETTLED_CALLS, 3 MANUAL**;
verbatim class-keyed: **32 FIELD_SEEDS, 4 SETTLED_FIELDS, 7 SLOT_RET**. One SLOT_RET
(`AGXAccelerator 0x968 → plain@0x7592c38`) and its SETTLED_PLAIN were dropped: `0x7592c38` is a *kernel*
vtable, not a kext address, so it has no constant-slide translation.

This collapses AGXG3 from **~502 guessed vcalls to a small residual**, but — unlike wlan — it does **not**
reach a clean ledger. It stops earlier, in the rewrite phase, with a hard **encoding failure**:
`com.apple.AGXG3 0x8769338 "new offset 0x20098 can't be encoded"`, and the ledger (once reached) still has
~14 undecided + 10 type contradictions. Root cause is the base: **j96-13 is an A8 kernel (AGXG4P)**, so the
A7 AGXG3 classes have no twin there and their 12→13 field maps are inferred differently than under j72-13.
The failing site is a hardware-register dump — `ldp x8,x0,[x19,#0x10]; mov w9,#0x20000; ldr w20,[x8,x9]`
reading MMIO at fixed offsets (0, 8, 0x10, 0x1000, 0x20000) off the register base `x8=[x19+0x10]`. The engine
mistypes `x8` as an AGX class and applies a spurious **+0x98** field-shift, which corrupts the small offsets
and makes `mov #0x20098` unencodable. J72 avoids this purely by inference; on the A8 base it needs `x8`
pinned as a non-remapping register pointer — per-site work, and there are more like it (the 10 type
contradictions). So the GPU is the mountain exactly as expected: the mechanical seed-port is **done and
preserved** (`refract-overlay/wip/native13_n53.gpu-wip.py`), but it needs a further base-specific per-site
pass before it builds. Shipping config still green; nothing on the device changed.

### Where every driver stands now
| driver | ledger | remaining blocker | risk of remaining work |
|---|---|---|---|
| VXE380 (video) | clean | none — builds complete | none (ship when ready) |
| Wi-Fi (BCMWLAN) | **clean** | 19 cross-kernel address maps | high (data-abort if guessed) |
| ADBE0 (display) | clean | 3 cross-kernel IOMFG maps | high |
| baseband (N51) | clean | 2 cross-kernel maps | high |
| audio (CS42L67) | ~clean | 4 receivers from a bss/runtime lookup | needs device/return-type |
| GPU (AGXG3) | **not clean** | 1 encoding fail + ~14 undecided + 10 type-contradictions (A8-base field maps) + then cross-kernel maps | medium (per-site typing) then high |

Common thread: the safe, mechanical seed-translation is now **done for every driver**. What's left is (a) a
GPU-only base-specific typing pass, and (b) the 12→13 cross-kernel address maps that are shared across
ADBE0 / Wi-Fi / baseband and are the right thing to resolve against a booting device with serial, not by
guessing. VXE380 is the only driver that is simply ready.

---

## Update (w) 2026-12-28 — VXE380 shipped: new shipping kernelcache is 11 kexts

Enabled **AppleVXE380** (H.264 encoder) in the shipping config — removed it from `_PERIPH_DEFER` (audio
`AppleCS42L67Audio` stays deferred). Full rebuild is **clean**: `verify_problems: []`, `guessed_slots: {}`,
`skipped: {}`, **11 synthesized kexts** (was 10). The shipping kernelcache identity is now:

- **`kernelcache.a7_kexts.raw` = 36,438,016 bytes, md5 `ebc04bffe9a9bcf068a07407ae81f857`**

This supersedes the previous headless 10-kext baseline (35,995,648 bytes, md5
`e717165f1dbcca5b6d8b098b9734017c`) as the current known-good build. The change is reversible (put VXE380
back in `_PERIPH_DEFER`) and does **not** touch iOS 12 — it only alters the iOS 13 kernelcache, which has not
been booted yet. Overlay and clone configs are in sync; RELEASE_NOTES bumped to 0.0.8. Still headless:
display/GPU/Wi-Fi/touch/audio remain deferred, first boot still validated over serial.

---

## Update (x) 2026-12-28 — GPU typing pass: ledger is clean, but finishing it needs engine patches

Did the GPU per-site pass. With the full AGX seed-port the AGXG3 **rewrite ledger is clean** — 5710
rewrites, 113 guessed, **0 undecided, 0 open type-contradictions**. The build still doesn't finish: the GPU
hits a *sequence* of blockers that all trace to the base being an **A8 kernel (AGXG4P)** with no twin for the
A7 AGXG3 classes.

**Blocker 1 — root-caused and fixed (in a test).** `AGXG3 0x8769338: "new offset 0x20098 can't be
encoded"`. The site is a hardware-register dump — `ldp x8,x0,[x19,#0x10]; mov w9,#0x20000; ldr w20,[x8,x9]`
— reading MMIO at a fixed **0x20000** (128 KB) aperture off `x8`. `x8` is correctly typed **AGXAccelerator**,
whose real `size12` is only **0x1b40**, so 0x20000 is far beyond the object and must not be field-shifted.
But `layouts.table()` always ends the layout with an interval `(size12, INF, size13−size12)` — here the
IOGraphicsAccelerator2 base's **+0x98** growth extended to **infinity** — so every offset past the class's
last field (only `0x1fff8` and `0x20000`, one aperture) gets a bogus +0x98, and `mov #0x20098` won't encode.
**Confirmed fix:** in `rewrite.region()`, return no-shift when `off >= reg.info12[cls]["size"]`; with that
~2-line change AGXG3 reaches **0 failures**. This is an **engine** change (`rewrite.py`), not something PORT
config can express.

**Blocker 2 — found behind blocker 1.** `AGXG3 0x717acf0 不是虚成员函数指针项`: the AGXDevice PTMF
(pointer-to-member-function) table. Root cause was NOT a missing engine feature — green had **inherited
J72's untranslated ipad4 address** for it in `METHOD_TABLES`/`DATA_EDITS` (latent, never exercised while GPU
was deferred). The iphone6-12 table sits at **+0x560** (same fn signature 0x5e8/0x5f0/0x5f8/0x608/0x600); the
DATA_EDITS count word tracks it. Fixed in config — no engine change.

**Decision taken: patch the engine.** The region-tail cap is a genuine engine bug fix, so the overlay now
**carries engine patches** (new `refract-overlay/engine-patches/apply_engine_patches.py`, wired into
`n53kit.sh` option 2 and `apply-overlay.sh`; idempotent; verified to reproduce the exact patched `rewrite.py`
from a pristine checkout and to leave the 11-kext shipping kernelcache **byte-identical**, md5 still
`ebc04bffe9a9bcf068a07407ae81f857`). After that plus the config fixes below, **AGXG3's rewrite ledger is
fully clean** — 5701 rewrites, 0 undecided, 0 open type items — and every GPU-specific blocker is resolved:
METHOD_TABLES/DATA_EDITS (+0x560), SETTLED_PLAIN + SLOT_RET plain@ for the two private-class vtables
(−0x59b8: 0x7592c38→0x758d280, 0x758ee68→0x75894b0, fn pointers sliding by the code delta −0x5668), and two
FIELD_SEEDS (`('plain@0x758d280', 24)→AGXAccelerator` confirmed by disasm, `('AGXAcceleratorG3_B0',
0x1258)→AGXShared`). All recorded in `refract-overlay/wip/native13_n53.gpu-wip.py` (generator: scratchpad
`gen_gpu.py`).

**What is left — device-gated.** The GPU build now stops only at **10 cross-kernel 12→13 references** from
AGXG3 code into functions the A8 j96-13 base has no byte-compatible twin for (kernel proper + the A7
IOAcceleratorFamily2). The iphone6-12 kernelcache carries **no symbol table**, and a masked 20-word
code-signature search finds **0 unique matches** in j96-13 — exactly the same wall as Wi-Fi's 19 and ADBE0's
3. These need loose xref/vtable-slot matching against the base's A8 IOAcceleratorFamily2 plus on-device
serial verification:
```
0xfffffff0075e47fc  0xfffffff0075e9c5c  0xfffffff007c243e0   (kernel proper)
0xfffffff0087207c4  0xfffffff008720934  0xfffffff008720b88   (IOAccel2-A7 helpers)
0xfffffff008720b94  0xfffffff0087243ac  0xfffffff008731d34  0xfffffff008736ed8
```
So the GPU is reduced from "the mountain" to a clean ledger + 10 precisely identified device-gated
references. The shipping kernelcache is unchanged (VXE380 + the 10 headless kexts); GPU stays deferred until
those 10 maps are resolved against a booting device.

---

## Update (y) 2026-12-28 — audio (CS42L67) chased to ground: device-gated; all drivers now at the same wall

Took the last driver still above a clean ledger — the codec `AppleCS42L67Audio` — and chased its 5
remaining undecided vcalls to ground. All 5 turn out to be **receiver-typing of objects created at
runtime**, so their class is not in the file image and cannot be typed statically without guessing (a wrong
type is a data-abort):

- slot 0x5d8 (`0x86362f4`, `0x863ecf0`) — receiver is the return of the AppleEmbeddedAudio registry lookup
  `0x7f088d4`, keyed by the bss chained pointer `[0x74603e8]`; the class depends on what was registered at
  boot (candidate shifts differ, `[188,191]`).
- slot 0x5a0 (`0x863d9c4`) — receiver = `(global [0x7466140])->slot0x60()`; the global holds a **bss**
  singleton at `0x88e2fd8` (not file-backed).
- slot 0x208 (`0x863df54`, conditional vs IOHIDElementPrivate) — receiver = `(global [0x73e1ea8])->slot0x60()`;
  the global holds a **bss** singleton at `0x88dd098`.
- slot 0x9e8 (`0x8635864`, conditional vs AppleEmbeddedAudio) — the enclosing function is a bss-global-driven
  C helper (`0x890e1a0`/`0x88df9a0`); its receiver is a runtime object, not a static `this`.

No code stores a static `new <Class>` into those globals (scanned `__TEXT_EXEC` for the writers), so the
singleton classes are only knowable from a booting device. Audio also has **no J72 twin** (iPad Air used
MAX98711, the 5s uses CS42L67), so there is no mechanical seed-port shortcut as there was for Wi-Fi/GPU.
Recorded in `refract-overlay/wip/native13_n53.audio-wip.py`.

**Project-wide takeaway.** Every transplanted driver has now reached its *static* limit:

| Driver | Static state | What unlocks it |
|--------|--------------|-----------------|
| VXE380 (video) | **shipped**, clean | — |
| GPU (AGXG3) | ledger clean | 10 cross-kernel 12→13 maps (on device) |
| Wi-Fi (BCMWLAN) | ledger clean | 19 cross-kernel maps (on device) |
| ADBE0 (display) | ledger clean | 3 cross-kernel IOMFG maps (on device) |
| baseband (N51) | ledger clean | 2 cross-kernel maps (on device) |
| audio (CS42L67) | ledger clean but for 5 vcalls | 5 runtime-receiver types (on device) |

There is no more purely-static driver work that can be done safely: each driver is blocked only on a small,
precisely identified set of items that need a booting device with serial to resolve (reading the live
object/function addresses, rather than guessing them). The shipping kernelcache is unchanged (VXE380 + the
10 headless kexts); the productive next step for all of these is on-device serial validation.
