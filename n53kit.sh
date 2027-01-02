#!/usr/bin/env bash
#
# n53kit.sh — interactive helper for the iOS 13 / iPhone 5s (n53) refract port.
#
# A menu-driven front-end (in the spirit of Legacy iOS Kit) so you don't have to
# remember refract's flags. It drives *your* refract checkout; it ports nothing on
# its own.
#
# SAFETY (baked in, not optional):
#   * The iOS 13 port is TETHERED and EXPERIMENTAL on A7. It installs onto a NEW
#     APFS volume; your stock iOS 12 is left untouched and a panic reboots into it.
#   * This menu never offers `refract.py llb dfu` (it bricks A7 until a full
#     restore, and refract blocks it on A7 anyway). It only ever writes the stock
#     LLB back, which is the normal "boot into iOS 12" state.
#   * No Activation Lock / iCloud bypass. Clear Activation the official way first.
#   * Nothing here uploads or stores your device's identity (ECID/serial/IM4M).
#
# Repo: https://github.com/vargasviggo-stack/ios13-iphone5s
set -uo pipefail

# ---------------------------------------------------------------- locations ----
OVERLAY_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONFIG="${HOME}/.n53kit.conf"
DEVICE="n53"                       # iPhone6,2
PORT_MODULE="patches.shared.impl.carry.native13_n53"
J96_BASE="ipsw/cache/derived/firmware/j96-17H35/kernel.base.raw"
IPHONE6_KERNEL="ipsw/cache/derived/firmware/n53-16H88/kernel.raw"
BUILD_OUT="build/n53-kc"

# ------------------------------------------------------------------- colors ----
if [ -t 1 ] && command -v tput >/dev/null 2>&1 && [ "$(tput colors 2>/dev/null || echo 0)" -ge 8 ]; then
    B=$(tput bold); R=$(tput sgr0); RED=$(tput setaf 1); GRN=$(tput setaf 2)
    YLW=$(tput setaf 3); BLU=$(tput setaf 4); CYN=$(tput setaf 6)
else
    B=""; R=""; RED=""; GRN=""; YLW=""; BLU=""; CYN=""
fi
ok()   { printf '%s[ ok ]%s %s\n'   "$GRN" "$R" "$*"; }
warn() { printf '%s[warn]%s %s\n'   "$YLW" "$R" "$*"; }
err()  { printf '%s[fail]%s %s\n'   "$RED" "$R" "$*"; }
info() { printf '%s[ .. ]%s %s\n'   "$CYN" "$R" "$*"; }
pause(){ printf '\n%sPress Enter to continue…%s' "$B" "$R"; read -r _; }
ask()  { local p="$1" d="${2:-}" a; read -r -p "$p" a; echo "${a:-$d}"; }
confirm(){ [ "${ASSUME_YES:-0}" = 1 ] && return 0; local a; a=$(ask "$1 [y/N]: " "n"); [[ "$a" =~ ^[Yy]$ ]]; }
ASSUME_YES=0

# ----------------------------------------------------------------- refract -----
REFRACT_DIR=""
REFRACT_URL="https://github.com/CelestialSayuki/refract.git"
load_config(){ [ -f "$CONFIG" ] && . "$CONFIG" || true; }
save_config(){ printf 'REFRACT_DIR=%q\n' "$REFRACT_DIR" > "$CONFIG"; }
default_refract(){ echo "$(cd "${OVERLAY_DIR}/.." && pwd)/refract"; }

locate_refract(){   # best-effort at startup; never fails (clone happens on demand)
    load_config
    if [ -n "${REFRACT_DIR}" ] && [ -f "${REFRACT_DIR}/refract.py" ]; then return 0; fi
    local g
    for g in "$(default_refract)" "${HOME}/refract" "./refract"; do
        if [ -f "${g}/refract.py" ]; then REFRACT_DIR="$(cd "$g" && pwd)"; save_config; return 0; fi
    done
    REFRACT_DIR="$(default_refract)"   # intended location; not cloned yet
    return 0
}

ensure_refract(){   # guarantee a refract checkout, cloning it if needed
    [ -f "${REFRACT_DIR}/refract.py" ] && return 0
    warn "No refract checkout at: ${REFRACT_DIR}"
    command -v git >/dev/null 2>&1 || { err "git is not installed"; return 1; }
    if confirm "Clone refract there now?"; then
        git clone --recursive "$REFRACT_URL" "${REFRACT_DIR}" || { err "clone failed"; return 1; }
        REFRACT_DIR="$(cd "${REFRACT_DIR}" && pwd)"; save_config; ok "refract cloned"; return 0
    fi
    local p; p=$(ask "…or path to an existing refract checkout (blank to cancel): ")
    [ -z "$p" ] && return 1
    p="${p/#\~/$HOME}"
    [ -f "${p}/refract.py" ] && { REFRACT_DIR="$(cd "$p" && pwd)"; save_config; ok "using ${REFRACT_DIR}"; return 0; }
    err "No refract.py under '$p'."; return 1
}

