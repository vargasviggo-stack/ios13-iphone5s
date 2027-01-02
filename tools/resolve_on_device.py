#!/usr/bin/env python3
# resolve_on_device.py — turn a first-boot serial log (+ an LLDB/KDP session over
# the same cable) into the refract seeds that activate the device-gated drivers.
#
# WHY THIS EXISTS
# ---------------
# The n53 port builds a byte-clean kernelcache, but a handful of cross-kernel
# references cannot be resolved from the files alone:
#   * restructured code     — a function that exists in the running iOS 13 base
#                             but was recompiled, so no byte-signature matches
#                             the iPhone6,1 12.5.8 donor (static search = 0 hits);
#   * runtime (bss) values  — a __DATA/__common global that is zero in the file
#                             and only holds a real pointer once the subsystem
#                             initialises on the device;
#   * runtime receivers     — an object whose concrete class is only known after
#                             it is constructed at runtime (audio singletons).
# All three need the LIVE kernel. This tool does the bookkeeping around that:
# it reads the KASLR slide and any panic backtrace out of the serial log, turns a
# live iOS 13 address into the *static* iOS 13 address refract stores, and prints
# the exact config line to paste into native13_n53.py. It touches no device and
# performs no DRM/lock bypass — it only re-expresses addresses you read yourself.
#
# HOW YOU GET THE LIVE ADDRESSES
# ------------------------------
# 1. Boot headless with KDP on the serial cable. n53kit's serial boot-args already
#    carry `-v serial=3`; add `debug=0x2148 kdp_match_name=serial` for a KDP stub
#    (menu 6 lets you pass extra boot-args). On a panic the kernel drops into KDP.
# 2. From your Mac:  lldb  →  (lldb) kdp-remote /dev/cu.usbserial-XXXX
#    Now `image lookup`, `x/`, and `register read pc lr` read the live kernel.
#    `resolve_on_device.py lldb --slide 0x...` prints a ready LLDB command script
#    for every pending address.
# 3. Feed what you read back here with `seed` to get the config lines.
#
# No third-party Python deps. Python 3.6+.

import argparse, re, sys

# Static iOS 13 (j96/17H35) kernel __TEXT base, from the build. live13 - slide
# lands here; static13 = live13 - slide is what refract's resolver map stores.
STATIC_TEXT_BASE = 0xfffffff007004000

# ----------------------------------------------------------------------------
# The pending cross-kernel references, grouped by driver. Each is an OLD-kernel
# (iPhone6,1 12.5.8 donor) address that the transplanted kext refers to and that
# has no static counterpart in the iOS 13 base. `kind` says how to resolve it:
#   map      -> restructured code; map OLD -> live iOS 13 PC/LR, store static13.
#   data     -> bss global; read the live 8-byte value once initialised.
#   receiver -> runtime object; read the live object's vtable -> class name.
# Lists verified against the build; Wi-Fi's set is dumped on demand (see `status`).
PENDING = {
    "baseband (AppleBasebandN51)": [
        (0xfffffff007d5eef0, "map",  "code, no static twin"),
        (0xfffffff0088d9b00, "data", "__DATA/__common bss; obj 0x87f3560+0x118"),
    ],
    "display back-end (ADBE0 / IOMFG)": [
        (0xfffffff0081dcc58, "map", "restructured IOMFG fn"),
        (0xfffffff0081dccb4, "map", "restructured IOMFG fn"),
        (0xfffffff0081dce88, "map", "restructured IOMFG fn"),
    ],
    "GPU (AGXG3 / IOAccel2)": [
        (0xfffffff0075e47fc, "map", "kernel ref from AGXG3"),
        (0xfffffff0075e9c5c, "map", "kernel ref from AGXG3"),
        (0xfffffff007c243e0, "map", "kernel ref from AGXG3"),
        (0xfffffff0087207c4, "map", "IOAccel2-A7"),
        (0xfffffff008720934, "map", "IOAccel2-A7"),
        (0xfffffff008720b88, "map", "IOAccel2-A7"),
        (0xfffffff008720b94, "map", "IOAccel2-A7"),
        (0xfffffff0087243ac, "map", "IOAccel2-A7"),
        (0xfffffff008731d34, "map", "IOAccel2-A7"),
        (0xfffffff008736ed8, "map", "IOAccel2-A7"),
    ],
    "audio (AppleCS42L67Audio)": [
        (0xfffffff0074603e8, "receiver", "bss key -> lookup 0x7f088d4 -> slot 0x5d8"),
        (0xfffffff0088e2fd8, "receiver", "bss from global 0x7466140 -> slot 0x5a0"),
        (0xfffffff0088dd098, "receiver", "bss from global 0x73e1ea8 -> slot 0x208"),
    ],
    "Wi-Fi (BCMWLAN)": [
        # 19 refs; dump them with the wlan probe on the build box, then add here:
        #   REFRACT_PORT=<wlan probe> python3 -m patches.lib.epitaxy.classes.family_port ...
        # and copy the "×N 于 ['...']" addresses the Unresolved error prints.
    ],
}

