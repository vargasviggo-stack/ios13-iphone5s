#!/usr/bin/env bash
# Apply the n53 overlay onto a fresh refract checkout and validate the profile.
#
# What this does:
#   - clones refract (unless a path is given),
#   - copies the n53 overlay files in,
#   - adds the 5s base IPSW entry to ports/ipsw_sources.py if missing,
#   - validates that the profile loads and the n53-ios13 patch chain resolves.
#
# What this does NOT do: it does not build a usable OS (the iphone6 kernel port
# config is still an open item, see refract-overlay/INSTALL.md), and it never
# touches a phone. See the repo README for the Activation Lock prerequisite.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OVERLAY="$HERE/refract-overlay"
REFRACT="${1:-$HERE/refract}"

IPSW_LINE1='("2026WinterFCS/fullrestores/047-28551/FB7714DB-6E9C-4750-8012-082B09341569/iPhone_4.0_64bit_12.5.8_16H88_Restore.ipsw",'
IPSW_LINE2=' "65bb7235c1c8c76c951a37c76746c3e7015fdbe9f05850e1a4705103c1f00238", 3017069797),'

if [ ! -d "$REFRACT/.git" ]; then
    echo "==> Cloning refract into $REFRACT"
    git clone --recursive https://github.com/CelestialSayuki/refract.git "$REFRACT"
fi

echo "==> Copying overlay files"
cp "$OVERLAY/devices/n53.py" "$REFRACT/devices/"
cp "$OVERLAY/ports/n53.py"   "$REFRACT/ports/"
mkdir -p "$REFRACT/patches/device/n53"
cp "$OVERLAY/patches/device/n53/donor_whitelist.py" "$REFRACT/patches/device/n53/"

echo "==> Applying refract engine patches (idempotent; no effect on shipping kexts)"
if [ -f "$OVERLAY/engine-patches/apply_engine_patches.py" ]; then
    python3 "$OVERLAY/engine-patches/apply_engine_patches.py" "$REFRACT"
fi

echo "==> Registering the 5s base IPSW (if missing)"
if ! grep -q "iPhone_4.0_64bit_12.5.8_16H88_Restore.ipsw" "$REFRACT/ports/ipsw_sources.py"; then
    python3 - "$REFRACT/ports/ipsw_sources.py" "$IPSW_LINE1" "$IPSW_LINE2" <<'PY'
import sys
path, l1, l2 = sys.argv[1], sys.argv[2], sys.argv[3]
src = open(path).read()
anchor = "_FILES = (\n"
assert anchor in src, "could not find _FILES tuple in ipsw_sources.py"
src = src.replace(anchor, anchor + "    " + l1 + "\n    " + l2 + "\n", 1)
open(path, "w").write(src)
print("   added 5s base IPSW entry")
PY
else
    echo "   already present"
fi

echo "==> Validating the n53-ios13 profile"
cd "$REFRACT"
REFRACT_ALLOW_EXPERIMENTAL=1 python3 - <<'PY'
from core.context import load_target
from core import patch as P
t = load_target("n53-ios13")
assert t["device"]["product"] == "iPhone6,2", t["device"]
sel = P.select(t)
groups = {k: [p.id for p in v] for k, v in sel.items()}
n = sum(len(v) for v in groups.values())
print(f"   target {t['name']} | device {t['device']['id']} {t['device']['model']} {t['device']['product']}")
print(f"   features {t.get('features')}")
print(f"   {n} patch steps across {len(groups)} stages:")
for stage, ids in groups.items():
    print(f"     {stage}: {', '.join(ids)}")
assert "rootfs.baseband_firmware" not in groups.get("rootfs", []), "baseband should be off"
assert "rootfs.factorydata" not in groups.get("rootfs", []), "factorydata should be excluded"
print("   OK: profile loads and the patch chain resolves (no baseband, no factorydata).")
PY

echo
echo "==> Done. The profile is valid. Next: re-derive the iphone6 kernel port config"
echo "    (see refract-overlay/INSTALL.md). This script builds no OS and touches no device."