# add the iPhone 5s base IPSW to refract's source list (idempotent)
patch_ipsw_source(){
    python3 - "${REFRACT_DIR}/ports/ipsw_sources.py" <<'PY'
import sys, re
p = sys.argv[1]; s = open(p).read(); did = []
# 1) register the public 5s 12.5.8 IPSW in _FILES (-> SOURCES)
if "iPhone_4.0_64bit_12.5.8_16H88_Restore.ipsw" not in s:
    entry = ('    ("2026WinterFCS/fullrestores/047-28551/FB7714DB-6E9C-4750-8012-082B09341569/'
             'iPhone_4.0_64bit_12.5.8_16H88_Restore.ipsw",\n'
             '     "65bb7235c1c8c76c951a37c76746c3e7015fdbe9f05850e1a4705103c1f00238", 3017069797),\n')
    m = re.search(r"_FILES\s*=\s*\(\s*\n", s)
    if not m:
        print("ERROR: _FILES tuple not found"); raise SystemExit(1)
    s = s[:m.end()] + entry + s[m.end():]; did.append("ipsw")
# 2) map board n53 -> family "iPhone_4.0_64bit" so firmware.get("n53-16H88/…") resolves
if re.search(r'FAMILY\s*=\s*\{\s*"n53"', s) is None:
    m = re.search(r'FAMILY\s*=\s*\{', s)
    if not m:
        print("ERROR: FAMILY dict not found"); raise SystemExit(1)
    s = s[:m.end()] + '"n53": "iPhone_4.0_64bit", ' + s[m.end():]; did.append("family")
if did:
    open(p, "w").write(s); print("added:" + ",".join(did))
else:
    print("present")
PY
}

# build refract's img4 (needed to unpack KernelCache/DeviceTree IM4P); idempotent.
ensure_img4(){
    local img4="${REFRACT_DIR}/tools/img4lib/img4"
    [ -x "$img4" ] && return 0
    info "Building img4 (refract firmware tool) …"
    ( cd "${REFRACT_DIR}" \
      && git submodule update --init tools/img4lib \
      && ( cd tools/img4lib && git submodule update --init lzfse ) \
      && make -C tools/img4lib/lzfse \
      && if [ "$(uname -s)" = "Darwin" ]; then make -C tools/img4lib COMMONCRYPTO=1; else make -C tools/img4lib; fi \
    ) >/dev/null 2>&1
    if [ -x "$img4" ]; then ok "img4 built"; return 0; fi
    err "could not build img4 (need git + make + a C compiler / Xcode CLT)"; return 1
}

# refract needs Python >= 3.10 with numpy + capstone. macOS ships python3 3.9
# (too old for the pinned numpy), so prepare a .venv the build/device stages use.
REFRACT_PY="python3"
ensure_refract_env(){
    local venv="${REFRACT_DIR}/.venv" vpy
    vpy="${venv}/bin/python"
    if [ -x "$vpy" ] && "$vpy" -c 'import numpy,capstone' 2>/dev/null; then
        REFRACT_PY="$vpy"; return 0
    fi
    info "Preparing refract's Python environment (numpy, capstone) …"
    # prefer an existing Python >= 3.10 (fast, no download); else refract's bootstrap (uv Python 3.12)
    local c py=""
    for c in python3.13 python3.12 python3.11 python3.10 python3; do
        command -v "$c" >/dev/null 2>&1 || continue
        if "$c" -c 'import sys;sys.exit(0 if sys.version_info[:2]>=(3,10) else 1)' 2>/dev/null; then py="$c"; break; fi
    done
    if [ -n "$py" ]; then
        "$py" -m venv "$venv" >/dev/null 2>&1 \
          && "$vpy" -m pip install -q --upgrade pip >/dev/null 2>&1 \
          && "$vpy" -m pip install -q -r "${REFRACT_DIR}/requirements.txt" >/dev/null 2>&1
    fi
    if [ ! -x "$vpy" ] || ! "$vpy" -c 'import numpy,capstone' 2>/dev/null; then
        warn "No system Python >= 3.10; using refract's bootstrap (downloads Python 3.12, one-time) …"
        ( cd "${REFRACT_DIR}" && sh tools/bootstrap.sh --deps-only ) >/dev/null 2>&1 || true
    fi
    if [ -x "$vpy" ] && "$vpy" -c 'import numpy,capstone' 2>/dev/null; then
        REFRACT_PY="$vpy"; ok "refract Python env ready ($("$vpy" -V 2>&1))"; return 0
    fi
    err "could not prepare refract's Python env (need Python >= 3.10 with numpy/capstone)"; return 1
}

