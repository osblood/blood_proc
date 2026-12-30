# The screens

**Two happs come with the program: Processes, and Terminal. Hero Navigator shows them; nothing has to be installed.**

They are for the Navigator in Blood, `hnav`. There is no dashboard in the terminal (`tui`): the screens take its place.

## Processes

| Screen | What you see and do there |
|---|---|
| Overview | what fails, what runs, how busy the machine is |
| Services | all services with state, memory and restarts. Start, stop and restart one, or many that you tick |
| Service | one service: its processes, its log, what it needs and who needs it, and **why** it does not start |
| Edit a service | everything the contract knows of a service, also what you did not touch: that is kept |
| Jobs, and a job | find by name, state and tag; its output live, its exit code, its attempts; run it again |
| Runs, and a run | the jobs of a run and in which order; stop, start again, retry what failed |
| New job, new run | with interpreter, variables, time limit, attempts and place |
| Schedules, and a schedule | the clock in words, the next times, start one now |
| Logs | all lines, by source, level and text, live |
| Dependencies | who needs whom, as a drawing |
| Machine | processor, memory, disks and network, and which service uses most |
| Remote, SSH, tunnels | keys, known hosts, try a machine, open and close tunnels |
| Admin | version, upgrade in place, restart, clean up, wipe |

The search field in the head finds services, jobs, runs and schedules together. All screens have a light and a dark look.

## Terminal

The terminals that are open, by name and folder. Open one, type in it, split it, rename it, close it. It stays open when you leave the screen.

## What the screens do not do

- Files cannot be pasted or dropped into a terminal.
- More terminals cannot be ticked at once.
- A job cannot be added to a run that exists. The method `run_job_add` can.
- Secrets are kept by `hero_router`, and have their screen there.

## For who changes them

The files are in `services/hero_proc/happs2/`. `hnav --check services/hero_proc/happs2/proc` checks them, `integration_test/run.sh happ` opens them and clicks.

`services/hero_proc/happs/` is the copy of the Rust program's own happs, for the Navigator in Rust. Its editors lose fields when they save a service, a job or a schedule (such as `args`, `env_defaults`, `retry_policy` and `target`). Ours in `happs2/` do not.
