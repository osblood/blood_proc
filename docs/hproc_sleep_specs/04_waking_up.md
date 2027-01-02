# Waking up

![A call wakes the service, and goes to it with its connection](svg/to_wake.svg)

## The steps

The numbers are those in the picture.

1. A caller connects, as always. `hproc` takes the connection.
2. `hproc` looks at the first 5 bytes, and leaves them where they are. They say what kind of message it is.
3. **A question** it answers itself, and the service sleeps on.
4. **A call or a stream** wakes: `hproc` starts the app, and gives it the door and the connections that wait. They go along as open files, the way systemd does it.
5. The app starts, finds the door and the connections, and answers. `hproc` is not in between: nothing is copied, and the service sees who really calls.
6. When the app answers on its socket, `hproc` closes its own copies.

Everybody who comes during the start waits for the same start. There is never a second one.

## What a caller notices

Nothing but the time of the start, once. It is no error and no other answer. A caller that asks for the health of a service hears that it is well.

| | Goal |
|---|---|
| First answer after a call to a service that sleeps, in a container without load | Below 100 ms for 95 of 100 |
| The same with the data of a real Hero | Measured in [step 1](14_steps.md). A service that needs more than 1 second is made faster, or stays up |
| A start may take | 30 seconds. Then callers get an error that says why |

## What it does not start

Services that it needs are not started with it. They are asleep too, or up, and if they are asleep the first call to them wakes them. So a wake starts one app, and not a row of them. For who asks `hproc`, a service that sleeps counts as ready.

## After a start of the computer

What slept before sleeps again: `hproc` opens the doors, and starts only the core and what must be up. A service that never ran here is started once, so that `hproc` gets to know it.