# --------------------------------------------------------------- banner --------
banner(){
clear 2>/dev/null || true
cat <<EOF
${B}${BLU}╔══════════════════════════════════════════════════════════════════╗
║   n53kit — iOS 13.7 on iPhone 5s (iPhone6,2) · refract front-end   ║
╚══════════════════════════════════════════════════════════════════╝${R}
 ${YLW}TETHERED · EXPERIMENTAL · stock iOS 12 is preserved (panic → iOS 12)${R}
 refract : ${REFRACT_DIR:-${RED}not set${R}}
 overlay : ${OVERLAY_DIR}
EOF
}

# ============================================================ actions ==========

# --- 1. environment check -------------------------------------------------------
check_env(){
    banner; echo; info "Environment check"; echo
    local pyok=1
    if command -v python3 >/dev/null 2>&1; then ok "python3: $(python3 -V 2>&1)"; else err "python3 missing"; pyok=0; fi
    [ -f "${REFRACT_DIR}/refract.py" ] && ok "refract.py found" || err "refract.py missing"

    # overlay files in place inside refract?
    local f miss=0
    for f in devices/n53.py ports/n53.py patches/shared/impl/carry/native13_n53.py \
             patches/device/n53/donor_whitelist.py; do
        if [ -f "${REFRACT_DIR}/${f}" ]; then ok "overlay: ${f}"; else warn "overlay missing: ${f}"; miss=1; fi
    done
    grep -q "iPhone_4.0_64bit_12.5.8_16H88" "${REFRACT_DIR}/ports/ipsw_sources.py" 2>/dev/null \
        && ok "5s IPSW source registered" || warn "5s IPSW line not in ports/ipsw_sources.py"
    [ "$miss" = 1 ] && warn "Run menu option 2 (Apply overlay) first."

    # firmware cache
    echo
    for f in "n53-16H88/DeviceTree.jsonc" "j97-17H35/DeviceTree.jsonc" "j96-17H35/StaticTrustCache"; do
        [ -f "${REFRACT_DIR}/ipsw/cache/derived/firmware/${f}" ] && ok "cache: ${f}" || warn "cache missing: ${f} (menu 3: Extract firmware)"
    done
    [ -f "${REFRACT_DIR}/${J96_BASE}" ]      && ok "j96 base kernel extracted"   || warn "j96 base kernel not extracted yet (menu 3 will fetch)"
    [ -f "${REFRACT_DIR}/${IPHONE6_KERNEL}" ] && ok "iphone6 kernel extracted"    || warn "iphone6 kernel not extracted yet (menu 3 will fetch)"

    # refract's own build tool (not a system PATH tool)
    echo
    [ -x "${REFRACT_DIR}/tools/img4lib/img4" ] && ok "img4 built (refract)" || info "img4 not built yet (menu 4 builds it on first fetch)"

    # device tools (only needed on the Mac for bring-up; refract's setup.py builds+places
    # the SSHRD gaster — menu 6 → I/A runs that automatically on first use)
    if [ -x "${REFRACT_DIR}/tools/SSHRD_Script/Darwin/gaster" ] || [ -x "${REFRACT_DIR}/tools/SSHRD_Script/Linux/gaster" ]; then
        ok "device tools (SSHRD gaster) ready"
    else
        info "device tools not set up yet — menu 6 → I/A will run 'python3 tools/setup.py' (builds gaster)"
    fi
    for t in irecovery idevicerestore; do
        command -v "$t" >/dev/null 2>&1 && ok "tool: $t" || info "tool not on PATH: $t (needed only for device bring-up)"
    done
    pause
}

