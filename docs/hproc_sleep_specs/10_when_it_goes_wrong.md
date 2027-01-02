# When it goes wrong

| What | What is done | What the caller gets |
|---|---|---|
| The app does not start | Tried again as its retry rules say, up to 30 seconds. Then the service is **failed**, in red, and its door closes | An error with the reason from its log |
| It starts, and ends before it answers | The same | The same |
| It starts and does not answer in 30 seconds | It is stopped, and failed | "did not answer in 30 seconds" |
| A secret that it needs is not set | Failed, with the name of the secret | The same |
| The caller leaves before the service is up | The start goes on | |
| 1,000 callers at once | One start. The others wait in line: 1,024 in the line of the socket, and after that the caller waits to connect | Their answer |
| A caller connects and says nothing | Nothing wakes. After 60 seconds the connection is closed | |
| A caller sends something that is no message | Nothing wakes if the kind is unknown. The connection is closed | As today |
| Something wakes a service again and again | It sleeps only after it was quiet for its whole time, so at most once in that time. The events show who woke it | |
| `hproc` has no room for more open files | It lets nobody sleep any more, and says so. Doors that are there stay | |
| The disk is full, and the sleep cannot be written down | It does not sleep | |
| The clock is changed | Quiet time uses the clock that only goes on. `wake_at` follows the clock on the wall | |
| The computer was asleep itself | The quiet time does not count that. What was due wakes at once | |
| The service is not well when it should sleep | It does not sleep: it is treated as sick, as today | |

## The rule behind it

If `hproc` is in doubt, the service stays up. A service that runs for nothing costs some memory. One that is stopped at the wrong moment costs somebody's work.
