# In the place of the Rust one

**It can take over from `hero_proc` while all services run on, and give back the same way.** On the first Hero that was done on 30 December 2026: 20 services ran on, each under its own pid.

## Two ways to stand

| The program file is called | It is | Data |
|---|---|---|
| `hproc`, or anything else | the service `blood_proc`, beside the Rust one | `~/hero/var/blood_proc/` |
| `hero_proc` | the service `hero_proc`, **in the place of** the Rust one | `~/hero/var/hero_proc.db` and its logs |

The tables, the log files and the text with which running processes are handed over have the same form. So one can follow the other.

## Change places

```bash
make take-over      # ours becomes hero_proc
make give-back      # the Rust program comes back
```

`take-over` first puts the Rust program and a copy of its database in `~/hero/var/hero_proc_rust/`. Then ours must read a copy of the rows; when it cannot, nothing changes. Then it puts ours in `~/hero/bin/hero_proc`, and asks the running supervisor to go on as the program that is installed now. The process keeps its pid and all services run on. Terminals that are open end.

`give-back` does the same the other way, on the rows as they are then. The copy of the database is only for when something is broken.

## What was tried

- In a container, Rust to Blood, Blood to Blood, and back to Rust. Each time all processes kept their pid, their output was heard, and a job that ran went on. `lab` could ask ours, and so could a program over HTTP.
- A copy of a real database of 31 services, read by both. Runs, jobs, keys, hosts and schedules were the same, byte for byte. The services were the same but for their state, because their programs were not in the container.

## What to know before

- **Programs that call `hero_proc` over HTTP on `rpc.sock` go on working**, such as `lab`, `hlab` and `hero_system_sal`. Each answer closes its connection. Older forms of a call are understood as in Rust: `name` for `sid`, actions, times in milliseconds, fields it does not know. Live streams are not there: `hero_router` has them.
- A supervisor in Rust from before `system.upgrade` cannot be asked to change. Stop it and start ours.
- A database from before December 2026 may be refused. Ours then says so and changes nothing. Start the Rust program of December 2026 once with it: that converts it.
- The box needs `openssh-client` for work on other machines.