# --- 2. apply overlay -----------------------------------------------------------
apply_overlay(){ _apply_overlay; pause; }
_apply_overlay(){   # (no pause: reusable from "do everything")
    banner; echo; info "Apply the n53 overlay into ${REFRACT_DIR}"; echo
    ensure_refract || return 1
    # portable copy (macOS `install` has no -D): mkdir -p dir + cp
    _overlay_copy(){   # $1 = relative path under refract-overlay/ and refract/
        local src="${OVERLAY_DIR}/refract-overlay/$1" dst="${REFRACT_DIR}/$1"
        [ -f "$src" ] || { err "missing overlay file: $1"; return 1; }
        mkdir -p "$(dirname "$dst")" && cp "$src" "$dst" || { err "could not copy $1"; return 1; }
    }
    local _ovok=1
    _overlay_copy "devices/n53.py"                                 || _ovok=0
    _overlay_copy "ports/n53.py"                                   || _ovok=0
    _overlay_copy "patches/shared/impl/carry/native13_n53.py"      || _ovok=0
    _overlay_copy "patches/device/n53/donor_whitelist.py"          || _ovok=0
    [ "$_ovok" = 1 ] || { err "overlay copy failed — see messages above"; return 1; }
    ok "overlay python files copied"
    echo "    (device trees + static trust cache are not vendored; get them with option 3)"
    case "$(patch_ipsw_source 2>&1)" in
        *added*)   ok "5s IPSW source added to ports/ipsw_sources.py" ;;
        *present*) ok "5s IPSW source already present" ;;
        *)         err "could not patch ports/ipsw_sources.py — add the line by hand (see INSTALL.md)" ;;
    esac
    # engine patches: tiny, device-independent fixes refract's engine needs for the
    # A7-on-A8-base GPU port (idempotent; no effect on the kexts that ship today).
    local _eng="${OVERLAY_DIR}/refract-overlay/engine-patches/apply_engine_patches.py"
    if [ -f "$_eng" ]; then
        case "$(python3 "$_eng" "${REFRACT_DIR}" 2>&1)" in
            *applied*) ok "refract engine patches applied (rewrite.py region cap)" ;;
            *present*) ok "refract engine patches already present" ;;
            *)         err "could not apply engine patches — see refract-overlay/engine-patches/" ;;
        esac
    fi
}

# --- 3. extract firmware components (offline, no full IPSW download) -----------
extract_firmware(){ _extract_firmware; pause; }
_extract_firmware(){
    banner; echo; info "Extract boot-set firmware components from the public IPSWs"; echo
    ensure_refract || return 1
    echo "  Pulls only the needed entries (device trees + static trust cache) via HTTP"
    echo "  range requests — no multi-GB download — and places them in refract's cache."
    echo "  Needs: curl, a C compiler (clang / macOS Xcode), and network to Apple's CDN."
    echo "  Nothing device-specific is fetched; no firmware is stored in this repo."
    echo
    confirm "Run the extractor now?" || { warn "cancelled"; return 1; }
    python3 "${OVERLAY_DIR}/tools/extract_firmware.py" --refract "${REFRACT_DIR}"
}

# --- 4. build the kernelcache (offline) ----------------------------------------
build_kc(){ _build_kc; pause; }
_build_kc(){
    banner; echo; info "Build the A7 kernelcache (offline symbol port + kext synthesis)"; echo
    ensure_refract || return 1
    ensure_refract_env || return 1
    if [ ! -f "${REFRACT_DIR}/${J96_BASE}" ] || [ ! -f "${REFRACT_DIR}/${IPHONE6_KERNEL}" ]; then
        warn "Donor/base kernels not extracted yet."
        echo "  refract reads the kernels straight from the public IPSWs over HTTP range"
        echo "  requests — only the needed entries (tens of MB), not the full ~6 GB images."
        confirm "Fetch + extract the kernels now?" || { warn "Skipping build until kernels are present."; return 1; }
        ensure_img4 || return 1
        ( cd "${REFRACT_DIR}" && "${REFRACT_PY}" - "${J96_BASE}" <<'PY'
# Fetch the j96 (iPad mini 4, 13.7) and n53 (iPhone 5s, 12.5.8) kernels via
# refract's range-streamed makers, then derive the j96 BASE by trimming the
# stray trailing Mach-O (kc_expand's precondition): cut at the end of the last
# real segment (__PRELINK_INFO) of the main Mach-O.
import sys, struct
from pathlib import Path
from core import firmware
j96_base = Path(sys.argv[1])
j96_raw = firmware.get("j96-17H35/kernel.raw")     # valid maker
firmware.get("n53-16H88/kernel.raw")               # donor (A7 12.5.8)
if not j96_base.exists():
    buf = Path(j96_raw).read_bytes()
    assert struct.unpack("<I", buf[:4])[0] == 0xfeedfacf, "j96 kernel.raw not Mach-O"
    ncmds = struct.unpack("<I", buf[16:20])[0]; off = 32; end = 0
    for _ in range(ncmds):
        cmd, sz = struct.unpack("<II", buf[off:off+8])
        if cmd == 0x19:  # LC_SEGMENT_64
            fo, fs = struct.unpack("<QQ", buf[off+40:off+56])
            end = max(end, fo + fs)
        off += sz
    j96_base.write_bytes(buf[:end])
    print(f"  base kernel: trimmed {len(buf)-end} trailing bytes -> {j96_base} ({end} bytes)")
PY
        ) || { err "kernel fetch/derive failed"; return 1; }
    fi
    echo; info "Running family_port …"; echo
    ( cd "${REFRACT_DIR}" && \
      REFRACT_PORT="${PORT_MODULE}" "${REFRACT_PY}" -m patches.lib.epitaxy.classes.family_port \
        --input "${J96_BASE}" --out "${BUILD_OUT}" )
    local rc=$?
    echo
    if [ $rc -ne 0 ]; then err "family_port exited $rc"; return 1; fi
    local kc="${REFRACT_DIR}/${BUILD_OUT}/kernelcache.a7_kexts.raw"
    [ -f "$kc" ] && ok "kernelcache: ${kc} ($(wc -c <"$kc") bytes)" || err "kernelcache not emitted"
    # audit summary
    local audit="${REFRACT_DIR}/${BUILD_OUT}/audit.json"
    if [ -f "$audit" ]; then
        python3 - "$audit" <<'PY'
import json,sys
a=json.load(open(sys.argv[1]))
print("  verify_problems:", a.get("verify_problems"))
print("  guessed_slots  :", a.get("guessed_slots"))
print("  members        :", len(a.get("members",a.get("member",[]))) if isinstance(a.get("members"),list) else a.get("members"))
PY
    fi
}

