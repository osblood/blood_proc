# Blood Proc

**It keeps the services of a Hero running, runs jobs, and holds what they print.** It is `hero_proc`, written again in the language Blood. The program is `hproc`, the service is `blood_proc`.

![Who calls Blood Proc, and what it has under it](docs/blood_proc_manual/svg/01_overview.svg)

> **It runs beside the Rust `hero_proc`**, with a socket and data of its own. It can take its place while all services run on, and give it back: `make take-over`, `make give-back`. On the first Hero it does the work since 30 December 2026.

## Why one wants it

- Services start in the right order, and start again when they fall over or no longer answer.
- Jobs run once, by the clock, side by side, or on another machine over ssh, each with a log and an exit code.
- The supervisor itself can be replaced while the services run on.
- It has the same contract as the Rust one: the same methods, tables and log files.
- It is a quarter of the size, and lists, log searches and many jobs at once are faster: [measured](docs/blood_proc_manual/12_speed.md).

## Quick start

Linux or macOS, with [blood_lib](https://forge.ourworld.tf/blood_code/blood_lib) next to this checkout.

```bash
make setup                   # installs Blood 0.0.28 and the libraries, when they are missing
make build                   # target/hproc
target/hproc --server        # here, in the foreground; Ctrl-C ends it and all that it runs
```

In another terminal:

```bash
target/hproc service add weather
target/hproc service add-job weather main --exec "while true; do echo tick; sleep 1; done"
target/hproc service start weather
target/hproc service list
target/hproc service logs weather -n 5
target/hproc service remove weather
```

Do not name the program file `hero_proc`: under that name it takes the socket and the database of the Rust one.

## The commands one needs most

| Command | |
|---|---|
| `hproc service list`, `start`, `stop`, `logs`, `why` | the services that it keeps |
| `hproc job submit NAME --exec "..."` | run something once; `--at +2h` for later |
| `hproc --start`, `--stop`, `--restart` | under `hero_proc`, or in `screen` |
| `hproc --status` | exit code 0: it runs, 3: it does not |
| `hproc --logs -n 200 -f` | its last lines, and what follows |
| `hproc --help` | all of them |

All of them are in [the manual](docs/blood_proc_manual/04_commands.md). Programs use the [methods](docs/blood_proc_manual/06_methods.md), as the [recipes](docs/blood_proc_manual/03_recipes.md) show.

## How far it is

State of 30 December 2026.

| | |
|---|---|
| All written | 199 methods in 6 domains, the command line, the screens |
| The same answers as the Rust one | services, jobs, runs, schedules, logs, live streams, terminals, ssh, 86 commands: [part by part](docs/blood_proc_manual/11_comparison.md) |
| Tested | upgrade in place, reboot, crash, wipe; Rust to Blood and back in a container; reading a copy of a real database |
| Not tested | that notices arrive at `hero_communicator`; a job at a second machine through the router; `systemd` starting the unit |
| Slower or heavier than Rust | reading one job, writing a log line, memory after much work |
| Left out on purpose | the command `tui` (there are screens), `--public`, live streams on its HTTP socket |

## The manual

[As one file, for the browser](ebook/blood-proc-manual-ebook.html), or [page by page](docs/blood_proc_manual/01_what_it_is.md). `make manual` builds it.

## The folders

| Folder | What |
|---|---|
| `services/hero_proc/` | the contract and the screens, a copy of those of `hero_proc`. They go in the program |
| `server/` | the program: the keeper, the calls, the rows |
| `lib/` | our own libraries for it: `process`, `job_rules`, `log_files`, `redact`, `health_probe`, `tty`, `ssh`, `words`. The others there come from `blood_lib` |
| `compatibility_test/` | the same work at the Rust and the Blood program, and what differs |
| `scripts/` | `keep_rows.py`: a whole copy of a database in use, for `make take-over` |
| `integration_test/` | its life (upgrade, reboot, crash, wipe), its screens, changing places with Rust, and the speed |
| `docs/`, `ebook/` | the manual |

## Build and test

| Target | |
|---|---|
| `make build`, `make release` | for debug, or optimized |
| `make install` | optimized, and put in `~/hero/bin` |
| `make run` | installs it and restarts it |
| `make test` | the unit tests; they need no running service |
| `make check` | what must be good before a push |
| `make contract` | takes the contract again from `../hero_proc` |
| `make take-over`, `make give-back` | [in the place of the Rust one](docs/blood_proc_manual/10_in_place_of_rust.md), and back |
| `make performance` | Rust and Blood in turn, in containers |

`compatibility_test/run.sh` does the same work at both programs; name parts to do only those: `run.sh jobs ssh`. Where `hero_proc` is Blood already it compares Blood with Blood: only the part `http_box` has the Rust one with it, in a container. It needs both programs running, `../blood_router/target/hrouter`, and `podman` for `ssh`. In `hero_proc` it only makes and deletes things named `test_...`.

`integration_test/run.sh` tests ours alone. Its part `life` ends and wipes the service `blood_proc`: not for one with data that you want to keep.

## Licence

Apache License 2.0, copyright 2026 Incubaid NV, Belgium: [LICENSE](LICENSE), [NOTICE](NOTICE). What the program holds of others: [THIRD_PARTY.md](THIRD_PARTY.md).

The website: [bloodos.twin.tf](https://bloodos.twin.tf/). All repos: [blood_home](https://forge.ourworld.tf/blood_code/blood_home).
