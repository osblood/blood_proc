# The screens

**Two happs ship inside `hproc`: Processes and Terminal. Hero Navigator (`hnav`) opens them directly — nothing extra needs to be installed.**

There is no terminal dashboard (`tui`): these native GPU screens replace it, with both light and dark themes and a global `⌘K` search bar across services, jobs, runs, and schedules.

## Processes screens at a glance

| Screen | What you see and do there |
|---|---|
| **Overview** | KPIs for running/down services and active/failed jobs, services needing attention with **Why?** and **Start** actions |
| **Services** | All services with state, restarts, uptime, and filters; start, stop, or restart one or many ticked rows |
| **Service detail** | One service's processes, logs, dependencies, dependents, raw status, and exact block reason |
| **Edit service** | Full service editor that preserves every contract field, including fields you did not touch |
| **Jobs & job detail** | Search by name, state, owner, time window, and tag; inspect live output, exit code, attempts, and re-run |
| **Runs & run detail** | Multi-job pipelines with visual progress bars, dependency order, stop, restart, and **Retry failed** |
| **Schedules** | Cron and interval schedules in plain words, next run times, enable/disable, and trigger now |
| **Logs** | Unified live stream across every service, run, and job with scope, severity, time, and substring filters |
| **Dependency map** | Visual graph of which services require or depend on which |
| **SSH & tunnels** | Managed SSH keys, trusted known hosts, connection tests, remote execution, and persistent tunnels |
| **Terminals** | Persistent shell sessions that stay open when you switch views, with split panes and signal controls |
| **Health** | Live host CPU, memory, OS processes, disk usage bars, job counts, and rolling CPU/memory graphs |
| **Administration** | Supervisor version, in-place upgrade, restart, cleanup, and wipe controls |

The **Overview**, **Services**, **Jobs**, and **Logs** screens are walked through step by step in [First start](02_first_start.md). The views below cover multi-job runs, persistent terminals, SSH access, and system health.

## Inspecting multi-job runs

Open **Runs** to monitor workflows composed of multiple dependent jobs. Each row shows a proportional pass/fail progress bar, overall phase, start time, and duration. Click any run to see its job graph, read combined logs, or retry only the failed steps.

<!-- mdbooklet:image width="100%" align="center" caption="Figure 6: Runs view in hnav showing succeeded and failed multi-job pipelines with per-run progress bars and cleanup controls." -->
![Runs view in hnav](img/04_runs.png)

## Persistent terminals (PTY)

Open **Terminals** inside Processes (or launch the standalone `terminal` happ) to create named interactive shell sessions such as `ops/shell`. Sessions live inside the supervisor, so closing the window or navigating away leaves your shell running. You can arrange panes in **Grid**, **Side by side**, or **Stacked** layouts, split horizontally or vertically, zoom a pane, send signals, or adjust font size.

<!-- mdbooklet:image width="100%" align="center" caption="Figure 7: Terminals view in hnav hosting a live persistent bash session (ops/shell) with split-pane layout and signal controls." -->
![Persistent Terminals view in hnav](img/06_terminal.png)

## SSH keys, hosts, and tunnels

Open **SSH** to manage the supervisor's isolated SSH identities (`Generate key`, `Import key...`), inspect trusted **Known hosts**, manage persistent **Tunnels**, or run ad-hoc remote commands under **Run on a host**. The **Test a connection** card checks reachability and key authentication against any host before wiring up remote jobs or schedules.

<!-- mdbooklet:image width="100%" align="center" caption="Figure 8: SSH management screen in hnav covering keys, known hosts, tunnels, remote execution, and live connection testing." -->
![SSH management screen in hnav](img/07_ssh.png)

## System health and resource usage

Open **Health** to monitor the host and the supervisor itself. Cards refresh every five seconds while visible, showing CPU percentage, total memory usage, OS process count, managed services, supervisor RSS, total memory consumed by managed services, load averages, disk capacity bars, active job counters, and live CPU and memory trend charts.

<!-- mdbooklet:image width="100%" align="center" caption="Figure 9: System Health view in hnav showing host CPU, memory, disk usage bars, job counters, and live 5-second rolling CPU/memory charts." -->
![System Health view in hnav](img/08_system.png)

## What the screens do not do

- Files cannot be pasted or dropped into a terminal pane.
- Multiple terminals cannot be ticked in bulk.
- A job cannot be added to an already-existing run from the UI (the RPC method `run_job_add` supports this).
- Secrets live in `hero_router` and are edited from its own screen.

## For contributors editing the screens

The Blood Proc screens live in `services/hero_proc/happs2/`. Validate changes with `hnav --check services/hero_proc/happs2/proc` and run automated UI tests with `integration_test/run.sh happ`.

`services/hero_proc/happs/` holds the unmodified copy from the Rust `hero_proc` repository (for the Rust Navigator). Its editors drop fields such as `args`, `env_defaults`, `retry_policy`, and `target` on save; the screens in `happs2/` preserve every field cleanly.