# --- do everything: setup + offline build --------------------------------------
do_everything(){
    banner; echo
    cat <<EOF
${B}Do everything — one-shot setup + offline build${R}

  This will, with no further prompts:
    1) clone refract (if missing)      → ${REFRACT_DIR}
    2) apply the n53 overlay + register the 5s IPSW
    3) extract the boot-set firmware   (small, via range requests)
    4) build the A7 kernelcache        (kernels streamed from the IPSWs by range)

  Needs: git, python3, clang/Xcode, curl, ~1 GB free disk, and network.
  Everything is streamed by range — no full IPSW download for the offline build.
  Nothing touches a device; this is all host-side.
EOF
    echo
    confirm "Proceed with all of the above?" || { warn "cancelled"; pause; return; }
    ASSUME_YES=1
    _apply_overlay    && ok "step 2 done" || { ASSUME_YES=0; err "stopped at overlay"; pause; return; }
    _extract_firmware || warn "firmware extraction had issues (continuing)"
    _build_kc
    ASSUME_YES=0
    echo; ok "Done. If the audit above shows verify_problems [] you have a clean kernelcache."
    pause
}

# --- 5. device status (read-only, safe) ----------------------------------------
device_status(){
    banner; echo; info "Device status (read-only)"; echo
    if command -v irecovery >/dev/null 2>&1; then
        irecovery -q 2>/dev/null | sed 's/^/  /' || warn "no device in DFU/recovery"
    else
        warn "irecovery not installed — can't query DFU/recovery state."
    fi
    echo
    if [ -f "${REFRACT_DIR}/refract.py" ]; then
        info "refract slots / llb status:"
        ensure_refract_env || return 1
        ( cd "${REFRACT_DIR}" && "${REFRACT_PY}" refract.py list 2>&1 | sed 's/^/  /' ) || true
        ( cd "${REFRACT_DIR}" && "${REFRACT_PY}" refract.py llb status --device "${DEVICE}" 2>&1 | sed 's/^/  /' ) || true
    fi
    pause
}

