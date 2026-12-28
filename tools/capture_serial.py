#!/usr/bin/env python3
"""Capture the iPhone 5s serial console to a log file (and echo it live).

The 5s exposes a UART on its Lightning pins; with a USB-to-UART cable the boot log
and any panic appear here. This is the ONLY way to read a headless iOS 13 boot, so it
must work with nothing but a stock Python 3 — it uses `stty` + a raw read, and falls
back to pyserial only if that is unavailable.

Usage:
    python3 capture_serial.py [LOGFILE] [--dev /dev/cu.usbserial-XXXX] [--baud 115200]

With no LOGFILE it writes ./serial.log. With no --dev it auto-detects the first
/dev/cu.usbserial* / SLAB / wch (macOS) or /dev/ttyUSB* (Linux) device. Stop with
Ctrl-C; the log is flushed on every line so a panic that kills the link is still saved.
"""
import sys
import os
import glob
import time
import signal
import subprocess

BAUD = 115200
CANDIDATES = [
    "/dev/cu.usbserial*", "/dev/cu.SLAB_USBtoUART*", "/dev/cu.wchusbserial*",
    "/dev/tty.usbserial*", "/dev/ttyUSB*", "/dev/ttyACM*",
]


def find_device():
    for pat in CANDIDATES:
        hits = sorted(glob.glob(pat))
        if hits:
            return hits[0]
    return None


def stty_configure(dev, baud):
    """Set raw 8N1 at `baud`. macOS stty uses -f, Linux uses -F; try both."""
    raw = ["cs8", "-cstopb", "-parenb", "-echo", "-icanon", "-ixon", "-crtscts"]
    for flag in ("-f", "-F"):
        try:
            subprocess.run(["stty", flag, dev, str(baud), *raw],
                           check=True, stderr=subprocess.DEVNULL)
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            continue
    return False


def capture_raw(dev, baud, logpath):
    """Open the tty read-only, tee bytes to stdout + logfile. No third-party deps."""
    if not stty_configure(dev, baud):
        print(f"[capture_serial] warning: could not run stty on {dev}; "
              f"reading at the port's current speed", file=sys.stderr)
    # O_NONBLOCK so opening a line with no carrier does not hang; then blocking reads.
    fd = os.open(dev, os.O_RDONLY | os.O_NOCTTY | os.O_NONBLOCK)
    os.set_blocking(fd, True)
    out = sys.stdout.buffer
    with open(logpath, "ab", buffering=0) as log:
        banner = f"\n===== serial capture {time.strftime('%Y-%m-%d %H:%M:%S')} {dev} @ {baud} =====\n"
        out.write(banner.encode()); out.flush(); log.write(banner.encode())
        while True:
            try:
                chunk = os.read(fd, 4096)
            except BlockingIOError:
                time.sleep(0.05); continue
            except OSError as e:
                print(f"\n[capture_serial] device gone: {e}", file=sys.stderr)
                break
            if not chunk:
                time.sleep(0.05); continue
            out.write(chunk); out.flush()
            log.write(chunk)  # buffering=0 -> already unbuffered, survives a panic
    os.close(fd)


def capture_pyserial(dev, baud, logpath):
    import serial  # type: ignore
    ser = serial.Serial(dev, baud, timeout=1)
    out = sys.stdout.buffer
    with open(logpath, "ab", buffering=0) as log:
        banner = f"\n===== serial capture {time.strftime('%Y-%m-%d %H:%M:%S')} {dev} @ {baud} (pyserial) =====\n"
        out.write(banner.encode()); out.flush(); log.write(banner.encode())
        while True:
            chunk = ser.read(4096)
            if chunk:
                out.write(chunk); out.flush(); log.write(chunk)


def main(argv):
    dev = None
    baud = BAUD
    logpath = None
    it = iter(argv)
    for a in it:
        if a == "--dev":
            dev = next(it, None)
        elif a == "--baud":
            baud = int(next(it, BAUD))
        elif a.startswith("--"):
            print(f"[capture_serial] unknown option {a}", file=sys.stderr)
            return 2
        else:
            logpath = a
    logpath = logpath or "serial.log"
    dev = dev or find_device()
    if not dev:
        print("[capture_serial] no USB-UART device found. Looked for:\n  "
              + "\n  ".join(CANDIDATES)
              + "\nPlug in the USB-to-UART cable wired to the 5s Lightning serial pins, "
                "then retry.", file=sys.stderr)
        return 1
    if not os.path.exists(dev):
        print(f"[capture_serial] device {dev} does not exist", file=sys.stderr)
        return 1
    print(f"[capture_serial] logging {dev} @ {baud} -> {os.path.abspath(logpath)}  (Ctrl-C to stop)")

    signal.signal(signal.SIGINT, lambda *_: (_ for _ in ()).throw(KeyboardInterrupt()))
    try:
        try:
            capture_raw(dev, baud, logpath)
        except PermissionError:
            print(f"[capture_serial] permission denied on {dev} — on Linux add yourself to the "
                  f"'dialout' group (sudo usermod -aG dialout $USER) and re-login, or run with sudo.",
                  file=sys.stderr)
            return 1
        except Exception as e:  # noqa: BLE001 — last-ditch fallback to pyserial
            print(f"[capture_serial] raw read failed ({e}); trying pyserial…", file=sys.stderr)
            try:
                capture_pyserial(dev, baud, logpath)
            except ImportError:
                print("[capture_serial] pyserial not installed either (pip3 install pyserial).",
                      file=sys.stderr)
                return 1
    except KeyboardInterrupt:
        print(f"\n[capture_serial] stopped. Log saved: {os.path.abspath(logpath)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
