# Anokos Task Monitor

Task Monitor is the task manager of [Anokos](https://github.com/LandonDevAnokos/Anokos)'s FdeFa
desktop. It looks like the Windows 7 Task Manager (menu bar, classic tabs, a status bar,
green-on-black graphs) and does what the Windows 10 one does. It is written in TerryC and draws
with Anokos's Gfx and window system, like the rest of FdeFa.

![Task Monitor on the FdeFa desktop](docs/screenshots/desktop.png)

| Processes | Performance |
| --- | --- |
| ![Processes](docs/screenshots/tab0-processes.png) | ![Performance](docs/screenshots/tab1-performance.png) |
| **Details** | **One graph per core** |
| ![Details](docs/screenshots/tab4-details.png) | ![CPU per core](docs/screenshots/perf-cores.png) |

## What it does

- **Processes.** Apps (tasks that own a window), background processes and Anokos processes
  (kernel, Seth, Window Server, FdeFa, ...) in groups, with status, CPU and memory. The CPU and
  memory cells are shaded like a heat map, and the totals sit above the column names. An app
  expands to its windows. Click a column to sort.
- **Performance.** CPU, memory, disk and each network interface in a list with small graphs; the
  chosen one gets a 60-second graph and its numbers (utilization, speed, processes, up time,
  cores; in use, available, cached; read and write speed; send and receive). Right click the CPU
  graph or use View to show one graph per core.
- **Startup.** The desktop environments in the image; Enable makes one start at boot, Disable
  boots to the terminal.
- **Users.** The user and the CPU and memory of their processes.
- **Details.** Every task, the idle tasks included: name, PID, status, core, CPU, CPU time,
  memory in use and allocated, title. Sorted by any column.
- **Actions.** End task, End process tree, Suspend and Resume, Switch to, Minimize and Maximize
  a window, Go to details, Properties. Ending or suspending an Anokos process asks first; the
  kernel, the Seth tasks, the idle tasks and the Window Server can't be ended.
- **File, Run new task.** Opens a folder or a file, or runs a TerryC command in a new Terminal
  window.
- **Options and View.** Always on top, Minimize on use, update speed (high, normal, low,
  paused), Refresh now (F5), Group by type, Expand and Collapse all, Fewer details.
- **Opening it.** Ctrl+Shift+Esc, the start menu, or right click on the empty part of the
  taskbar. It only runs once: opening it again brings it to the front.

Keys: Ctrl+Tab and Ctrl+Shift+Tab change tabs; arrows, Page Up/Down, Home and End move; Left and
Right collapse and expand; Enter opens or switches to; Delete ends the task; F5 refreshes.

## How it measures CPU

The Anokos kernel counts each core's timer ticks (1000 a second) and the ticks that found the
core idle, which gives the load of each core but not of each task. Task Monitor hooks the timer
interrupt (`CCPU.profiler_timer_irq`, the profiler's hook) on every core and counts the ticks of
the task that was running. A task waiting in `Yield`, `Sleep` or for a message has `TASKf_IDLE`
set; its ticks count as idle, the same as the kernel's `idle_pt_hits`.

The hook writes into two tables per core. FdeFa's window server calls `TmTick` every frame;
every 250 ms it switches each core to its other table and adds up the first one, so the
interrupt never waits for a lock. The hook goes on when FdeFa starts and comes off when it
stops, so CPU time counts from the start of the desktop. While `Prof` runs, it has the hook and
the per-task numbers of that core stop; the totals are still right.

Memory comes from the kernel's code and data block pools and `TaskMemUsed`/`TaskMemAlloced`,
disk from the block device counters (`blkdev.read_cnt`, `write_cnt`) and network from each
interface's byte counters.

## Files

| Path | What |
| --- | --- |
| `src/Load.TC` | compiles Task Monitor; FdeFa's `Load.TC` includes it |
| `src/TmDefs.TC` | definitions, globals, number formatting |
| `src/TmHook.TC` | the timer hook and the CPU time of each task |
| `src/TmData.TC` | snapshots of the tasks, CPU, memory, disk and network; the graphs' history |
| `src/TmDraw.TC` | menu bar, tabs, status bar, buttons and graphs |
| `src/TmList.TC` | the Processes, Users, Details and Startup lists |
| `src/TmPerf.TC` | the Performance page |
| `src/TmMain.TC` | actions, menus, Run new task, input and `FdeTaskMonNew` |
| `icons/TaskMonitor*.GFX` | the icon, 16 to 96 pixels, made by `tools/make_icons.py` |
| `tools/install.py` | puts Task Monitor into an Anokos checkout |
| `tools/test_qemu.py`, `tools/TmTest.TC` | boots Anokos in QEMU and goes through Task Monitor |

## Installing it in Anokos

Task Monitor goes in `src/DesktopEnvironments/FdeFa/TaskMonitor` of an Anokos checkout that has
FdeFa:

```sh
python tools/install.py --anokos ../Anokos           # copy the files and add the hooks
python tools/install.py --anokos ../Anokos --check   # only say what would change
```

Besides copying `src/` and the icons, it makes these small changes, each once (it finds them by
the text around them and reads and writes the files as bytes):

- `FdeFa/Load.TC` includes `TaskMonitor/Load` after `FdeWifi`;
- `FdeFa/FdeDefs.TC` adds the app `FDA_TASKMON` (icon and name, for taskbar grouping);
- `FdeFa/FdeApps.TC` starts it from `FdeAppRun`;
- `FdeFa/FdeBar.TC` adds it to the start menu and to a menu on the taskbar's empty part;
- `FdeFa/FdeMain.TC` calls `TmTick` from the window server tick, opens Task Monitor on
  `WND_CMD_TASKS` and takes the hook off when FdeFa stops;
- `Anokos/Wnd` defines `WND_CMD_TASKS` and sends it on Ctrl+Shift+Esc.

All of this is JIT-compiled at boot, so the kernel doesn't need rebuilding: build the image and
run it.

```sh
cd ../Anokos
python tools/anokos_build.py image
python tools/anokos_build.py run
```

## Testing

`tools/test_qemu.py` builds an ISO from an Anokos checkout with Task Monitor installed, adds
`tools/TmTest.TC` to the end of start-up, boots it in QEMU (two cores) and saves a screenshot at
each step: every tab, the Memory page, the View menu, the per-core graphs, the context menu, an
expanded app, End task on a CPU burner, Run new task, Fewer details, Ctrl+Shift+Esc, the start
menu and the taskbar menu. Use a copy of the Anokos tree if you don't want its `build/` used.

```sh
python tools/test_qemu.py --anokos ../Anokos-copy --out shots
```

## Icon

`tools/make_icons.py` draws the icon with Anokos's `tools/fdefa_art.py`, so it matches FdeFa's
Computer icon: an Aero monitor with a Windows 7 Task Manager screen. It needs numpy and Pillow.

```sh
python tools/make_icons.py --anokos ../Anokos --preview
```

![Icon sizes](docs/icon-preview.png)

## Known limits

- Per-task CPU needs the profiler hook; while `Prof` holds it, that core's tasks show 0.
- Disk numbers come from the ATA driver's counters; other storage drivers don't count yet.
- There are no per-process disk or network columns, no App history and no Services page: Anokos
  doesn't keep that information.
- Anokos tasks can't change core or priority, so there is no affinity or priority setting.

## License

GPL-2.0, like Anokos (see [LICENSE](LICENSE)). This was written with AI (Claude) at the direction
of the Anokos maintainer.