# --- 6. device bring-up (tethered) ---------------------------------------------
# device-test readiness check: report go/no-go per item, change nothing, touch no device
preflight_device(){
    banner; echo; info "Device-test preflight — checks only, nothing is written and the phone is not touched"; echo
    local warns=0 fails=0
    _p_ok(){   ok "$1"; }
    _p_warn(){ warn "$1"; warns=$((warns+1)); }
    _p_fail(){ err "$1"; fails=$((fails+1)); }

    echo "${B}Host tools${R} (img4 built by refract; gaster built+placed by refract setup; irecovery from PATH)"
    # refract resolves these from its own tools/ (ctx.tool -> REPO/tools/...), so check there too
    _isbin(){ [ -f "$1" ] && [ -x "$1" ]; }   # real executable file, not a dir
    _have_tool(){   # $1 tool name; prints where found or empty
        command -v "$1" >/dev/null 2>&1 && { echo "PATH"; return 0; }
        case "$1" in
            img4) _isbin "${REFRACT_DIR}/tools/img4lib/img4" && { echo "refract tools/img4lib"; return 0; } ;;
            gaster) local p; for p in tools/SSHRD_Script/Darwin/gaster tools/SSHRD_Script/Linux/gaster; do
                        _isbin "${REFRACT_DIR}/${p}" && { echo "refract SSHRD"; return 0; }; done ;;
            *)    _isbin "${REFRACT_DIR}/tools/$1" && { echo "refract tools/"; return 0; } ;;
        esac
        return 1
    }
    for t in img4 python3; do
        local where; where=$(_have_tool "$t") && _p_ok "found: $t (${where})" || \
            _p_fail "missing: $t  (needed for the device install/boot)"
    done
    # gaster: built+placed by refract's setup.py; the menu runs that on first device stage
    if _have_tool gaster >/dev/null; then _p_ok "found: gaster (SSHRD, device tools ready)"
    elif [ "$(uname -s)" = Darwin ] && ! xcode-select -p >/dev/null 2>&1; then
        _p_fail "device tools not set up AND Xcode CLI missing — run: xcode-select --install"
    else _p_warn "device tools not set up yet — menu 6 → I/A will run refract setup (builds gaster) on first use"; fi
    # irecovery: refract uses PATH or the SSHRD dir; a fresh clone may not ship it
    if _have_tool irecovery >/dev/null; then _p_ok "found: irecovery"
    else _p_warn "irecovery not on PATH — install it (brew install libirecovery) if the ramdisk stage can't talk to the device"; fi
    if python3 -c 'import usb' 2>/dev/null; then _p_ok "python 'pyusb' present"
    else _p_warn "python 'pyusb' missing (pip3 install pyusb) — refract's DFU stages need it"; fi

    echo; echo "${B}Serial cable (gating hardware)${R}"
    local dev=""
    for p in /dev/cu.usbserial* /dev/cu.SLAB_USBtoUART* /dev/cu.wchusbserial* /dev/tty.usbserial* /dev/ttyUSB* /dev/ttyACM*; do
        [ -e "$p" ] && { dev="$p"; break; }
    done
    if [ -n "$dev" ]; then _p_ok "USB-UART present: ${dev}"
    else _p_warn "no USB-UART device yet — without it you cannot read the headless boot log"; fi

    echo; echo "${B}Offline build${R}"
    local kc="${REFRACT_DIR}/${BUILD_OUT}/kernelcache.a7_kexts.raw"
    if [ -f "$kc" ]; then
        local sz; sz=$(wc -c < "$kc" 2>/dev/null)
        _p_ok "kernelcache present (${sz} bytes) at ${BUILD_OUT}/"
    else _p_warn "no kernelcache at ${BUILD_OUT}/ yet — run option 4 (build) first"; fi

    echo; echo "${B}Free disk${R} (the install phase downloads full IPSWs + extracts ~2.5 GB rootfs)"
    local tgt="${REFRACT_DIR}"; [ -d "$tgt" ] || tgt="$HOME"
    # df -Pk is POSIX (1K blocks) and works on both macOS and Linux; column 4 = available KB
    local kb; kb=$(df -Pk "$tgt" 2>/dev/null | awk 'NR==2{print $4}')
    if [ -n "$kb" ] 2>/dev/null && [ "$kb" -gt 0 ] 2>/dev/null; then
        local gb=$(( kb / 1024 / 1024 ))
        if [ "$gb" -ge 15 ]; then _p_ok "free space: ${gb} GB"
        else _p_warn "only ${gb} GB free; the install phase wants ~15 GB"; fi
    else _p_warn "could not measure free disk"; fi

    echo; echo "${B}You must confirm yourself${R} (cannot be checked from here):"
    echo "  • Activation Lock cleared the official way (no bypass)."
    echo "  • Stock iOS 12 is your backup — it is never written; a panic reboots into it."
    echo "  • The iPhone 5s can enter DFU, and you will NEVER run 'llb dfu' on A7 (it bricks)."
    echo "  • Your device identity (ECID/serial/IM4M) stays on this Mac; it never enters the repo."

    echo
    if [ "$fails" -gt 0 ]; then err "preflight: ${fails} blocker(s), ${warns} warning(s) — install the missing tools before option 6 → A."
    elif [ "$warns" -gt 0 ]; then warn "preflight: ${warns} warning(s) — you can proceed, but read them first."
    else ok "preflight: all host checks pass. Next: option 6 → S (serial) in one terminal, then 6 → A (all)."; fi
    echo "  Full procedure: SERIAL-BOOT.md"
    pause
}

ensure_device_tools(){   # place refract's SSHRD gaster so device stages don't fall back
                         # to the unreliable gaster-Darwin.zip download
    local os; os="$(uname -s)"
    local g="${REFRACT_DIR}/tools/SSHRD_Script/Darwin/gaster"
    [ "$os" = Linux ] && g="${REFRACT_DIR}/tools/SSHRD_Script/Linux/gaster"
    [ -f "$g" ] && [ -x "$g" ] && return 0
    warn "device tools not set up yet (SSHRD gaster missing at ${g})"
    if [ "$os" = Darwin ] && ! xcode-select -p >/dev/null 2>&1; then
        err "Xcode Command Line Tools are required to build gaster."
        err "Run:  xcode-select --install   then retry this step."
        return 1
    fi
    info "running refract's tool setup (fetches SSHRD_Script/dualra1n, builds+places gaster)…"
    ( cd "${REFRACT_DIR}" && python3 tools/setup.py ) || { err "refract setup failed — see messages above"; return 1; }
    [ -f "$g" ] && [ -x "$g" ] && { ok "device tools ready"; return 0; }
    err "setup ran but the SSHRD gaster is still missing: ${g}"; return 1
}

