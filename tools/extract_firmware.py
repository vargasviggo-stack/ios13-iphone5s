#!/usr/bin/env python3
"""
extract_firmware.py — pull the small boot-set firmware components the n53 port
needs, straight from Apple's *public* IPSWs, without the multi-GB full download.

It fetches only the needed ZIP entries over HTTP range requests, strips the IM4P
wrapper, and converts the device trees to refract's .jsonc with devicetree-parse
(built on demand, macOS or Linux). Outputs land in refract's firmware cache so a
build picks them up with no download:

    ipsw/cache/derived/firmware/n53-16H88/DeviceTree.jsonc   (iPhone6,2 / N53AP)
    ipsw/cache/derived/firmware/j97-17H35/DeviceTree.jsonc   (iPad5,2 / J97AP, 13.x template)
    ipsw/cache/derived/firmware/j96-17H35/StaticTrustCache   (IM4P, as refract stores it)

Nothing device-specific is fetched or written: device trees carry only syscfg
references and zeros for identity fields, and the trust cache is the model's
static cache. No Apple firmware is committed to the repo; this regenerates it.

Usage:
    python3 tools/extract_firmware.py --refract /path/to/refract
Requires: python3, curl, and a C compiler (clang, or `make`+Xcode on macOS).
"""
import argparse, os, shutil, struct, subprocess, sys, zlib
from pathlib import Path

DEVICETREE_PARSE_REPO = "https://github.com/khanhduytran0/devicetree-parse.git"

# component -> (ipsw source-filename key, entry name within the IPSW, cache path)
N53_IPSW = "iPhone_4.0_64bit_12.5.8_16H88_Restore.ipsw"
J96_IPSW = "iPad_64bit_TouchID_13.7_17H35_Restore.ipsw"
PLAN = [
    ("devicetree", N53_IPSW, "Firmware/all_flash/DeviceTree.n53ap.im4p", "n53-16H88/DeviceTree.jsonc"),
    ("devicetree", J96_IPSW, "Firmware/all_flash/DeviceTree.j97ap.im4p", "j97-17H35/DeviceTree.jsonc"),
    ("raw",        J96_IPSW, "Firmware/038-68261-036.dmg.trustcache",    "j96-17H35/StaticTrustCache"),
]

BLOCKS_SHIM = br"""
/* Behaviour-neutral BlocksRuntime shim: devicetree-parse's stack blocks are
   invoked synchronously and never Block_copy'd, so these are never called. */
void _Block_object_assign(void *d, const void *s, const int f){(void)d;(void)s;(void)f;}
void _Block_object_dispose(const void *o, const int f){(void)o;(void)f;}
void *_NSConcreteStackBlock[32];
void *_NSConcreteGlobalBlock[32];
"""


