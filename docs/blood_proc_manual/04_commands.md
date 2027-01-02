# The commands

**`hproc` is the server and the command line in one. The words are those of `hero_proc`.**

86 commands were given to both apps, and their output, errors and exit codes compared. They work without `hero_router` too.

## A first round

```bash
hproc service add weather --description "the weather page"
hproc service add-job weather main --exec "while true; do echo tick; sleep 1; done"
hproc service start weather
hproc service list
hproc service logs weather -n 2
hproc service why weather
hproc job submit greet --exec "echo hi"
hproc job submit later --exec "echo hi" --at +2h
hproc job list
hproc service remove weather
```

A process that you add with `add-job` is tried ten times, with a longer wait each time. `--max-restarts` and `--restart-delay` change that.

## Services and jobs

These ask the service that runs.

| Group | Commands |
|---|---|
| `service` | `list`, `status`, `start`, `stop`, `restart`, `kill`, `add`, `add-job`, `ps`, `remove`, `logs`, `why`, `tree`, `reset-failed` |
| `job` | `list`, `get`, `create`, `submit`, `delete`, `status`, `logs`, `retry`, `cancel` |
| `run` | `list`, `get`, `logs`, `stats`, `delete` |
| `log` | `query`, `find`, `prune`, `export` |
| `ssh` | `key`, `hosts`, `forget`, `test`, `exec`, `copy`, `tunnel` |
| `system` | `ping`, `health`, `stats`, `shutdown`, `reset`, `wipe`, `demo`, `schedules` |
| `debug` | `state`, `procs` |
| alone | `attach` for the terminal of a service, `completion` for your shell |

Each has `--help`. All take `--format json` (only those that show something), `--output FILE`, `--quiet` and `--socket PATH`.

> `hproc system wipe` kills all and empties all, and does not ask first.

## The app itself

These are the same in every Hero app in Blood.

| Command | What it does |
|---|---|
| `hproc --server` | runs the server here, in the foreground |
| `hproc --start`, `--stop`, `--restart` | under `hero_proc`; in `screen` when that does not answer, or when you add `--screen` to a start |
| `hproc --status` | does it run? Exit code 0 is yes, 3 is no |
| `hproc --health` | asks the running service |
| `hproc --logs -n 200 -f` | its last lines, and what follows |
| `hproc --list` | all that runs of this app |
| `hproc --register` | tells `hero_proc` how to run it, and starts nothing |
| `hproc --delete` | stops it and takes it out of `hero_proc`. Data and app stay |
| `hproc --version`, `--info` | who it is |
| `hproc --meta` | which schemas and screens are in the app, as JSON |

`--status`, `--list`, `--health`, `--version` and `--info` also take `--json`. A wrong command ends with exit code 2.

## A new version, and systemd

| Command | What it does |
|---|---|
| `hproc --upgrade` | the server that runs goes on as this app, with the same pid. All services run on |
| `hproc --upgrade=NAME` | the same for the server NAME: it goes on as the app that is installed in its place |
| `hproc update` | brings new versions of the services and apps that are here from the build master, and restarts the services. `--look` only says what is new, and what stays behind, `--all` and `hproc update NAME` also take apps that were built here |
| `hproc update on`, `hproc update off` | the look every five minutes, on or off |
| `hproc --try-rows=FILE` | whether this app can go on with these rows. FILE must be a copy: it can be changed. `--upgrade` asks this by itself |
| `hproc --print-systemd-unit` | shows a unit for `systemd`. `=system` or `=user` says for whom |
| `hproc --install-service` | writes that unit, enables it and starts it. When the server runs already, it goes on as it is, and `systemd` starts it from the next start of the machine on |

## Otherwise than `hero_proc`

- No `tui`: the [screens](05_screens.md) take its place.
- No `--public`: an app in Blood has no door to the network of its own. `hero_router` is the door.
- `--db-path` is not there: `PATH_VAR` says where all data is. `--socket` is only for commands, not for the server.
- `--log-level` is accepted and changes nothing, as in Rust.