HEX = lambda v: "0x%016x" % v
KBASE = 0xfffffff000000000


def _norm(a):
    """Accept a kernel address given either full (0xfffffff0071...) or as its low
    32 bits (0x71...), and return the full 64-bit form refract's maps use."""
    v = int(a, 16) if isinstance(a, str) else a
    return v if v >= KBASE else (v | KBASE)


def _slide_from(live, static=STATIC_TEXT_BASE):
    return live - static


def cmd_parse(args):
    """Extract the KASLR slide and any panic backtrace from a serial log."""
    text = open(args.log, "r", errors="replace").read()
    slide = None
    # Kernels print the slide in a few shapes depending on build/verbosity.
    for pat in (r"[Kk]ernel\s+slide:\s*(0x[0-9a-fA-F]+)",
                r"KASLR\s+slide:\s*(0x[0-9a-fA-F]+)",
                r"slide:\s*(0x[0-9a-fA-F]+)"):
        m = re.search(pat, text)
        if m:
            slide = int(m.group(1), 16); break
    tb = re.search(r"[Kk]ernel\s+text\s+base:\s*(0x[0-9a-fA-F]+)", text)
    if slide is None and tb:
        slide = _slide_from(int(tb.group(1), 16))

    print("=== serial log: %s ===" % args.log)
    print("KASLR slide     : %s" % (HEX(slide) if slide is not None else
                                     "NOT FOUND (pass --slide, or read 'kdp-remote' + 'image dump sections')"))
    if slide is not None:
        print("static text base: %s  (live - slide)" % HEX(STATIC_TEXT_BASE))

    # Panic line + backtrace addresses (the live PC/LR chain names the fn the
    # transplanted kext tried to reach — that is the live iOS 13 address to map).
    pm = re.search(r"panic\(.*?\):.*", text)
    if pm:
        print("\npanic: %s" % pm.group(0).strip()[:200])
    bt = re.findall(r"(?:lr|pc|ra)[ =:]+\s*(0xfffffff[0-9a-fA-F]{9,})", text)
    bt += re.findall(r"^\s*0x[0-9a-fA-F]+:\s*(0xfffffff[0-9a-fA-F]{9,})", text, re.M)
    seen, live = set(), []
    for a in bt:
        v = int(a, 16)
        if v not in seen:
            seen.add(v); live.append(v)
    if live:
        print("\nbacktrace / live addresses (live -> static13 when slide known):")
        for v in live[:40]:
            s = (" -> %s" % HEX(v - slide)) if slide is not None else ""
            print("  %s%s" % (HEX(v), s))
    else:
        print("\nno backtrace addresses matched — paste the panic block and re-run,"
              " or read pc/lr in LLDB: (lldb) register read pc lr")
    if slide is not None:
        print("\nnext: for each faulting fn, run:  resolve_on_device.py seed "
              "--old <OLD12> --live <LIVE13> --slide %s" % HEX(slide))


