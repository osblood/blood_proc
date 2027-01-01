# What it is

**One app that starts the other apps of a Hero, and keeps them running.**

> **Part of Hero OS.** [Hero OS](https://bloodos.twin.tf/hero-os/) is all our apps together: one place to work for people and agents, on a machine that is yours. `hproc` is one of them. It keeps all the others running.

A Hero is a machine, or an account on one, with many small services. Something has to start them in the right order, start them again when they fall over, run work at night, and keep what they all print. In Hero OS that is `hero_proc`, an app in Rust. Blood Proc does the same work, written in the language Blood. Its app is called `hproc`.

<!-- mdbooklet:image width="100%" align="center" caption="Figure 1: Who calls Blood Proc, what it stores, and what runs under it." -->
![Who calls Blood Proc, and what it has under it](svg/01_overview.svg)

## The things it knows

| Thing | What it is | Example |
|---|---|---|
| Service | A program that must always run. It has a name, processes, and other services that it needs | the website, the database |
| Job | A script or program that runs once and ends with an exit code | make a backup |
| Run | A group of jobs, side by side or one after the other | build, then test, then copy |
| Schedule | A job by the clock | every night at three |
| Log | What all of them print, line by line | |
| Terminal | A shell that stays open, also when nobody looks | |
| SSH key | The key for work on other machines | |

A service is made of processes, and each start of a process is a job. So there is one way to look at everything that runs: its state, its exit code, its log.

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

## What it is good for

- **Order.** A service starts when what it requires is ready. When that stops, those that need it stop first.
- **Repair.** A process that ends, or that no longer answers, is started again, as often as you allow.
- **Memory.** Services, jobs and logs are on the disk. After a restart it knows what should run.
- **Work elsewhere.** The same job can run on another machine over ssh.
- **Upgrades without a stop.** A new version takes the place of the old one while the services run on.

It is not a workflow engine: branches, loops and typed calls belong to `hero_reflex`. It keeps no secrets: `hero_router` has them, and Blood Proc asks for them when it starts a service that needs them.

<!-- mdbooklet:page-break -->

## Where it stands

State of 30 December 2026. **On the first Hero it does the work since that day.** It can also run beside the Rust one, as a service of its own, `blood_proc`, with its own socket and data. It can [take its place](10_in_place_of_rust.md), and give it back.

| Part | State |
|---|---|
| The API: 199 methods in 6 domains | all written |
| Services, jobs, runs, schedules, logs, live streams, terminals, ssh, the command line | [compared with the Rust app](11_comparison.md), answer by answer |
| Upgrade in place, crash, reboot, wipe | tested in `integration_test/life.py` |
| In the place of the Rust one, and back | tested in a container, and its database on a copy of a real one |
| Jobs at another node, through the router | tested with this Hero as the other node; not between two machines |
| Screens | [two happs](05_screens.md), opened and clicked by a test |
| Speed | [measured beside the Rust one](12_speed.md) |
| Notices to the admins | written; that they arrive at `hero_communicator` is **not tested** |
