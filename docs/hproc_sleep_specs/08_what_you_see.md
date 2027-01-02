# What you see

## In the window

![The list of services, with who sleeps and why not](svg/services.svg)

The list of services gets a column **Sleep**. A moon stands before a service that sleeps, in place of the green dot. It is not grey and not red: a service that sleeps is well.

| You see | It means |
|---|---|
| `asleep, 2 h` | Since when |
| `asleep, until 07:00` | It wakes by itself then |
| `in 3 min` | Nobody uses it, and it sleeps then |
| `in use` | A call or a stream |
| `busy: 2 builds run` | Its own work |
| `always up: front door for the web` | Why it does not sleep |
| `core` | It never sleeps |

A click on a service shows its mode, its time, and the last sleeps and wakes, with how long each wake took. There you choose **On demand**, **Always up** or **As the service says**.

## On the command line

```bash
hproc service list                     # with the column Sleep
hproc service sleep                    # only who sleeps, who does not, and why
hproc service sleep hdocs              # now, if nobody uses it; else it says who does
hproc service wake hdocs
hproc service mode hdocs always        # or: demand, default
hproc service mode hdocs demand --after 30m
hproc service events hdocs             # the last sleeps and wakes
```

`hdocs --status` says `asleep` and gives exit code 0: it is there for who calls. `hdocs --stop` stops it for real, and then a call does not wake it.

## For apps that do not know of sleep

The state of a service that sleeps is `running` for them, as it answers whoever calls. Its list of processes is empty. A new word in the old contract would be unreadable for every app that was built before, and `inactive` would make them raise an alarm or start it. Who wants to know it exactly asks the new domain `rest`.

## The settings

| Setting | |
|---|---|
| `HERO_SLEEP` | `off`: nobody sleeps. For trouble |
| `HERO_SLEEP_AFTER` | The time for all that say nothing else. `5m` when it is not set |