def cmd_seed(args):
    """Emit the refract config line for one resolved reference."""
    old = _norm(args.old)
    kind = args.kind
    if kind == "map":
        if args.live is None or args.slide is None:
            sys.exit("map needs --live (from backtrace/LLDB) and --slide")
        live = _norm(args.live); slide = int(args.slide, 16)
        static13 = live - slide
        if not (STATIC_TEXT_BASE <= static13 < STATIC_TEXT_BASE + 0x4000000):
            print("# WARNING: %s is outside the expected 13 __TEXT_EXEC window —"
                  " re-check the slide." % HEX(static13), file=sys.stderr)
        print("# add to MANUAL in native13_n53.py (old donor addr -> static iOS 13 addr):")
        print("    %s: %s,  # %s" % (HEX(old), HEX(static13), args.note or "resolved on-device"))
    elif kind == "data":
        if args.value is None:
            sys.exit("data needs --value (the 8 bytes read live at this bss global)")
        print("# add to DATA_EDITS in native13_n53.py (the value the global holds once live):")
        print("    %s: (0x0, %s),  # %s" % (HEX(old), args.value, args.note or "live bss value"))
    elif kind == "receiver":
        if not args.cls:
            sys.exit("receiver needs --cls (the live object's class, from LLDB vtable lookup)")
        print("# add to RECEIVER_SEEDS / FIELD_SEEDS in native13_n53.py:")
        print("    %s: %r,  # %s" % (HEX(old), args.cls, args.note or "runtime receiver class"))


def cmd_lldb(args):
    """Print an LLDB command script that reads every pending address live."""
    if args.slide is None:
        sys.exit("lldb needs --slide (run `parse` on the serial log first)")
    slide = int(args.slide, 16)
    print("# LLDB/KDP script — attach first:  (lldb) kdp-remote /dev/cu.usbserial-XXXX")
    print("# then:  (lldb) command source <this file>")
    for drv, items in PENDING.items():
        if not items:
            continue
        print("\n# --- %s ---" % drv)
        for old, kind, note in items:
            live = old  # not directly mappable; we read around the LIVE analogue
            if kind == "data":
                print("script print('bss %s  %s')" % (HEX(old), note))
                print("x/1gx %s" % HEX(old + slide))          # read the live value
            elif kind == "receiver":
                print("script print('receiver %s  %s')" % (HEX(old), note))
                print("x/1gx %s" % HEX(old + slide))          # live object ptr
                print("# then: image lookup -a <vtable ptr at +0x0> to name the class")
            else:  # map
                print("image lookup -a %s   # %s" % (HEX(old + slide), note))


def cmd_status(args):
    total = sum(len(v) for v in PENDING.values())
    print("pending device-gated references: %d listed\n" % total)
    for drv, items in PENDING.items():
        print("%-34s %d" % (drv, len(items)))
        for old, kind, note in items:
            print("    %s  [%-8s] %s" % (HEX(old), kind, note))
        if not items:
            print("    (none listed — dump with the driver's probe, see file header)")
    print("\nkinds:  map=restructured code (backtrace/LLDB)   "
          "data=live bss value   receiver=live object class")


def main():
    ap = argparse.ArgumentParser(description="n53 resolver-on-device: serial log + LLDB -> refract seeds")
    sub = ap.add_subparsers(dest="cmd")

    p = sub.add_parser("parse", help="extract slide + panic backtrace from a serial log")
    p.add_argument("log"); p.add_argument("--slide")
    p.set_defaults(func=cmd_parse)

    p = sub.add_parser("seed", help="emit a refract config line for one resolved ref")
    p.add_argument("--old", required=True, help="OLD-kernel (12.5.8 donor) address")
    p.add_argument("--kind", choices=("map", "data", "receiver"), default="map")
    p.add_argument("--live", help="live iOS 13 address (map)")
    p.add_argument("--slide", help="KASLR slide (map)")
    p.add_argument("--value", help="8-byte value read live (data)")
    p.add_argument("--cls", help="live object's class name (receiver)")
    p.add_argument("--note", help="comment for the config line")
    p.set_defaults(func=cmd_seed)

    p = sub.add_parser("lldb", help="print an LLDB/KDP command script for all pending refs")
    p.add_argument("--slide", required=True)
    p.set_defaults(func=cmd_lldb)

    p = sub.add_parser("status", help="list the pending device-gated references")
    p.set_defaults(func=cmd_status)

    args = ap.parse_args()
    if not getattr(args, "func", None):
        ap.print_help(); sys.exit(2)
    args.func(args)


if __name__ == "__main__":
    main()
