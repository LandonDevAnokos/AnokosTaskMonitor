#!/usr/bin/env python3
"""Boot Anokos with Task Monitor in QEMU and take screenshots of it.

It builds an ISO from an Anokos checkout that Task Monitor is installed in
(tools/install.py), with tools/TmTest.TC added to the end of start-up.
TmTest.TC waits for FdeFa, opens Notepad and Task Monitor, puts a CPU
burner on core 1 and goes through Task Monitor's pages, menus, End task,
Run new task, Fewer details, Ctrl+Shift+Esc, the start menu and the
taskbar menu. It reports on COM1; this script follows the report:

    @@TM STEP name   save <out>/name.png
    @@TM KEY keys    type keys with QEMU's sendkey
    @@TM INFO ...    print it
    @@TM DONE        stop (exit status 0); @@TM FAIL why (exit status 1)

    python tools/test_qemu.py --anokos <checkout> --out shots

Use a copy of your Anokos tree if you don't want its build/ folder used.
"""

import argparse
import os
import sys
import time

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--anokos", required=True, help="Anokos checkout with Task Monitor installed")
    ap.add_argument("--out", default=os.path.join(HERE, "shots"), help="where screenshots go")
    ap.add_argument("--timeout", type=float, default=300,
                    help="seconds the whole test may take after boot")
    ap.add_argument("--no-build", action="store_true", help="boot the last test ISO again")
    a = ap.parse_args(argv)
    sys.path.insert(0, os.path.join(os.path.abspath(a.anokos), "tools"))
    import anokos_build as ab
    import qemu_util
    os.makedirs(a.out, exist_ok=True)
    iso = os.path.join(ab.BUILD, "tmtest.ISO")
    if not a.no_build:
        hook = os.path.join(HERE, "tools", "TmTest.TC")
        ab.stage2(iso, os.path.join(ab.BUILD, "tmtest_tree"),
                  extra=lambda tree: ab.startos_hook(tree, hook))
    serial = os.path.join(ab.BUILD, "tmtest_serial.log")
    if os.path.exists(serial):
        os.remove(serial)
    vm = qemu_util.QemuVM(qemu_util.require_qemu("x86_64"), ab.qemu_x86_args(iso, serial),
                          ab.QEMU_SOCK, log=os.path.join(ab.BUILD, "tmtest_qemu.log"))
    done, ok, t0 = 0, False, time.time()
    try:
        while vm.running() and time.time() - t0 < a.timeout + 120:
            time.sleep(0.3)
            if not os.path.exists(serial):
                continue
            lines = [l for l in open(serial, "rb").read().decode("latin-1").splitlines(True)
                     if l.startswith("@@TM ") and l.endswith("\n")]
            for line in lines[done:]:
                done += 1
                word, _, rest = line[5:].strip().partition(" ")
                if word == "STEP":
                    path = os.path.join(a.out, rest + ".png")
                    vm.screenshot_png(path)
                    print(f"{rest}: {path}")
                elif word == "KEY":
                    vm.monitor(f"sendkey {rest}", wait=0.2)
                    print(f"typed {rest}")
                elif word == "DONE":
                    ok = True
                else:
                    print(line.strip())
                if word in ("DONE", "FAIL"):
                    break
            if ok or any(l.startswith("@@TM FAIL") for l in lines):
                break
        if not ok:
            vm.screenshot_png(os.path.join(a.out, "fail.png"))
            print(f"test did not finish; screenshot {os.path.join(a.out, 'fail.png')}")
    finally:
        vm.quit()
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
