# Sleep and wake in short

A service that nobody called for 5 minutes stops. The next call starts it again, and that call gets its answer as if nothing had happened. So a Hero that nobody uses takes almost nothing, and is still all there.

![Who stays up, and who sleeps](svg/overview.svg)

Nothing of this is built yet. This book says what will be built, and how we will know that it works.

## The idea

- **Two apps are the core** and never sleep: `hproc`, which keeps all others, and `hrouter`, through which everybody comes in.
- **Every other service of ours sleeps by default.** Nobody has to switch it on.
- **A few services say that they must stay up**, each with its reason, such as the front door for websites. You see that reason.
- **Any call wakes.** From a window, from another service, from a website, from another Hero. `hproc` is at the socket of the service while it sleeps, so nobody has to know that it sleeps.
- **No call is lost.** A call that comes in the same moment as the stop waits for the start.
- **Asking is free.** Whether a service sleeps can be asked at any time, and the question wakes nothing.
- **A service has a say.** It can say "I am busy", "I may sleep now" and "wake me at seven".
- **Only services that can do this take part.** An app that does not know these questions runs on as today.

## Why it can work

We measured it on 2 January 2027, with the apps of builder in a new container with no data in it.

| | Measured |
|---|---|
| From start to the first answer | 2 to 27 ms; one first start took 66 ms |
| From the stop signal to the end | 1 to 31 ms |
| Exit code after the stop signal | 0 for 19 of 20. `hcommunicator` was ended by the signal: see [A clean stop](07_a_clean_stop.md) |
| Memory of the services on builder that are not core or network | 1.46 GB |

`hoffice` did not run in that container, which misses a library. With real data a start can take longer. That is measured in [step 1](14_steps.md), before anything sleeps on a real Hero.

## What is there today, and what becomes of it

| Today | Then |
|---|---|
| `hrouter` can stop idle services, when their old manifest asks for it. None of ours does. It sees only calls that go through it, and services also call each other directly | `hproc` does it, at the socket, where every call comes. `hrouter` keeps its way only for old Rust services that ask for it |
| `hproc` stores a setting `sleep` for each service, and does nothing with it | The same setting is what you choose |
| The **Sleep** view of `hrouter` | It shows what `hproc` says |

## The words

| Word | What it is |
|---|---|
| Up | The app runs |
| Asleep | The app does not run, and `hproc` listens in its place |
| Waking | It was called, and is starting |
| Use | A call or an open live stream. A question about health is not use |
| Quiet | The time since the last use |
| Busy | The service has work of its own, and says so |
| Door | The listening socket that `hproc` holds while the service sleeps |
