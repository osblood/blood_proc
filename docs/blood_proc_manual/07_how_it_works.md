# How it works

**One task has all the processes. Everything else only changes a row, and rings a bell.**

<!-- mdbooklet:image width="100%" align="center" caption="Figure 10: Internal task architecture of Blood Proc — one keeper task owns all processes while handlers mutate SQLite rows and signal it." -->
![The tasks inside the app](svg/03_inside.svg)

A call that starts a job writes a row, and that is all. The keeper hears the bell, sees the row, and starts the process. When a job is over, the keeper writes how it ended. Because no other task touches a process that runs, except to send it a signal, two calls at the same moment cannot start the same thing twice.

A call that writes is one transaction: all of it happens, or nothing. Calls that wait for minutes, such as a stop, write their rows in steps instead, so nobody waits for them.

## All that is in it

```mindmap
# Blood Proc
- Services
  - Ordered startup & stop
  - Health probes & auto-restart
  - Zero-downtime handover
- Jobs & Runs
  - One-shot & scheduled (cron)
  - Multi-job DAG pipelines
  - Retries & timeouts
- Logs
  - Per-source daily files
  - Live streaming & search
- Terminals & PTY
  - Persistent named shells
  - Remote multi-viewer PTY
- SSH & Remote
  - Managed keys & known hosts
  - Remote exec, copy & tunnels
- System
  - In-place supervisor upgrade
  - Machine CPU, RAM & disk health
```

## The life of a service

<!-- mdbooklet:image width="100%" align="center" caption="Figure 11: Service lifecycle from dependency resolution and secret fetch through health probes and restart policies." -->
![The life of a service](svg/02_service_life.svg)

When you ask for a start, first all that it `requires` is started, and waited for. Then for each of its processes:

1. the secrets that it declares are asked from `hero_router`. At the start of a machine the router may be late, so it is asked again for up to a minute. A secret that is not set stops the start, and the error names it;
2. what `kill_other` names is ended. Container programs that hold a port, such as `podman` and `dockerd`, are left alone;
3. old sockets on which nobody answers are removed;
4. the process starts, in a group of its own.

## When is it ready?

The strongest proof that the service declares is the one that counts:

| It declares | Ready when |
|---|---|
| `require_ready` | the file `.ready` stands in its socket folder |
| a probe | the probe went well once |
| sockets | all of them take a connection |
| nothing | it ran for one second |

## When is it sick?

Every five seconds it is looked at. When its probe fails three times in a row (you can say another number), or a socket that was there is gone for three looks, it gets its stop signal, and its `retry_policy` starts it again. In the first 15 seconds nothing counts against it; `start_period_ms` changes that.

## Who is that process?

A system gives a pid out again. So with each pid stands the moment at which the process began, in ticks since the boot (on macOS, in seconds since 1970, as hero_proc keeps it there too). Only when both are right is it the same process. A clock that is set does not change that.

## New versions come by themselves

Every five minutes the schedule `hproc_update` runs `hproc update --auto`. For each service that runs here, and each app that is installed, it asks the build master whether there is a newer build of its app, at the quality level of this Hero.

- The level is the setting `HERO_QUALITY_LEVEL` of `hero_router`: `development` (also when it is not set), `integration` or `main`. When the router does not answer, nothing is changed.
- `hproc` goes first, in place, then `hrouter`, then the rest. Only an app that is new is restarted.
- A download is checked against its checksum and has to start once before it gets its place.
- An app that does not run or is not well after its update is put back, and that build is not taken again. The next one is.
- An app that somebody built here follows the build master again by itself, once all that is in it was pushed and built there. One with work that is not pushed is left alone, and `hproc update --look` names it. `hproc update NAME` takes the one of the build master all the same.
- Which apps are ours, the build master says. A new one needs no change here.
- A window that is open for a test is left as it is.

To stop it: `hproc update off` or the setting `HERO_AUTO_UPDATE` = `off` for the whole Hero, and `<REPOSITORY>_UPDATE` = `manual`, such as `BLOOD_PLANNER_UPDATE`, for one app.

## An upgrade in place

<!-- mdbooklet:image width="100%" align="center" caption="Figure 12: Zero-downtime in-place supervisor upgrade verifying the new binary and database compatibility before exec handover." -->
![An upgrade in place](svg/04_upgrade.svg)

`system.upgrade` lets the app that is installed now take the place of the one that runs. The pid stays, the services run on, and their pipes are handed over, so their lines go on in the log. Terminals that are open do end.

There is no way back by itself after the change, so two questions come first:

1. **Does the new app start?** It must say its version within 20 seconds.
2. **Can it go on with the rows?** It gets a whole copy of the database, brings the tables up to date in it and reads every row. The copy has the rights `600` and is removed afterwards.

When one of them fails, `upgrade` says why and nothing is touched. Why this matters: an app that cannot read the rows ends, and under `systemd` all services end with it. An app that does not know the second question, such as the one in Rust, goes on without it. A database of more than 128 MB cannot be copied this way, and is refused too.

## A restart of a service that nobody notices

With `handover: true`, `service_restart_handover` starts the new process beside the old one. It gets `HERO_SOCKET_SUFFIX=.next` and listens on `<socket>.next`. When it answers, its socket is moved over the old one, and half a second later the old process is stopped. When this cannot be done, it is a plain stop and start.

## The variables of a process

Later ones win:

1. the environment of the supervisor;
2. `env_defaults`;
3. the secrets that the service declares;
4. `env`, with the inputs as `HERO_INPUT_...`.

A job without a service gets no secrets.

## What is kept, and how long

| What | How long |
|---|---|
| Runs that went well | one hour |
| Runs that did not | one day |
| Jobs that ended | two days, and at most 2,000 in all |
| What is archived | seven days |
| Logs | seven days |

More than 2,000 jobs that wait or run are refused.
