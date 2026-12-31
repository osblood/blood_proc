# How fast it is

**Faster than the Rust one with lists, logs and many jobs at once. Slower when one job is read, and it uses more memory.**

Measured on 30 December 2026, Rust and Blood in turn (Rust, Blood, Blood, Rust), each in a container of its own on the same four processors. Each had 30 services and at first 500 old jobs. All calls went through the same `hero_router`. Not one of the answers was wrong.

## Calls and jobs

| What | At once | A second: Rust | Blood | Processor time each, ms: Rust | Blood |
|---|---|---|---|---|---|
| ping | 1 | 14,184 | 13,511 | 0.02 | 0.09 |
| ping | 32 | 66,086 | 65,742 | 0.02 | 0.04 |
| read one job | 8 | **7,894** | 3,302 | 0.48 | 0.43 |
| list 100 jobs | 8 | 345 | **702** | 10.85 | 2.67 |
| state of all 30 services | 8 | 303 | **574** | 12.10 | 1.96 |
| write a log line | 8 | **37,453** | 27,686 | 0.07 | 0.10 |
| find 100 log lines | 8 | 876 | **12,015** | 4.38 | 0.20 |
| a job from start to end | 1 | 167 | 238 | 6.56 | 3.23 |
| a job from start to end | 16 | 170 | **697** | 13.72 | 4.65 |

The numbers are the middle of two rounds. Other work on the machine disturbs them: in a measurement half an hour before, Rust did 242 and 226 jobs a second in place of 167 and 170, and Blood 238 and 688. So one job at a time is about the same in both.

```chart
type  = "bar"
title = "Throughput comparison: Rust hero_proc vs Blood hproc (ops/sec, higher is better)"
x     = ["List 100 jobs", "30-svc status", "1x job/sec", "16x jobs/sec"]

[[series]]
name = "Rust hero_proc"
data = [345, 303, 167, 170]

[[series]]
name = "Blood hproc"
data = [702, 574, 238, 697]
```

## The program itself

| | Rust | Blood |
|---|---|---|
| Size of the program | 50.9 MB | 12.2 MB |
| From start to its socket | 59 ms | 13 ms |
| One job that prints 100,000 lines, until the last can be read | 1.7 to 3.1 s, 1.1 to 1.8 s of processor time | 1.5 s, 0.2 s of processor time |
| Processor use at rest, with 30 services | 1.1 % of one processor | 0.4 % |
| Own memory after the start | 7.9 MB | 5.5 MB |
| Own memory with 30 services and 500 jobs | 16 MB | 27 MB |
| Own memory a minute after all the work above | **24 MB** | 52 MB |

## What to make of it

- **The Rust program is built for size** (`opt-level = "z"`), as it is published. Built for speed it would be quicker than here; how much was not measured.
- **Reading one job** also counts how often a job of that name ran. In this test nearly all of the 2,000 jobs have the same few names, the worst case for that. Both spend the same processor time on it, but ours does less of it at the same time.
- **Memory**: the C library keeps what a program gave free, spread between small pieces that live on, and each of the five connections to the database keeps its own pages. It grows in the first minutes of heavy work and then stays. Every minute the free pages go back to the machine; that brought it from 64 to 52 MB. On a Hero that is used, the Rust one had 68 MB after two and a half days.
- The faster one runs more jobs in the same time, so at the end it also holds more.

## Again

```bash
make performance      # about five minutes, needs podman; writes target/performance.json
```
