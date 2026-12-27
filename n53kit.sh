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
confirm(){ local a; a=$(ask "$1 [y/N]: " "n"); [[ "$a" =~ ^[Yy]$ ]]; }

# ----------------------------------------------------------------- refract -----
REFRACT_DIR=""
load_config(){ [ -f "$CONFIG" ] && . "$CONFIG" || true; }
save_config(){ printf 'REFRACT_DIR=%q\n' "$REFRACT_DIR" > "$CONFIG"; }

locate_refract(){
    load_config
    if [ -n "${REFRACT_DIR}" ] && [ -f "${REFRACT_DIR}/refract.py" ]; then return 0; fi
    for g in "${OVERLAY_DIR}/../refract" "${HOME}/refract" "./refract"; do
        if [ -f "${g}/refract.py" ]; then REFRACT_DIR="$(cd "$g" && pwd)"; save_config; return 0; fi
    done
    echo
    warn "Couldn't find a refract checkout automatically."
    local p; p=$(ask "Path to your refract checkout (has refract.py): ")
    p="${p/#\~/$HOME}"
    if [ -f "${p}/refract.py" ]; then REFRACT_DIR="$(cd "$p" && pwd)"; save_config; ok "Saved to $CONFIG"; return 0; fi
    err "No refract.py under '$p'."; return 1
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

    # device tools (only needed on the Mac for bring-up)
    echo
    for t in gaster irecovery img4 idevicerestore; do
        command -v "$t" >/dev/null 2>&1 && ok "tool: $t" || info "tool not on PATH: $t (needed only for device bring-up)"
    done
    pause
}

# --- 2. apply overlay -----------------------------------------------------------
apply_overlay(){
    banner; echo; info "Apply the n53 overlay into ${REFRACT_DIR}"; echo
    confirm "Copy overlay files + firmware-cache into the refract checkout?" || { warn "cancelled"; pause; return; }
    install -D -m644 "${OVERLAY_DIR}/refract-overlay/devices/n53.py"                          "${REFRACT_DIR}/devices/n53.py"
    install -D -m644 "${OVERLAY_DIR}/refract-overlay/ports/n53.py"                            "${REFRACT_DIR}/ports/n53.py"
    install -D -m644 "${OVERLAY_DIR}/refract-overlay/patches/shared/impl/carry/native13_n53.py" "${REFRACT_DIR}/patches/shared/impl/carry/native13_n53.py"
    install -D -m644 "${OVERLAY_DIR}/refract-overlay/patches/device/n53/donor_whitelist.py"   "${REFRACT_DIR}/patches/device/n53/donor_whitelist.py"
    ok "overlay python files copied"
    echo "    (device trees + static trust cache are not vendored; get them with menu option 3)"
    # ipsw_sources line
    if grep -q "iPhone_4.0_64bit_12.5.8_16H88" "${REFRACT_DIR}/ports/ipsw_sources.py"; then
        ok "5s IPSW source already present"
    else
        warn "You still need to add the 5s IPSW line to ports/ipsw_sources.py."
        echo "    See ${OVERLAY_DIR}/refract-overlay/INSTALL.md for the exact 3-line entry."
    fi
    pause
}

# --- 3. extract firmware components (offline, no full IPSW download) -----------
extract_firmware(){
    banner; echo; info "Extract boot-set firmware components from the public IPSWs"; echo
    echo "  Pulls only the needed entries (device trees + static trust cache) via HTTP"
    echo "  range requests — no multi-GB download — and places them in refract's cache."
    echo "  Needs: curl, a C compiler (clang / macOS Xcode), and network to Apple's CDN."
    echo "  Nothing device-specific is fetched; no firmware is stored in this repo."
    echo
    confirm "Run the extractor now?" || { warn "cancelled"; pause; return; }
    python3 "${OVERLAY_DIR}/tools/extract_firmware.py" --refract "${REFRACT_DIR}"
    pause
}

