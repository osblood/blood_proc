# Who sleeps

Every service has one of three modes.

| Mode | What it means | Who |
|---|---|---|
| **Core** | Always up. Nobody can change it | `hproc`, `hrouter` |
| **Always up** | Up, because the service says it must be, or because you chose it. With a reason | Front door, network, and some more: see [Every service](12_every_service.md) |
| **On demand** | Sleeps when it is quiet, and wakes on a call | All others. This is the default |

## Which one it is

The first line that fits decides.

| | If | Then |
|---|---|---|
| 1 | It is `hproc` or `hrouter` | Core |
| 2 | You chose a mode for it | That one |
| 3 | The service says it must stay up | Always up |
| 4 | It answers the question "may you sleep?" | On demand, after 5 minutes |
| 5 | It does not answer that question: it is older, or not one of ours | Always up, with the reason "it cannot sleep yet" |

Your choice goes before the word of the service, but not before line 5: what cannot sleep is never stopped.

## The time

5 minutes, for all. A service may ask for another time, and you may choose one for it, from 10 seconds to 30 days. You can change the 5 minutes for the whole Hero with the setting `HERO_SLEEP_AFTER`, and `HERO_SLEEP=off` stops all sleep.

## Never, whatever the mode

- A service that is starting, failing, or being updated.
- A service that you stopped. It is stopped, not asleep, and **a call does not wake it**.
- A job, a run, a terminal.
- A window, also one that is open for a test.
- A service with more than one process.