bringup(){
    banner; echo
    cat <<EOF
${B}${YLW}Device bring-up — read this first${R}

  This runs refract's device stages for the experimental iOS 13 n53 port.
  It is ${B}tethered${R}: the device boots iOS 13 only while driven from here, a
  panic reboots into your stock iOS 12, and iOS 12 is never modified.

  You need, on this machine: a Mac/Linux host with refract's device deps,
  gaster + checkm8 for the A7, and the iPhone 5s in DFU. You must have cleared
  Activation Lock the official way beforehand.

  First-boot validation is HEADLESS: the screen stays black. You confirm the
  kernel booted over the ${B}serial console${R} (a USB-UART cable on the 5s) and/or SSH.
  See SERIAL-BOOT.md for the full procedure and what a good boot looks like.

  ${B}Order:${R} ${B}P${R} (preflight) → ${B}I${R} (identify) → ${B}S${R} (serial, other terminal) → ${B}A${R} (all).
  ${B}I) identify is required before A:${R} it learns your partition layout so refract
  installs iOS 13 onto ${B}free${R} volumes. This port sets default_placement=new, so it
  will ${B}never${R} overwrite your stock iOS 12 (s1/s2) — but without identify, A stops
  with "先运行 slots identify". Use ${B}l${R} to confirm iOS 12 is listed and intact.

  ${B}A) all${R} then does init → ramdisk → im4m → install → build → boot in the right
  order (re-signed with your IM4M). The lowercase stages are for debugging; run them
  in order and don't skip rootfs-finalize.

    P) preflight – check host tools / serial cable / disk are ready (no device)  ${GRN}[1st]${R}
    I) identify  – learn the device's partition layout (needs DFU)  ${GRN}[2nd — required before A]${R}
    l) slots     – list systems + the recorded layout (confirm iOS 12 is intact)
    A) all       – full guided bring-up, verbose serial (-v serial=3)  ${GRN}[recommended]${R}
    S) serial    – detect the UART cable and start capturing to a log

    i) init      – create the iOS 13 system record + volumes plan
    m) im4m      – extract-im4m (your device's signing ticket; stays local)
    r) ramdisk   – boot the restore ramdisk (sets up the install)
    v) volumes   – create the new APFS System/Data (iOS 12 untouched)
    f) rootfs    – install the j96 userland onto the new volume
    p) patch     – patch-rootfs  (trustcache etc.)
    z) finalize  – rootfs-finalize (seal the new system; required before build)
    b) build     – assemble the boot image (kernelcache + dt + trustcache)
    o) boot      – tethered boot into iOS 13, verbose serial (-v serial=3)
    L) llb-restore – write stock LLB back (return to normal iOS 12 boot)  ${GRN}[safe]${R}
    q) back
EOF
    local c; c=$(ask "  stage> ")
    [ "$c" = "P" ] && { preflight_device; return; }
    [ "$c" = "I" ] && { ensure_device_tools && run_refract_slots identify --target n53-ios13 --allow-experimental; pause; return; }
    [ "$c" = "l" ] && { run_refract_slots list --target n53-ios13 --allow-experimental; pause; return; }
    [ "$c" = "S" ] && { serial_capture; pause; return; }
    [ "$c" = "L" ] && { confirm "Write stock LLB back (normal iOS 12 boot)?" && run_refract_llb restore; pause; return; }
    [ "$c" = "q" ] || [ -z "$c" ] && return
    ensure_device_tools || { pause; return; }
    local sys; sys=$(ask "  system id (e.g. 13, or 'new:13' to create) [new:13]: " "new:13")
    local XP="--allow-experimental --device ${DEVICE} --system ${sys}"
    local SERIAL_BA="-v serial=3 amfi_get_out_of_my_way=1 cs_enforcement_disable=1 wdt=-1"
    case "$c" in
        A) run_refract all      $XP --bootargs "$SERIAL_BA" ;;
        i) run_refract init     $XP ;;
        m) run_refract extract-im4m $XP ;;
        r) run_refract ramdisk  $XP ;;
        v) run_refract volumes  $XP ;;
        f) run_refract rootfs   $XP ;;
        p) run_refract patch-rootfs $XP ;;
        z) run_refract rootfs-finalize $XP ;;
        b) run_refract build    $XP ;;
        o) run_refract boot     $XP --bootargs "$SERIAL_BA" ;;
        *) warn "unknown stage" ;;
    esac
    pause
}

