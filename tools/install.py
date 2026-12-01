#!/usr/bin/env python3
"""Install Task Monitor into an Anokos checkout that has FdeFa.

It copies

    src/*.TC        -> <anokos>/src/DesktopEnvironments/FdeFa/TaskMonitor/
    icons/*.GFX     -> <anokos>/src/DesktopEnvironments/FdeFa/Icons/

and hooks Task Monitor into FdeFa and the window system:

    FdeFa/Load.TC     includes TaskMonitor/Load after FdeWifi
    FdeFa/FdeDefs.TC  FDA_TASKMON, its icon and name (taskbar grouping)
    FdeFa/FdeApps.TC  FdeAppRun(FDA_TASKMON)
    FdeFa/FdeBar.TC   Task Monitor in the start menu; right click on the
                      taskbar's empty part opens a menu with it
    FdeFa/FdeMain.TC  TmTick in the window server tick (per-task CPU time),
                      WND_CMD_TASKS opens it, TmUnhook when FdeFa stops
    Anokos/Wnd        WND_CMD_TASKS; Ctrl+Shift+Esc sends it to the desktop

Every change is found by the text around it and applied once: running it
again only refreshes the copied files. Files are read and written as bytes
(latin-1), as Anokos's AGENTS.md asks. --check reports what would change
and writes nothing.

    python tools/install.py --anokos E:/Anokos
    python tools/install.py --anokos ../Anokos --check
"""

import argparse
import glob
import os
import shutil
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

FDE = "src/DesktopEnvironments/FdeFa"

# (file, marker that shows the change is in, old text, new text)
PATCHES = [
    (f"{FDE}/Load.TC", '#include "TaskMonitor/Load"',
     '#include "FdeWifi"\n',
     '#include "FdeWifi"\n#include "TaskMonitor/Load"\n'),

    (f"{FDE}/FdeDefs.TC", "FDA_TASKMON",
     "#define FDA_VIEWER\t3\n#define FDA_CNT\t\t4\n",
     "#define FDA_VIEWER\t3\n#define FDA_TASKMON\t4\n#define FDA_CNT\t\t5\n"),
    (f"{FDE}/FdeDefs.TC", 'return "TaskMonitor";',
     '    case FDA_VIEWER:\treturn "ImageViewer";\n',
     '    case FDA_VIEWER:\treturn "ImageViewer";\n'
     '    case FDA_TASKMON:\treturn "TaskMonitor";\n'),
    (f"{FDE}/FdeDefs.TC", 'return "Task Monitor";',
     '    case FDA_VIEWER:\treturn "Photo Viewer";\n',
     '    case FDA_VIEWER:\treturn "Photo Viewer";\n'
     '    case FDA_TASKMON:\treturn "Task Monitor";\n'),
    (f"{FDE}/FdeDefs.TC", "Photo Viewer and Task Monitor.",
     "//Terminal, Notepad and Photo Viewer.  It draws",
     "//Terminal, Notepad, Photo Viewer and Task Monitor.  It draws"),

    (f"{FDE}/FdeApps.TC", "extern CTask *FdeTaskMonNew();",
     "extern CTask *FdeNoteNew(U8 *path=NULL);\n",
     "extern CTask *FdeNoteNew(U8 *path=NULL);\nextern CTask *FdeTaskMonNew();\n"),
    (f"{FDE}/FdeApps.TC", "case FDA_TASKMON:",
     '    case FDA_VIEWER:\tFdeExplNew("~/Pictures");\tbreak;\n',
     '    case FDA_VIEWER:\tFdeExplNew("~/Pictures");\tbreak;\n'
     "    case FDA_TASKMON:\tFdeTaskMonNew;\t\tbreak;\n"),

    (f"{FDE}/FdeBar.TC", "#define FSM_TASKMON",
     "#define FSM_ABOUT\t5\n#define FSM_LEFT_END\t6\n",
     "#define FSM_TASKMON\t5\n#define FSM_ABOUT\t6\n#define FSM_LEFT_END\t7\n"),
    (f"{FDE}/FdeBar.TC", 'return "Task Monitor";',
     '    case FSM_PICTURES:\t*_icon="ImageViewer"; return "Photo Viewer";\n',
     '    case FSM_PICTURES:\t*_icon="ImageViewer"; return "Photo Viewer";\n'
     '    case FSM_TASKMON:\t*_icon="TaskMonitor"; return "Task Monitor";\n'),
    (f"{FDE}/FdeBar.TC", "FdeAppRun(FDA_TASKMON);\t",
     "    case FSM_PICTURES:\tFdeAppRun(FDA_VIEWER);\t\tbreak;\n",
     "    case FSM_PICTURES:\tFdeAppRun(FDA_VIEWER);\t\tbreak;\n"
     "    case FSM_TASKMON:\tFdeAppRun(FDA_TASKMON);\t\tbreak;\n"),
    (f"{FDE}/FdeBar.TC", "U0 FdeBarMenu(I64 x)",
     "U0 FdeBarMs(CWndEvt *e)\n",
     "U0 FdeBarMenu(I64 x)\n"
     "{//Right click on the empty part of the taskbar.\n"
     "  CFdeMenu m;\n"
     "  FdeMenuInit(&m);\n"
     '  FdeMenuAdd(&m,"Task Monitor",1,FdeIcon("TaskMonitor",16));\n'
     "  if (FdeMenuRun(&m,fde.bar_x+x,fde.bar_y,TRUE)==1)\n"
     "    FdeAppRun(FDA_TASKMON);\n"
     "}\n"
     "\n"
     "U0 FdeBarMs(CWndEvt *e)\n"),
    (f"{FDE}/FdeBar.TC", "FdeBarMenu(e->x);",
     "\tFdeTaskClick(i,TRUE);\n      break;\n",
     "\tFdeTaskClick(i,TRUE);\n      else if (e->x<fde.tray_x)\n\tFdeBarMenu(e->x);\n"
     "      break;\n"),

    (f"{FDE}/FdeMain.TC", "TmTick;",
     "{//Runs in the window server every frame: flush terminal windows.\n"
     "  I64 i;\n  CWnd *w;\n",
     "{//Runs in the window server every frame: flush terminal windows.\n"
     "  I64 i;\n  CWnd *w;\n  TmTick; //Task Monitor: CPU time of each task\n"),
    (f"{FDE}/FdeMain.TC", "case WND_CMD_TASKS:",
     "      case WND_CMD_TERM:\n\tFdeTermNew;\n\tbreak;\n",
     "      case WND_CMD_TERM:\n\tFdeTermNew;\n\tbreak;\n"
     "      case WND_CMD_TASKS:\n\tFdeTaskMonNew;\n\tbreak;\n"),
    (f"{FDE}/FdeMain.TC", "TmUnhook;",
     "  wnd.tick=NULL;\n",
     "  wnd.tick=NULL;\n  TmUnhook;\n"),

    ("src/Anokos/Wnd/Wnd.TC", "WND_CMD_TASKS",
     "#define WND_CMD_TERM\t3\t//Ctrl+Alt+T: new terminal\n",
     "#define WND_CMD_TERM\t3\t//Ctrl+Alt+T: new terminal\n"
     "#define WND_CMD_TASKS\t4\t//Ctrl+Shift+Esc: the task manager\n"),
    ("src/Anokos/Wnd/WndSrv.TC", "WND_CMD_TASKS",
     "  if (k==SC_GUI || sc&SCF_CTRL && k==SC_ESC) {\n",
     "  if (sc&SCF_CTRL && sc&SCF_SHIFT && k==SC_ESC) {//Task manager\n"
     "    if (wnd.root)\n"
     "      TaskMsg(wnd.root->task,0,WND_MSG_CMD,WND_CMD_TASKS,wnd.root,0);\n"
     "    return TRUE;\n"
     "  }\n"
     "  if (k==SC_GUI || sc&SCF_CTRL && k==SC_ESC) {\n"),
]


