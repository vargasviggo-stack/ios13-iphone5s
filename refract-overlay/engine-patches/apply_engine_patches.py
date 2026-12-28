#!/usr/bin/env python3
"""Apply the n53 engine patches to a refract checkout, idempotently.

The n53 overlay is almost entirely configuration (devices/ports/carry files that
refract loads as data). These are the few places where the *engine* itself needs a
small, device-independent fix for the A7-on-A8-base GPU port to proceed. Each patch
below is a minimal change, is skipped if already present, and is a no-op on the kexts
that ship today (verified: the 11-kext shipping kernelcache is byte-identical before
and after — same md5). See KERNEL-PORT.md "Update (x)".

Usage:  python3 apply_engine_patches.py /path/to/refract
"""
import sys
from pathlib import Path


def patch_region_size_cap(refract: Path):
    """rewrite.py: do not field-shift accesses past a class's real instance size.

    layouts.table() ends every class layout with an open (size12, INF) interval that
    carries the class's own growth to infinity. For an A7-only class with no twin in
    the A8 base (e.g. AGXAccelerator on the j96-13 base) that tail wrongly covers
    hardware-register/MMIO offsets far beyond the object (e.g. a 0x20000 aperture),
    producing a bogus +delta that both corrupts the access and can make the resulting
    immediate unencodable. Past the class's declared instance size there are no
    fields, so such an access must not be shifted.
    """
    p = refract / "patches/lib/epitaxy/classes/rewrite.py"
    src = p.read_text()
    marker = "# n53: layout tables end with an open (size12, INF) tail"
    if marker in src:
        return "present"
    anchor = (
        "    def region(cls, off, width):\n"
        "        table, via = lay(cls)\n"
        "        delta, conf = _region(table, off, width)\n"
    )
    if anchor not in src:
        raise SystemExit(
            "apply_engine_patches: could not find region() anchor in rewrite.py "
            "(refract engine changed; update this patcher)"
        )
    inject = (
        "        if isinstance(delta, int) and delta != 0:\n"
        "            " + marker + " carrying the class's\n"
        "            # own growth. For an A7-only class with no twin in the A8 base (e.g.\n"
        "            # AGXAccelerator on j96-13) that tail wrongly covers MMIO/register offsets far\n"
        "            # beyond the object. Past the class's real instance size there are no declared\n"
        "            # fields, so such an access must not be field-shifted.\n"
        "            _size = (reg.info12.get(cls) or {}).get(\"size\")\n"
        "            if _size and off >= _size:\n"
        "                return 0, L\n"
    )
    p.write_text(src.replace(anchor, anchor + inject, 1))
    return "applied"


PATCHES = [patch_region_size_cap]


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: python3 apply_engine_patches.py /path/to/refract")
    refract = Path(sys.argv[1])
    if not (refract / "patches/lib/epitaxy/classes/rewrite.py").exists():
        raise SystemExit(f"apply_engine_patches: not a refract checkout: {refract}")
    done = []
    for fn in PATCHES:
        done.append(f"{fn.__name__}: {fn(refract)}")
    print("engine patches: " + "; ".join(done))


if __name__ == "__main__":
    main()
