# First start

**Open the Processes app in `hnav` to inspect and control your Hero in five minutes, or build and try `hproc` beside the Rust `hero_proc` with its own socket and database.**

## Five-minute walkthrough

If a Hero supervisor is already running on your machine, you can open its live screens immediately with Hero Navigator (`hnav`) — no separate web server or browser setup is needed.

### 1. Open Processes in `hnav`

Launch the Processes happ directly from the repository (or pick **Processes** from the Hero Navigator app launcher):

```bash
hnav --app services/hero_proc/happs2/proc
```

The **Overview** screen opens first. At a glance it shows how many services are running versus down, how many jobs are active or failed, any service that needs attention (with one-click **Why?** and **Start** buttons), and recent failed jobs. Press `⌘K` at any time to jump straight to any service, job, run, or schedule.

<!-- mdbooklet:image width="100%" align="center" caption="Figure 2: Processes Overview in Hero Navigator (hnav) showing live service counts, a failed service with direct Why? and Start actions, and recent job activity." -->
![Processes Overview in hnav](img/01_overview.png)

### 2. Start, stop, and restart services

Click **Services** in the left sidebar to see every managed daemon with its state (`running`, `failed`, `inactive`), desired state, class, process count, restarts, and uptime.

- Filter by state pill (**All**, **Running**, **Failed**, **Waiting**, **Stopped**) or type in the search box.
- Tick checkboxes to start, stop, or restart multiple services at once, or open a service row to inspect its processes, dependencies, logs, and exact block reason (**Why?**).

<!-- mdbooklet:image width="100%" align="center" caption="Figure 3: Services list in hnav with state filters, restart counts, uptime, bulk selection checkboxes, and quick action menus." -->
![Services list in hnav](img/02_services.png)

From the command line, the same daily operations take one line:

```bash
hproc service list
hproc service restart weather
hproc service why weather
```

### 3. Run a job and check its exit code

Click **New job** in the top-right corner (or switch to **Jobs** in the sidebar) to run a one-shot command or inspect completed and failed jobs. Each row shows its short ID (`sid`), name, owning run or `standalone`, phase, exit code, start time, and duration.

<!-- mdbooklet:image width="100%" align="center" caption="Figure 4: Jobs view in hnav filtering standalone and run-owned jobs by phase, time window, owner, and tag." -->
![Jobs view in hnav](img/03_jobs.png)

To submit and check a one-shot job from the terminal:

```bash
hproc job submit hello --exec "echo hello from blood_proc"
hproc job list
```

To inspect multi-job pipelines (DAGs) with progress bars and retry controls, open **Runs** in the sidebar (see [The screens](05_screens.md)).

### 4. Watch live logs

Click **Logs** in the sidebar to watch every line printed by services, runs, and jobs in one stream. Scope by service, run, job, or source prefix, filter by severity (**All**, **Info+**, **Warn+**, **Error**, **Stderr**) or time window, search inside the buffer, and toggle **Following** or **Wrap**.

<!-- mdbooklet:image width="100%" align="center" caption="Figure 5: Live Logs view in hnav streaming stdout and stderr across services and jobs with level, time, scope, and text filters." -->
![Live Logs view in hnav](img/05_logs.png)

From the terminal, tail a single service's logs directly:

```bash
hproc service logs weather -n 50 -f
```

## Build and start `hproc` locally

To build `blood_proc` from source and run it beside the existing `hero_proc`, you need Linux or macOS, `git`, and a checkout of `blood_lib` next to this repository. Blood must be version `0.0.28`; `make setup` installs what is missing.

```bash
make setup        # looks for Blood, the libraries and the tools, and installs what is missing
make build        # target/hproc, for debug
make test         # the unit tests: they need no running service
```

`make install` builds an optimized binary and installs it into `~/hero/bin`. For work on other machines, the host also needs `ssh`, `sftp`, and `ssh-keygen` (`openssh-client`).

```bash
target/hproc --server      # here, in the foreground. Ctrl-C ends it, and all that it runs
```

It prints one line when ready:

```text
blood_proc: serving on /home/you/hero/var/sockets/local/blood_proc/rpc_bin.sock (199 methods)
```

After `make install`, `hproc --start` registers and starts it under the running `hero_proc`, and `hproc --stop` ends it.

> Never name the program file `hero_proc` to try something. Under that name it takes the socket, the database and the logs of the Rust program. See [In the place of the Rust one](10_in_place_of_rust.md).

## Verify with CLI and RPC

```bash
hproc system ping
```

```text
blood_proc daemon is running
```

There are [commands](04_commands.md) for daily work. Programs call its methods. The examples in this manual call them with `hrouter call` (service, domain, method, and JSON parameters):

```bash
hrouter call blood_proc system ping '{}'
```

```text
true
```

```bash
hrouter call blood_proc system info '{}'
```

This returns the version, commit, PID, start time, and executable path of the running supervisor.

## Where its files live

| What | Where |
|---|---|
| Binary RPC socket | `~/hero/var/sockets/local/blood_proc/rpc_bin.sock` |
| JSON-RPC over HTTP socket (for older clients) | `rpc.sock` beside `rpc_bin.sock` |
| Services, jobs, runs, schedules, keys | `~/hero/var/blood_proc/blood_proc.sqlite` |
| Logs | `~/hero/var/blood_proc/logs/`, one folder per source, one file per day |
| PID files of `singleton` processes | `~/hero/var/blood_proc/proc/` |
| SSH keys and known hosts | `~/hero/var/blood_proc/ssh/` |

Setting `PATH_VAR` in the environment relocates `~/hero/var`.