def curl_range(url, start, end):
    r = subprocess.run(["curl", "-fsS", "-r", f"{start}-{end}", url],
                       capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(f"curl range {start}-{end} failed: {r.stderr.decode()[:200]}")
    return r.stdout


def content_length(url):
    r = subprocess.run(["curl", "-fsSI", url], capture_output=True, text=True)
    for line in r.stdout.splitlines():
        if line.lower().startswith("content-length:"):
            return int(line.split(":", 1)[1].strip())
    raise RuntimeError("no Content-Length (is the URL reachable?)")


def zip_entries(url, size):
    """Return {name: (local_header_off, comp_size, uncomp_size, method)} via range reads."""
    tail = curl_range(url, max(0, size - 131072), size - 1)
    i = tail.rfind(b"PK\x05\x06")
    if i < 0:
        raise RuntimeError("no End-Of-Central-Directory found")
    _, _, _, _, cnt, cdsize, cdoff, _ = struct.unpack("<IHHHHIIH", tail[i:i + 22])
    if cdoff == 0xFFFFFFFF or cnt == 0xFFFF:               # ZIP64
        j = tail.rfind(b"PK\x06\x07")
        _, _, z64off, _ = struct.unpack("<IIQI", tail[j:j + 20])
        z64 = curl_range(url, z64off, z64off + 56 - 1)
        (_, _, _, _, _, _, _, _, cdsize, cdoff) = struct.unpack("<IQHHIIQQQQ", z64[:56])
    cd = curl_range(url, cdoff, cdoff + cdsize - 1)
    out, p = {}, 0
    while p + 46 <= len(cd) and cd[p:p + 4] == b"PK\x01\x02":
        method = struct.unpack("<H", cd[p + 10:p + 12])[0]
        crc, csz, usz = struct.unpack("<III", cd[p + 16:p + 28])
        nl, el, cl = struct.unpack("<HHH", cd[p + 28:p + 34])
        lho = struct.unpack("<I", cd[p + 42:p + 46])[0]
        name = cd[p + 46:p + 46 + nl].decode("latin1")
        extra, q = cd[p + 46 + nl:p + 46 + nl + el], 0
        while q + 4 <= len(extra):                          # ZIP64 extra
            hid, hsz = struct.unpack("<HH", extra[q:q + 4]); d = extra[q + 4:q + 4 + hsz]; dq = 0
            if hid == 1:
                if usz == 0xFFFFFFFF: usz = struct.unpack("<Q", d[dq:dq + 8])[0]; dq += 8
                if csz == 0xFFFFFFFF: csz = struct.unpack("<Q", d[dq:dq + 8])[0]; dq += 8
                if lho == 0xFFFFFFFF: lho = struct.unpack("<Q", d[dq:dq + 8])[0]; dq += 8
            q += 4 + hsz
        out[name] = (lho, csz, usz, method)
        p += 46 + nl + el + cl
    return out


def extract_entry(url, name, meta):
    lho, csz, usz, method = meta
    hdr = curl_range(url, lho, lho + 256)
    if hdr[:4] != b"PK\x03\x04":
        raise RuntimeError(f"bad local header for {name}")
    nl, el = struct.unpack("<HH", hdr[26:30])
    doff = lho + 30 + nl + el
    comp = curl_range(url, doff, doff + csz - 1)
    raw = zlib.decompress(comp, -15) if method == 8 else comp
    if len(raw) != usz:
        raise RuntimeError(f"{name}: size mismatch {len(raw)} != {usz}")
    return raw


def im4p_payload(d):
    """Strip the IM4P ASN.1 wrapper, return the OCTET STRING payload."""
    def rdlen(b, i):
        n = b[i]; i += 1
        if n < 0x80: return n, i
        k = n & 0x7f; return int.from_bytes(b[i:i + k], "big"), i + k
    i = 0
    assert d[i] == 0x30, "not a SEQUENCE"; _, i = rdlen(d, i + 1)
    for _ in range(3):                                      # IM4P, type, description
        assert d[i] == 0x16; l, i = rdlen(d, i + 1); i += l
    assert d[i] == 0x04, "no OCTET STRING payload"; l, i = rdlen(d, i + 1)
    return d[i:i + l]


def build_devicetree_parse(workdir):
    exe = workdir / "devicetree-parse" / "devicetree-parse"
    if exe.exists():
        return exe
    src = workdir / "devicetree-parse"
    if not src.exists():
        subprocess.run(["git", "clone", "--depth", "1", DEVICETREE_PARSE_REPO, str(src)], check=True)
    # macOS: the upstream Makefile works (Xcode). Elsewhere: clang + a shim.
    if sys.platform == "darwin" and shutil.which("xcrun"):
        subprocess.run(["make", "devicetree-parse"], cwd=src, check=True)
        return exe
    cc = shutil.which("clang")
    if not cc:
        raise RuntimeError("need clang (or macOS Xcode) to build devicetree-parse")
    (src / "blocks_shim.c").write_bytes(BLOCKS_SHIM)
    subprocess.run([cc, "-fblocks", "-O2", "-w",
                    '-Dgetprogname()="devicetree-parse"',
                    "-o", str(exe),
                    str(src / "devicetree-parse.c"), str(src / "parse.c"),
                    str(src / "blocks_shim.c")], check=True)
    return exe


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--refract", required=True, help="path to the refract checkout")
    ap.add_argument("--workdir", default=None, help="scratch dir for the tool build (default: refract/build/fw-extract)")
    args = ap.parse_args()

    refract = Path(args.refract).expanduser().resolve()
    if not (refract / "refract.py").is_file():
        sys.exit(f"no refract.py under {refract}")
    sys.path.insert(0, str(refract))
    try:
        from ports.ipsw_sources import SOURCES
    except Exception as e:
        sys.exit(f"couldn't read refract's IPSW sources ({e}); apply the overlay / add the 5s IPSW line first")

    workdir = Path(args.workdir) if args.workdir else refract / "build" / "fw-extract"
    workdir.mkdir(parents=True, exist_ok=True)
    cache = refract / "ipsw" / "cache" / "derived" / "firmware"

    for key in {N53_IPSW, J96_IPSW}:
        if key not in SOURCES:
            sys.exit(f"IPSW '{key}' not in refract's SOURCES — apply the overlay and add the 5s IPSW line "
                     f"(see refract-overlay/INSTALL.md)")

    print("[*] building devicetree-parse …")
    dtp = build_devicetree_parse(workdir)
    print(f"    {dtp}")

    # cache central directories per IPSW
    sizes, dirs = {}, {}
    for key in {N53_IPSW, J96_IPSW}:
        url = SOURCES[key]["url"]
        sizes[key] = content_length(url)
        print(f"[*] reading ZIP index of {key} ({sizes[key]} bytes) …")
        dirs[key] = zip_entries(url, sizes[key])

    for kind, ipsw, entry, dst in PLAN:
        url = SOURCES[ipsw]["url"]
        meta = dirs[ipsw].get(entry)
        if not meta:
            sys.exit(f"{entry} not found in {ipsw}")
        print(f"[*] {entry}  ({meta[1]} bytes compressed)")
        raw = extract_entry(url, entry, meta)
        out = cache / dst
        out.parent.mkdir(parents=True, exist_ok=True)
        if kind == "devicetree":
            payload = im4p_payload(raw)
            rawfile = workdir / (Path(entry).name + ".raw")
            rawfile.write_bytes(payload)
            with open(out, "wb") as fh:
                subprocess.run([str(dtp), str(rawfile)], stdout=fh, check=True)
        else:                                               # raw component, stored as-is
            out.write_bytes(raw)
        print(f"    -> {out} ({out.stat().st_size} bytes)")

    print("\n[ok] firmware components extracted into refract's cache. "
          "The build will now use them with no IPSW download.")


if __name__ == "__main__":
    main()