# --- 4. build the kernelcache (offline) ----------------------------------------
build_kc(){
    banner; echo; info "Build the A7 kernelcache (offline symbol port + kext synthesis)"; echo
    if [ ! -f "${REFRACT_DIR}/${J96_BASE}" ] || [ ! -f "${REFRACT_DIR}/${IPHONE6_KERNEL}" ]; then
        warn "Donor/base kernels not extracted yet."
        echo "  refract fetches them from the IPSWs it knows about. To pre-extract:"
        echo "    cd ${REFRACT_DIR}"
        echo "    python3 -c 'from core import firmware; firmware.get(\"j96-17H35/kernel.raw\"); firmware.get(\"n53-16H88/kernel.raw\")'"
        echo "  (that step downloads the IPSWs if they aren't cached — needs network + disk)."
        confirm "Try to extract them now?" && (
            cd "${REFRACT_DIR}" && python3 -c 'from core import firmware; firmware.get("j96-17H35/kernel.base.raw"); firmware.get("n53-16H88/kernel.raw")'
        ) || { warn "Skipping build until kernels are present."; pause; return; }
    fi
    echo; info "Running family_port …"; echo
    ( cd "${REFRACT_DIR}" && \
      REFRACT_PORT="${PORT_MODULE}" python3 -m patches.lib.epitaxy.classes.family_port \
        --input "${J96_BASE}" --out "${BUILD_OUT}" )
    local rc=$?
    echo
    if [ $rc -ne 0 ]; then err "family_port exited $rc"; pause; return; fi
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
        ( cd "${REFRACT_DIR}" && python3 refract.py list 2>&1 | sed 's/^/  /' ) || true
        ( cd "${REFRACT_DIR}" && python3 refract.py llb status --device "${DEVICE}" 2>&1 | sed 's/^/  /' ) || true
    fi
    pause
}

# --- 6. device bring-up (tethered) ---------------------------------------------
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

  Stages (refract runs its own safety/identity checks):
    i) init      – create the iOS 13 system record + volumes plan
    r) ramdisk   – boot the restore ramdisk
    v) volumes   – create the new APFS System/Data (iOS 12 untouched)
    f) rootfs    – install the j96 userland onto the new volume
    p) patch     – patch-rootfs  (trustcache etc.)
    b) build     – assemble the boot image (kernelcache + dt + trustcache)
    o) boot      – tethered boot into iOS 13
    L) llb-restore – write stock LLB back (return to normal iOS 12 boot)  ${GRN}[safe]${R}
    q) back
EOF
    local c; c=$(ask "  stage> ")
    local sys; sys=$(ask "  system id (e.g. 13, or 'new:13' to create) [new:13]: " "new:13")
    local XP="--allow-experimental --device ${DEVICE} --system ${sys}"
    case "$c" in
        i) run_refract init     $XP ;;
        r) run_refract ramdisk  $XP ;;
        v) run_refract volumes  $XP ;;
        f) run_refract rootfs   $XP ;;
        p) run_refract patch-rootfs $XP ;;
        b) run_refract build    $XP ;;
        o) run_refract boot     $XP ;;
        L) confirm "Write stock LLB back (normal iOS 12 boot)?" && run_refract_llb restore ;;
        q|"") return ;;
        *) warn "unknown stage" ;;
    esac
    pause
}
run_refract(){
    local stage="$1"; shift
    info "refract.py ${stage} $*"
    confirm "Run it?" || { warn "cancelled"; return; }
    ( cd "${REFRACT_DIR}" && python3 refract.py "$stage" "$@" )
}
run_refract_llb(){
    # Only ever 'restore' (safe). 'dfu' is intentionally unreachable from this menu.
    [ "$1" = "restore" ] || { err "refused: only llb restore is allowed here"; return 1; }
    ( cd "${REFRACT_DIR}" && python3 refract.py llb restore --device "${DEVICE}" )
}

# --- 7. docs --------------------------------------------------------------------
docs(){
    banner; echo
    cat <<EOF
  Port status & method : ${OVERLAY_DIR}/KERNEL-PORT.md
  Install / build steps: ${OVERLAY_DIR}/refract-overlay/INSTALL.md
  Firmware cache notes : ${OVERLAY_DIR}/refract-overlay/firmware-cache/README.md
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

locate_refract || { err "A refract checkout is required. Clone it and re-run."; exit 1; }
main_menu
