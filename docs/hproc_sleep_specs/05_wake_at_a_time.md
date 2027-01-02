# Work of its own

Some services do things when nobody calls: a scheduled task, mail that is fetched, a build in a queue. There are three ways, and each service uses the first that fits.

| | When | How |
|---|---|---|
| 1 | The work is going on now | It says `busy` with a reason, and sleeps when it is done |
| 2 | The work is for later, and the time is known | It says `wake_at`, and sleeps until then |
| 3 | The work is to listen all the time | It stays up |

## Wake me at seven

`wake_at` is part of the last answer before the sleep, so it is always the newest. `hproc` writes it down. At that time it starts the service, as a call would do, and the service does what is due.

- A time that is past wakes at once. A computer that was off wakes the service after its start.
- A time less than a minute away: the service stays up, as a stop and a start would cost more.
- The service says it again at each sleep. Nothing stays behind from an earlier time.
- It is for work of the service. For a program that runs at set times there is the schedule of `hproc`, as today.

## For work that comes back every few minutes

A service that looks for news every 10 minutes does so, calls `sleep_now`, and asks to be woken in 10 minutes. It is then up for a few seconds of each 10 minutes.

If it looks more often than once in 2 minutes, it stays up. Better is that it does not look at all, and is called when there is something.

## Ask without keeping it up

Some services look at another one every few seconds. `hplanner`, `hpub`, `hcommunicator` and `haibroker` ask `hfoundry` for new rows every 5 seconds. With these calls `hfoundry` would never be quiet, and one service that is always up would keep a second one up for nothing.

For this there is the **quiet call**: a call that is not use, and that wakes nobody.

| The other one is | A quiet call |
|---|---|
| Up | Is answered as always. Its quiet time goes on |
| Asleep | Gets the answer `asleep`, and the service sleeps on |

To look for news this is enough: in a service that sleeps, nothing has changed. What changes it is a call, and that wakes it. Who asks for the sake of a person who waits makes a normal call.

## Letters from other Heroes

`hfoundry` waits all the time at `hrouter` for letters from other Heroes. While it sleeps nobody waits, and the letter would lie there. So `hrouter` gets one new thing: a service can leave a **standing order** for a topic. When a letter comes for it and nobody is there to take it, `hrouter` keeps the letter and wakes the service. The service takes it when it is up.

Until that is there, `hfoundry` stays up on every Hero that shares repositories with another one.
