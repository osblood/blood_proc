# What it is

**Blood Proc starts the other apps of a Hero, and keeps them running.** When one falls over, it starts it again. It also does work by the clock, and keeps what all of them print. The app is called `hproc`.

> **Part of Hero OS.** [Hero OS](https://bloodos.twin.tf/hero-os/) is all our apps together: one place to work for people and agents, on a machine that is yours. `hproc` is one of them. It keeps all the others running.

## Why we made it

A Hero is a machine, or an account on one, with many small services. Your mail, your planner and your website are such services. Somebody has to start them in the right order, start them again when they fall at three in the night, and remember what they said. Nobody should have to sit beside a machine for that.

In Hero OS an app in Rust did this, `hero_proc`. Blood Proc does the same work, with the same methods and the same data, written in the language Blood. So it can take the place of the other one while your services run on.

## What it does

| Thing | What it is | Example |
|---|---|---|
| Service | A program that must always run. It has a name, processes, and other services that it needs | the website, the database |
| Job | A script or program that runs once and ends with an exit code | make a backup |
| Run | A group of jobs, side by side or one after the other | build, then test, then copy |
| Schedule | A job by the clock | every night at three |
| Log | What all of them print, line by line | the errors of the last hour |
| Terminal | A shell that stays open, also when nobody looks | |
| SSH key | The key for work on other machines | |

A service is made of processes, and each start of a process is a job. So there is one way to look at everything that runs: its state, its exit code, its log.

<!-- mdbooklet:image width="100%" align="center" caption="The services of a Hero, in the Navigator" -->
![The list of services in the window of Blood Proc](img/02_services.png)

It is not a workflow engine: branches, loops and typed calls belong to `hero_reflex`. It keeps no secrets either: those are in `hero_router`.

## How it fits together

<!-- mdbooklet:image width="100%" align="center" caption="Figure 1: Who calls Blood Proc, what it stores, and what runs under it." -->
![Who calls Blood Proc, and what it has under it](svg/01_overview.svg)

1. Apps on the same machine call it straight, over its socket. People and agents from elsewhere come through the router, which says who they are.
2. It writes what should run in one SQLite file, and then starts it. So after a restart it still knows.
3. What the processes print goes to log files, one for each source and day.
4. When a service needs a secret, it asks the router for it at each start, and gives it to that process only.
5. A job for another machine goes there over ssh, or through the router to the Blood Proc of another Hero.

More in [How it works](07_how_it_works.md).

## What makes it different

- **Order.** A service starts when what it requires is ready, and not only started. When that stops, those that need it stop first.
- **It looks whether a service still answers.** A process that runs but says nothing is started again too, as often as you allow.
- **It can be replaced while all runs on.** A new version takes the place of the old one, under the same process number. Before that it must show that it starts, and that it can read the data.
- **Work elsewhere is the same as work here.** A job on another machine has a log, a time limit and an exit code like any other.
- **People, scripts and agents use the same methods.** What a window can do, a program can do.

It is not better in all. The Rust one reads a single job faster, and uses less memory after much work: 24 MB against 52, a minute after the same load with 30 services. Lists, logs and many jobs at once are faster here. [All numbers](12_speed.md).

## How far it is

State of 30 December 2026.

- **It does the work on our first Hero since that day.** 20 services ran on while it took over. It can also [run beside the Rust one, and give the work back](10_in_place_of_rust.md).
- **All is written:** 199 methods in 6 domains, the command line, and [two screens](05_screens.md). In 424 cases its answers were [the same as those of the Rust app](11_comparison.md), but for three small differences that we know.
- **Tested:** a crash, a reboot, and an upgrade while services run.
- **Look out with SSH keys:** they are not encrypted on the disk. Read [Security](09_security.md) before you store one.
- **Never tried:** a job at a second machine through the router (only with this Hero as the other one), and whether notices to the admins arrive.

## Where to go

| You want to | Read |
|---|---|
| start it, and see it in five minutes | [First start](02_first_start.md) |
| do one thing, such as a backup each night | [Recipes](03_recipes.md) |
| use the command line, or the screens | [Commands](04_commands.md), [The screens](05_screens.md) |
| call it from a program | [Methods](06_methods.md), [Schemas](15_schemas.md) |
| know when a service is ready, or sick | [How it works](07_how_it_works.md) |
| work on another machine | [Work on other machines](08_other_machines.md) |
| know who may do what | [Security](09_security.md) |
| put it in the place of the Rust one | [In the place of the Rust one](10_in_place_of_rust.md), [Compared](11_comparison.md) |
| repair something | [When it does not work](13_trouble.md) |
