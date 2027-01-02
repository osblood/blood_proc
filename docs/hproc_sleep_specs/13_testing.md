# Testing

Whole Heroes in containers, each with an empty disk, made by the flows in `integration_tests/e2e` of `blood_proc`. They run the real apps, with no copies that only pretend. In the containers the quiet time is 10 seconds, the least that is allowed.

![Three kinds of containers](svg/tests.svg)

## Three sets

| Set | What is in it | How long |
|---|---|---|
| **Small** | `hproc`, `hrouter`, and one test service that can do everything wrong on purpose: start slowly, hang, crash, ignore the stop signal, hold, ask for a time | About a minute. At every build |
| **Whole** | All services that we have, with data in them | Some minutes. Before each release |
| **Two Heroes** | Two containers with the network between them | With *Whole* |

The sets, and the cases in them that do not touch each other, run at the same time in their own containers, with a limit on processors and memory for each.

## What must be true

### No call is lost

| | Test | Good when |
|---|---|---|
| 1 | 50 callers with pauses around the quiet time, until the service slept 200 times | Every call has its right answer, once. No error |
| 2 | 1,000 callers at once on a service that sleeps | One start, 1,000 answers |
| 3 | A call at each step of going to sleep. The test service stops `hproc` at each step | As 1 |
| 4 | A call that writes, as the last one before the sleep | The row is there after the wake |
| 5 | A call that runs for a minute, with a quiet time of 10 seconds | It does not sleep. The answer comes |
| 6 | A live stream is open | It does not sleep. After the close it does |
| 7 | A stop by hand while a call runs | The call gets its answer |

### Nobody wakes for nothing

| | Test | Good when |
|---|---|---|
| 8 | Health, INFO, META and "do you sleep", 1,000 times | Right answers, and it sleeps on |
| 9 | `hrouter` starts again | It lists all services. None woke |
| 10 | A window with the list of services is open for 2 minutes | None woke |
| 11 | Quiet calls to a service that sleeps, and to one that is up | `asleep`; and the other one sleeps at its time |
| 12 | The Hero is left alone for 10 minutes | Only who must be up is up. The events show no wake without a cause |

### It goes wrong

| | Test | Good when |
|---|---|---|
| 13 | The app is broken when it is called | An error with the reason, in 30 seconds. The service is red |
| 14 | It hangs at the start | The same |
| 15 | It ignores the stop signal | It is killed, said so, and then stays up |
| 16 | `hproc` is killed while services sleep and while one wakes | After its start all doors are open. A call is answered |
| 17 | `hproc` gets a new version, with callers all the time | No call to a service that sleeps fails |
| 18 | A service gets a new version while it sleeps, a good one and a broken one | The new one runs; the old one is back |
| 19 | The app is replaced by one from before this book | It starts in the plain way, and stays up |
| 20 | The container is stopped and started | Who slept sleeps. A call wakes |
| 21 | The disk is full | Nothing sleeps, nothing is lost |
| 22 | A service that is stopped by hand is called | It stays stopped |
| 23 | 1,000 sleeps and wakes | `hproc` has as many open files and as much memory as before |

### Time

| | Test | Good when |
|---|---|---|
| 24 | `wake_at` in 20 seconds | Up within 2 seconds of it, and its work is done |
| 25 | `wake_at` while `hproc` is off | Up right after its start |
| 26 | `sleep_now` in a call | The caller has its answer, and then it sleeps |
| 27 | `hold` that ends with an error | It can sleep after that |

### Every service

| | Test | Good when |
|---|---|---|
| 28 | Each of our services: start, a call that writes, sleep, a call that reads, stop | The same data, exit code 0, no child left behind, no kill |
| 29 | Each one with its own reason to be busy | It stays up, and says it. After that it sleeps |
| 30 | Each one: the time of the first answer after a wake, 20 times, with the data of a real Hero | In the list of [step 1](14_steps.md), and under 1 second |

### From elsewhere

| | Test | Good when |
|---|---|---|
| 31 | A call from the other Hero, a website through `hproxy`, a letter for `hfoundry` | Answered; it woke |
| 32 | A caller without rights, from the other Hero | Refused. Nobody woke |

## What a Hero that nobody uses may take

Measured in *Whole*, after 10 minutes of rest, over 5 minutes:

| | Goal |
|---|---|
| Apps that run | `hproc`, `hrouter`, and those that [must be up](12_every_service.md) |
| Processor, all together | Below 1% of one core |
| Memory of all that sleep | 0 |
| Memory that `hproc` takes more for each service that sleeps | Below 100 kB |
| Writes to disk | None that come back each second |

`hproc` and `hrouter` were at about 90 MB and 180 MB on builder on 2 January, and together are then most of what is left. To make those two smaller is work of its own, and not in this book.

## On the Mac

The same cases 1 to 8 and 20 on a Mac, without containers, with a service named `test_`. The Mac has the same way to pass open files to a new app, but that has to be seen.