def read(path):
    with open(path, "rb") as f:
        return f.read().decode("latin-1")


def write(path, text):
    with open(path, "wb") as f:
        f.write(text.encode("latin-1"))


def lf_bytes(path):
    """A source file's bytes with LF line endings (Anokos's files use LF)."""
    with open(path, "rb") as f:
        return f.read().replace(b"\r\n", b"\n")


def install(anokos, check):
    fde = os.path.join(anokos, *FDE.split("/"))
    if not os.path.isfile(os.path.join(fde, "Load.TC")):
        raise SystemExit(f"{fde}/Load.TC not found: is {anokos} an Anokos checkout with FdeFa?")
    changed = []
    # Files
    dst_dir = os.path.join(fde, "TaskMonitor")
    copies = [(p, os.path.join(dst_dir, os.path.basename(p)))
              for p in sorted(glob.glob(os.path.join(HERE, "src", "*.TC")))]
    copies += [(p, os.path.join(fde, "Icons", os.path.basename(p)))
               for p in sorted(glob.glob(os.path.join(HERE, "icons", "*.GFX")))]
    for src, dst in copies:
        data = lf_bytes(src) if src.endswith(".TC") else open(src, "rb").read()
        if os.path.exists(dst) and open(dst, "rb").read() == data:
            continue
        changed.append(os.path.relpath(dst, anokos))
        if not check:
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(dst, "wb") as f:
                f.write(data)
    # Hooks
    missing = []
    texts = {}
    for rel, marker, old, new in PATCHES:
        path = os.path.join(anokos, *rel.split("/"))
        if rel not in texts:
            texts[rel] = read(path)
        text = texts[rel]
        if marker in text:
            continue
        if text.count(old) != 1:
            missing.append(f"{rel}: can't find where to add {marker!r}")
            continue
        texts[rel] = text.replace(old, new)
        if rel not in changed:
            changed.append(rel)
    if missing:
        print("Not installed; these files differ from what install.py knows:")
        for m in missing:
            print("  " + m)
        return 1
    if not check:
        for rel, text in texts.items():
            path = os.path.join(anokos, *rel.split("/"))
            if read(path) != text:
                write(path, text)
    verb = "would change" if check else "changed"
    if changed:
        print(f"{verb} {len(changed)} files:")
        for c in changed:
            print("  " + c.replace(os.sep, "/"))
    else:
        print("Task Monitor is installed and up to date.")
    return 0


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--anokos", default=os.path.join(os.path.dirname(HERE), "Anokos"),
                    help="the Anokos checkout (default: ../Anokos)")
    ap.add_argument("--check", action="store_true", help="only report what would change")
    a = ap.parse_args(argv)
    return install(os.path.abspath(a.anokos), a.check)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