# detect the USB-UART cable and tail refract's serial capture
serial_capture(){
    banner; echo; info "Serial console capture"; echo
    local dev=""
    for p in /dev/cu.usbserial* /dev/cu.SLAB_USBtoUART* /dev/cu.wchusbserial* /dev/ttyUSB*; do
        [ -e "$p" ] && { dev="$p"; break; }
    done
    if [ -z "$dev" ]; then
        warn "No USB-UART device found (looked for /dev/cu.usbserial*, /dev/ttyUSB* …)."
        echo "  The 5s serial console needs a USB-to-UART cable wired to the Lightning port."
        echo "  Plug it in and try again. Without it you can't read the boot log."
        return
    fi
    ok "serial device: ${dev}"
    local log="${REFRACT_DIR:-$OVERLAY_DIR}/serial.log"
    echo "  Capturing to ${log}. Start the boot (stage o) in another terminal."
    echo "  Ctrl-C to stop capturing (the log is flushed per line, so a panic is kept)."
    python3 "${OVERLAY_DIR}/tools/capture_serial.py" "${log}" --dev "${dev}"
}
run_refract(){
    local stage="$1"; shift
    info "refract.py ${stage} $*"
    confirm "Run it?" || { warn "cancelled"; return; }
    ensure_refract_env || return 1
    ( cd "${REFRACT_DIR}" && "${REFRACT_PY}" refract.py "$stage" "$@" )
}
run_refract_llb(){
    # Only ever 'restore' (safe). 'dfu' is intentionally unreachable from this menu.
    [ "$1" = "restore" ] || { err "refused: only llb restore is allowed here"; return 1; }
    ensure_refract_env || return 1
    ( cd "${REFRACT_DIR}" && "${REFRACT_PY}" refract.py llb restore --device "${DEVICE}" )
}
run_refract_slots(){
    # refract.py slots takes its global flags (--target/--allow-experimental) BEFORE
    # the subcommand, so pass them first: refract.py slots <flags…> <sub>
    local sub="$1"; shift
    info "refract.py slots $* ${sub}"
    confirm "Run it?" || { warn "cancelled"; return; }
    ensure_refract_env || return 1
    ( cd "${REFRACT_DIR}" && "${REFRACT_PY}" refract.py slots "$@" "$sub" )
}

# --- 7. docs --------------------------------------------------------------------
docs(){
    banner; echo
    cat <<EOF
  Port status & method : ${OVERLAY_DIR}/KERNEL-PORT.md
  First-boot (serial)  : ${OVERLAY_DIR}/SERIAL-BOOT.md
  Install / build steps: ${OVERLAY_DIR}/refract-overlay/INSTALL.md
  Firmware extractor    : ${OVERLAY_DIR}/tools/extract_firmware.py
  Log                  : ${OVERLAY_DIR}/LOG.md

  Reminders:
    * iOS 12 is your backup — it is never written to. A panic → iOS 12.
    * Never 'refract.py llb dfu' on A7 (not offered here; bricks until restore).
    * No Activation Lock bypass. Clear it officially first.
EOF
    pause
}

# ================================================================ main =========
main_menu(){
    while true; do
        banner
        cat <<EOF

   ${B}${GRN}A${R}) ${B}Do everything${R} — setup + offline build (one shot)
   ${B}1${R}) Check environment / prerequisites
   ${B}2${R}) Apply overlay into refract      ${CYN}(offline)${R}
   ${B}3${R}) Extract firmware components     ${CYN}(offline)${R}
   ${B}4${R}) Build A7 kernelcache            ${CYN}(offline)${R}
   ${B}5${R}) Device status                   ${CYN}(read-only)${R}
   ${B}6${R}) Device bring-up (tethered)      ${YLW}(needs iPhone + Mac)${R}
   ${B}7${R}) Docs & safety notes
   ${B}q${R}) Quit
EOF
        local c; c=$(ask "
 select> ")
        case "$c" in
            a|A|0) do_everything ;;
            1) check_env ;;
            2) apply_overlay ;;
            3) extract_firmware ;;
            4) build_kc ;;
            5) device_status ;;
            6) bringup ;;
            7) docs ;;
            q|Q) clear 2>/dev/null || true; exit 0 ;;
            *) ;;
        esac
    done
}

# ---- entry point --------------------------------------------------------------
locate_refract
case "${1:-}" in
    auto|--auto|all|--all) do_everything; main_menu ;;
    "" )                   main_menu ;;
    -h|--help)
        echo "n53kit.sh — iOS 13 iPhone 5s (n53) refract helper"
        echo "  (no args)   interactive menu"
        echo "  auto|all    run 'Do everything' (setup + offline build), then the menu"
        ;;
    *) warn "unknown argument: $1"; main_menu ;;
esac
