# Who may do what

| | Who |
|---|---|
| Ask whether a service sleeps, on this Hero | Every program of this Hero, as it may open the socket |
| The same from another Hero | Its administrators, through `hrouter` |
| Choose a mode, put to sleep, wake by hand | This Hero itself and its administrators |
| `sleep_now` | A service for itself only. `hproc` sees from the process who asks |
| Wake by a call | Everybody whose call comes to the socket |

## Can a stranger keep a Hero awake?

A call from outside comes through `hrouter`, which refuses who has no right before the call goes on. So a stranger wakes nothing, except by a method or a page that is open to all, such as a public website. That is what it is for. `hproc` starts a service once, however many call.

## What the door gives away

Nothing that the service does not say itself: INFO, META, and whether it sleeps. `hproc` keeps INFO and META in its own folder, which only the Hero can read.

The connections that wait go to the app itself. `hproc` does not read a call, and writes nothing of it in a log. The events say which app called, as far as the system knows it, and not what it asked.
